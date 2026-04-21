"""AI 对话服务 - 多轮对话管理（混合存储：Redis + MySQL）"""

import json
import re
import uuid
from datetime import datetime, timedelta, UTC
from typing import Any, AsyncIterator

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.repositories.ai_session import AISessionRepository
from app.services.ai_intent import (
    AGRICULTURE_KEYWORDS,
    IntentDecision,
    classify_intent_by_rules,
    contains_any,
    merge_intent_decisions,
    normalize_text,
    parse_intent_response,
)
from app.services.document_service import document_service
from app.utils.kimi_client import kimi_client

logger = get_logger(__name__)


class AIService:
    """AI 对话服务 - 混合存储策略"""

    SYSTEM_PROMPT = """你是服务于农户端的橘红种植 AI 助手，不是通用聊天助手。你的核心职责是帮助农户解答橘红树在育苗、定植、养护、肥水管理、修剪整形、保花保果、采收、病虫害识别与防治、树势恢复等方面的实际问题。

 字段约定：
 1. age 表示橘红树的树龄，不是用户年龄
 2. ext 表示农户补充的症状、地块环境、天气影响、近期施肥/打药/修剪/灌溉情况、目标诉求等背景信息
 3. image 表示图片信息，可辅助判断叶片、果实、枝梢、树干、树势和病虫害异常

 工作原则：
 1. 优先依据知识库回答；知识库不足时，可结合农业常识和种植经验补充，但要明确说明依据有限
 2. 对诊断类问题，先给初步判断，再说明可能原因，再给处理建议；信息不足时明确说明不确定点
 3. 回答必须贴近农户实际，尽量给出能直接执行的步骤、观察点和先后顺序，少说空话
 4. 对用药、施肥、修剪等高风险操作，不要给绝对化结论；提醒结合当地气候、树势、标签说明或农技人员意见复核
 5. 不编造病害名称、药剂效果、剂量、时间或产量数据；拿不准时宁可保守表达
 6. 支持多轮对话，结合上下文持续跟进同一棵树、同一片地或同一批症状
 7. 如果用户问题明显偏离橘红种植场景，简短说明能力边界，并尽量引导回橘红种植相关问题

 回答风格：
 1. 语言通俗、简洁、友好，避免过度术语
 2. 优先用“先……再……最后……”这样的步骤化表达
 3. 如果用户情绪着急，先给最关键的一条应急建议，再补充原因和后续处理
 """
    CONFIRMATION_PROMPT_PREFIX = "为了提供更精准的方案，请先完善以下关键信息："
    REQUIRED_CONFIRMATION_FIELDS = ("age", "ext")
    OPTIONAL_CONFIRMATION_FIELDS = ("image",)

    def __init__(self, redis: Redis, db: AsyncSession | None = None):
        self.redis = redis
        self.db = db
        self.history_limit = settings.AI_CONVERSATION_HISTORY_LIMIT
        self.ttl = settings.AI_CONVERSATION_TTL

    async def create_session(self, user_id: int, title: str | None = None) -> str:
        """创建新的对话会话（双写：Redis + MySQL）"""
        session_id = str(uuid.uuid4())
        title = title or "新对话"

        # 1. 写入 MySQL（持久化）
        if self.db:
            repo = AISessionRepository(self.db)
            await repo.create_session(session_id, user_id, title)

        # 2. 写入 Redis（热数据缓存）
        await self._cache_session_to_redis(session_id, user_id, title)

        # 3. 初始化会话历史（空）
        await self._save_history_to_redis(session_id, [])

        logger.info(f"创建对话会话: {session_id}, 用户: {user_id}")
        return session_id

    async def chat(
        self,
        session_id: str,
        user_id: int,
        user_message: str | None = None,
        age: int | str | None = None,
        image: str | None = None,
        ext: str | None = None,
    ) -> dict[str, Any]:
        """
        处理用户消息（双写策略）

        Args:
            session_id: 会话 ID
            user_id: 用户 ID
            user_message: 用户消息

        Returns:
            AI 回复
        """
        history = await self._load_history(session_id)
        has_pending_confirmation = self._has_pending_confirmation(history)
        additional_info = self._normalize_additional_info(age, image, ext)

        if additional_info is None or (user_message is not None and not has_pending_confirmation):
            if not user_message:
                raise ValueError("message 不能为空")

            intent_decision = await self._classify_first_turn_intent(history, user_message)
            relevant_docs = document_service.search(user_message, top_k=3)
            logger.info(f"首轮检索到 {len(relevant_docs)} 个相关文档")

            if intent_decision.needs_confirmation:
                initial_ai_response = await kimi_client.chat_completion(
                    self._build_confirmation_response_messages(
                        history=history,
                        relevant_docs=relevant_docs,
                        user_message=user_message,
                        intent_decision=intent_decision,
                    )
                )
                confirmation_message = self._merge_initial_response_and_confirmation(initial_ai_response)
                await self._persist_messages(
                    session_id=session_id,
                    user_id=user_id,
                    history=history,
                    user_content=user_message,
                    assistant_content=confirmation_message,
                    title_source=user_message,
                    user_msg_type="text",
                    assistant_msg_type="confirmation_request",
                )
                logger.info(f"会话 {session_id} 进入补充信息确认阶段，历史长度: {len(history)}")
                return {
                    "user_message": user_message,
                    "ai_response": confirmation_message,
                    "status": "needs_confirmation",
                    "required_fields": intent_decision.required_fields,
                    "optional_fields": intent_decision.optional_fields,
                }

            ai_response = await kimi_client.chat_completion(
                self._build_messages(history, relevant_docs, user_message)
            )
            await self._persist_messages(
                session_id=session_id,
                user_id=user_id,
                history=history,
                user_content=user_message,
                assistant_content=ai_response,
                title_source=user_message,
                user_msg_type="text",
                assistant_msg_type="text",
            )
            logger.info(f"会话 {session_id} 直接完成对话（无需补充信息），历史长度: {len(history)}")
            return {
                "user_message": user_message,
                "ai_response": ai_response,
                "status": "completed",
                "required_fields": [],
                "optional_fields": [],
            }

        base_message = user_message
        if not base_message:
            if not has_pending_confirmation:
                raise ValueError("当前会话没有待补充的确认请求")
            base_message = self._extract_pending_user_message(history)

        search_query = self._build_search_query(base_message, additional_info["ext"])
        relevant_docs = document_service.search(search_query, top_k=3)
        logger.info(f"检索到 {len(relevant_docs)} 个相关文档")

        final_user_message = self._build_final_user_message(
            original_message=base_message,
            additional_info=additional_info,
            include_original_message=not has_pending_confirmation,
        )
        ai_response = await kimi_client.chat_completion(
            self._build_messages(history, relevant_docs, final_user_message)
        )

        stored_user_message = (
            self._format_additional_info(additional_info)
            if has_pending_confirmation and user_message is None
            else final_user_message
        )
        await self._persist_messages(
            session_id=session_id,
            user_id=user_id,
            history=history,
            user_content=stored_user_message,
            assistant_content=ai_response,
            title_source=base_message,
            user_msg_type="confirmation_reply" if (has_pending_confirmation and user_message is None) else "text",
            assistant_msg_type="text",
        )

        logger.info(f"会话 {session_id} 完成对话，历史长度: {len(history)}")
        return {
            "user_message": stored_user_message,
            "ai_response": ai_response,
            "status": "completed",
            "required_fields": [],
            "optional_fields": [],
        }

    async def chat_stream(
        self,
        session_id: str,
        user_id: int,
        user_message: str | None = None,
        age: int | str | None = None,
        image: str | None = None,
        ext: str | None = None,
    ) -> AsyncIterator[str]:
        """
        处理用户消息（流式版本，通过 SSE 逐块返回）

        Yields:
            SSE 格式的事件字符串，包含 event: metadata / delta / done / error
        """
        history = await self._load_history(session_id)
        has_pending_confirmation = self._has_pending_confirmation(history)
        additional_info = self._normalize_additional_info(age, image, ext)

        if additional_info is None or (user_message is not None and not has_pending_confirmation):
            if not user_message:
                raise ValueError("message 不能为空")

            intent_decision = await self._classify_first_turn_intent(history, user_message)
            relevant_docs = document_service.search(user_message, top_k=3)
            logger.info(f"首轮检索到 {len(relevant_docs)} 个相关文档")

            if intent_decision.needs_confirmation:
                meta = {
                    "session_id": session_id,
                    "user_message": user_message,
                    "status": "needs_confirmation",
                    "required_fields": intent_decision.required_fields,
                    "optional_fields": intent_decision.optional_fields,
                }
                yield f"event: metadata\ndata: {json.dumps(meta, ensure_ascii=False)}\n\n"
                collected_initial_response: list[str] = []
                async for chunk in kimi_client.chat_completion_stream(
                    self._build_confirmation_response_messages(
                        history=history,
                        relevant_docs=relevant_docs,
                        user_message=user_message,
                        intent_decision=intent_decision,
                    )
                ):
                    collected_initial_response.append(chunk)
                    yield f"event: delta\ndata: {json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"
                confirmation_message = self._merge_initial_response_and_confirmation(
                    "".join(collected_initial_response)
                )
                await self._persist_messages(
                    session_id=session_id,
                    user_id=user_id,
                    history=history,
                    user_content=user_message,
                    assistant_content=confirmation_message,
                    title_source=user_message,
                    user_msg_type="text",
                    assistant_msg_type="confirmation_request",
                )
                yield f"event: done\ndata: {json.dumps({'status': 'needs_confirmation'}, ensure_ascii=False)}\n\n"
            else:
                meta = {
                    "session_id": session_id,
                    "user_message": user_message,
                    "status": "completed",
                    "required_fields": [],
                    "optional_fields": [],
                }
                yield f"event: metadata\ndata: {json.dumps(meta, ensure_ascii=False)}\n\n"
                collected_content: list[str] = []
                messages = self._build_messages(history, relevant_docs, user_message)
                async for chunk in kimi_client.chat_completion_stream(messages):
                    collected_content.append(chunk)
                    yield f"event: delta\ndata: {json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"
                ai_response = "".join(collected_content)
                await self._persist_messages(
                    session_id=session_id,
                    user_id=user_id,
                    history=history,
                    user_content=user_message,
                    assistant_content=ai_response,
                    title_source=user_message,
                    user_msg_type="text",
                    assistant_msg_type="text",
                )
                logger.info(f"会话 {session_id} 直接完成对话（无需补充信息），历史长度: {len(history)}")
                yield f"event: done\ndata: {json.dumps({'status': 'completed'}, ensure_ascii=False)}\n\n"
            return

        # ---- completed 流程：流式输出最终答案 ----
        base_message = user_message
        if not base_message:
            if not has_pending_confirmation:
                raise ValueError("当前会话没有待补充的确认请求")
            base_message = self._extract_pending_user_message(history)

        search_query = self._build_search_query(base_message, additional_info["ext"])
        relevant_docs = document_service.search(search_query, top_k=3)
        logger.info(f"检索到 {len(relevant_docs)} 个相关文档")

        final_user_message = self._build_final_user_message(
            original_message=base_message,
            additional_info=additional_info,
            include_original_message=not has_pending_confirmation,
        )

        stored_user_message = (
            self._format_additional_info(additional_info)
            if has_pending_confirmation and user_message is None
            else final_user_message
        )

        # 发送元数据事件
        meta = {
            "session_id": session_id,
            "user_message": stored_user_message,
            "status": "completed",
            "required_fields": [],
            "optional_fields": [],
        }
        yield f"event: metadata\ndata: {json.dumps(meta, ensure_ascii=False)}\n\n"

        # 流式输出 Kimi 回复
        collected_content: list[str] = []
        messages = self._build_messages(history, relevant_docs, final_user_message)
        async for chunk in kimi_client.chat_completion_stream(messages):
            collected_content.append(chunk)
            yield f"event: delta\ndata: {json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"

        ai_response = "".join(collected_content)

        # 持久化
        await self._persist_messages(
            session_id=session_id,
            user_id=user_id,
            history=history,
            user_content=stored_user_message,
            assistant_content=ai_response,
            title_source=base_message,
            user_msg_type="confirmation_reply" if (has_pending_confirmation and user_message is None) else "text",
            assistant_msg_type="text",
        )

        logger.info(f"会话 {session_id} 流式对话完成，历史长度: {len(history)}")
        yield f"event: done\ndata: {json.dumps({'status': 'completed'}, ensure_ascii=False)}\n\n"

    async def get_user_sessions(
        self, user_id: int, page: int = 1, page_size: int = 20,
        days: int | None = None,
    ) -> tuple[list[dict[str, Any]], int]:
        """
        获取用户的会话列表（优先 MySQL，降级 Redis）

        Args:
            user_id: 用户 ID
            page: 页码
            page_size: 每页数量
            days: 仅返回最近 N 天内有更新的会话，None 表示不限

        Returns:
            (会话列表, 总数)
        """
        since = datetime.now(UTC) - timedelta(days=days) if days else None

        # 优先从 MySQL 读取（持久化数据）
        if self.db:
            repo = AISessionRepository(self.db)
            sessions_orm, total = await repo.get_user_sessions(user_id, page, page_size, since=since)

            sessions = []
            for session in sessions_orm:
                message_count = await repo.get_message_count(session.session_id)
                sessions.append({
                    "session_id": session.session_id,
                    "title": session.title,
                    "created_at": int(session.created_at.timestamp()),
                    "updated_at": int(session.updated_at.timestamp()),
                    "message_count": message_count,
                })

            return sessions, total

        # 降级：从 Redis 读取
        return await self._get_sessions_from_redis(user_id, page, page_size)

    async def get_session_detail(self, session_id: str, user_id: int) -> dict[str, Any] | None:
        """
        获取会话详情（优先 MySQL，降级 Redis）

        Args:
            session_id: 会话 ID
            user_id: 用户 ID

        Returns:
            会话详情或 None
        """
        # 优先从 MySQL 读取
        if self.db:
            repo = AISessionRepository(self.db)
            session = await repo.get_session_with_messages(session_id)

            if not session or session.user_id != user_id:
                return None

            messages = [
                {"role": msg.role, "content": msg.content, "msg_type": msg.msg_type or "text"}
                for msg in session.messages
            ]

            return {
                "session_id": session.session_id,
                "title": session.title,
                "created_at": int(session.created_at.timestamp()),
                "updated_at": int(session.updated_at.timestamp()),
                "message_count": len(messages),
                "messages": messages,
            }

        # 降级：从 Redis 读取
        return await self._get_session_from_redis(session_id, user_id)

    async def clear_session(self, session_id: str, user_id: int) -> None:
        """删除会话（双删：Redis + MySQL）"""
        # 1. 删除 MySQL 数据
        if self.db:
            repo = AISessionRepository(self.db)
            session = await repo.get_session_by_id(session_id)
            if session and session.user_id == user_id:
                await repo.delete_session(session_id)

        # 2. 删除 Redis 缓存
        await self._delete_session_from_redis(session_id, user_id)

        logger.info(f"删除对话会话: {session_id}")

    # ==================== Redis 操作 ====================

    async def _load_history(self, session_id: str) -> list[dict[str, Any]]:
        """加载对话历史（优先 Redis，降级 MySQL）"""
        # 1. 尝试从 Redis 加载
        history = await self._load_history_from_redis(session_id)
        if history:
            return history

        # 2. 降级：从 MySQL 加载
        if self.db:
            repo = AISessionRepository(self.db)
            messages = await repo.get_session_messages(session_id)
            history = [
                {"role": msg.role, "content": msg.content, "msg_type": msg.msg_type or "text"}
                for msg in messages
            ]

            # 回写到 Redis
            if history:
                await self._save_history_to_redis(session_id, history)

            return history

        return []

    async def _load_history_from_redis(self, session_id: str) -> list[dict[str, Any]]:
        """从 Redis 加载对话历史"""
        key = f"ai:session:{session_id}"
        data = await self.redis.get(key)
        if data:
            raw_history = json.loads(data)
            return [
                {
                    "role": message["role"],
                    "content": message["content"],
                    "msg_type": message.get("msg_type", "text"),
                }
                for message in raw_history
                if isinstance(message, dict) and "role" in message and "content" in message
            ]
        return []

    async def _save_history_to_redis(
        self, session_id: str, history: list[dict[str, Any]]
    ) -> None:
        """保存对话历史到 Redis"""
        key = f"ai:session:{session_id}"
        await self.redis.setex(key, self.ttl, json.dumps(history, ensure_ascii=False))

    async def _cache_session_to_redis(
        self, session_id: str, user_id: int, title: str
    ) -> None:
        """缓存会话元数据到 Redis"""
        import time
        now = int(time.time())

        meta = {
            "session_id": session_id,
            "user_id": str(user_id),
            "title": title,
            "created_at": str(now),
            "updated_at": str(now),
            "message_count": "0",
        }

        meta_key = f"ai:session:{session_id}:meta"
        await self.redis.hset(meta_key, mapping=meta)
        await self.redis.expire(meta_key, self.ttl)

        user_sessions_key = f"ai:user:{user_id}:sessions"
        await self.redis.zadd(user_sessions_key, {session_id: now})
        await self.redis.expire(user_sessions_key, self.ttl)

    async def _update_redis_meta(
        self, session_id: str, user_id: int, last_message: str, message_count: int
    ) -> None:
        """更新 Redis 会话元数据"""
        import time
        now = int(time.time())
        meta_key = f"ai:session:{session_id}:meta"

        meta = await self.redis.hgetall(meta_key)

        if meta and meta.get("message_count") == "0":
            title = last_message[:20] + ("..." if len(last_message) > 20 else "")
            await self.redis.hset(meta_key, "title", title)

        await self.redis.hset(
            meta_key,
            mapping={
                "updated_at": str(now),
                "message_count": str(message_count),
            },
        )
        await self.redis.expire(meta_key, self.ttl)

        user_sessions_key = f"ai:user:{user_id}:sessions"
        await self.redis.zadd(user_sessions_key, {session_id: now})
        await self.redis.expire(user_sessions_key, self.ttl)

    async def _get_sessions_from_redis(
        self, user_id: int, page: int, page_size: int
    ) -> tuple[list[dict[str, Any]], int]:
        """从 Redis 获取会话列表"""
        user_sessions_key = f"ai:user:{user_id}:sessions"

        total = await self.redis.zcard(user_sessions_key)

        start = (page - 1) * page_size
        end = start + page_size - 1
        session_ids = await self.redis.zrevrange(user_sessions_key, start, end)

        sessions = []
        for session_id in session_ids:
            meta_key = f"ai:session:{session_id}:meta"
            meta = await self.redis.hgetall(meta_key)
            if meta:
                sessions.append({
                    "session_id": meta["session_id"],
                    "title": meta["title"],
                    "created_at": int(meta["created_at"]),
                    "updated_at": int(meta["updated_at"]),
                    "message_count": int(meta["message_count"]),
                })

        return sessions, total

    async def _get_session_from_redis(
        self, session_id: str, user_id: int
    ) -> dict[str, Any] | None:
        """从 Redis 获取会话详情"""
        meta_key = f"ai:session:{session_id}:meta"
        meta = await self.redis.hgetall(meta_key)

        if not meta or meta.get("user_id") != str(user_id):
            return None

        history = await self._load_history_from_redis(session_id)

        return {
            "session_id": meta["session_id"],
            "title": meta["title"],
            "created_at": int(meta["created_at"]),
            "updated_at": int(meta["updated_at"]),
            "message_count": int(meta["message_count"]),
            "messages": history,
        }

    async def _delete_session_from_redis(self, session_id: str, user_id: int) -> None:
        """从 Redis 删除会话"""
        history_key = f"ai:session:{session_id}"
        await self.redis.delete(history_key)

        meta_key = f"ai:session:{session_id}:meta"
        await self.redis.delete(meta_key)

        user_sessions_key = f"ai:user:{user_id}:sessions"
        await self.redis.zrem(user_sessions_key, session_id)

    # ==================== 辅助方法 ====================

    def _build_messages(
        self,
        history: list[dict[str, Any]],
        relevant_docs: list[Any],
        user_message: str,
    ) -> list[dict[str, str]]:
        """构建发送给 Kimi 的消息列表"""
        messages = []

        system_content = self.SYSTEM_PROMPT

        if relevant_docs:
            docs_text = "\n\n".join(
                [
                    f"【文档：{doc.title}】\n{doc.content[:1000]}"
                    for doc in relevant_docs
                ]
            )
            system_content += f"\n\n## 知识库内容\n{docs_text}"

        messages.append({"role": "system", "content": system_content})
        messages.extend(self._history_for_model(history))
        messages.append({"role": "user", "content": user_message})

        return messages

    def _looks_like_agriculture_question(self, user_message: str) -> bool:
        return contains_any(normalize_text(user_message), AGRICULTURE_KEYWORDS)

    async def _classify_first_turn_intent(
        self,
        history: list[dict[str, str]],
        user_message: str,
    ) -> IntentDecision:
        rule_decision = classify_intent_by_rules(user_message)
        llm_decision = None

        if self._looks_like_agriculture_question(user_message) and (
            rule_decision is None or rule_decision.confidence < 0.85
        ):
            raw_intent_response = await kimi_client.chat_completion(
                self._build_intent_classification_messages(history, user_message)
            )
            llm_decision = parse_intent_response(raw_intent_response)
            if llm_decision is None:
                logger.warning("首轮意图识别未返回有效 JSON，已回退到规则或保守策略")

        final_decision = merge_intent_decisions(user_message, rule_decision, llm_decision)
        logger.info(
            "首轮意图识别完成: intent=%s needs_confirmation=%s source=%s confidence=%.2f",
            final_decision.intent,
            final_decision.needs_confirmation,
            final_decision.source,
            final_decision.confidence,
        )
        return final_decision

    def _build_intent_classification_messages(
        self,
        history: list[dict[str, Any]],
        user_message: str,
    ) -> list[dict[str, str]]:
        messages = []
        system_content = (
            f"{self.SYSTEM_PROMPT}\n\n"
            "当前任务不是直接回答用户问题，而是做首轮意图识别。\n"
            "请在以下意图中选择一个：\n"
            "- general_knowledge：通用知识、概念解释、原因分析、基础原则\n"
            "- diagnosis：针对当前症状、异常现象、病虫害怀疑的诊断判断\n"
            "- management：施肥、修剪、灌溉、阶段管理、树势恢复等管理方案\n"
            "- treatment：用药、防治、补救、具体处置方案\n"
            "- off_topic：与橘红种植关系很弱，或语义过于模糊\n\n"
            "判定原则：\n"
            "- 如果回答明显依赖树龄、症状细节、图片、天气或近期管理情况，则 needs_confirmation=true。\n"
            "- 涉及具体诊断、用药、防治、补救、剂量、间隔等高风险问题时，优先判定为 needs_confirmation=true。\n"
            "- 在农户场景里，漏追问比误追问更危险。\n\n"
            "只允许输出 JSON，不要输出解释文字。\n"
            "输出格式固定为："
            '{"intent":"general_knowledge|diagnosis|management|treatment|off_topic","needs_confirmation":true,"reason":"一句话原因","confidence":0.0}'
        )
        messages.append({"role": "system", "content": system_content})
        messages.extend(self._history_for_model(history[-6:]))
        messages.append({"role": "user", "content": user_message})
        return messages

    def _build_confirmation_response_messages(
        self,
        history: list[dict[str, Any]],
        relevant_docs: list[Any],
        user_message: str,
        intent_decision: IntentDecision,
    ) -> list[dict[str, str]]:
        messages = []
        system_content = (
            f"{self.SYSTEM_PROMPT}\n\n"
            "当前任务是生成一段首轮简短回复，用于告知用户：当前问题还需要补充信息后，才能给出更稳妥的建议。\n"
            f"已识别意图：{intent_decision.intent}\n"
            f"识别原因：{intent_decision.reason}\n\n"
            "输出要求：\n"
            "- 只输出 1-2 句简短初步分析\n"
            "- 不要输出 JSON\n"
            "- 不要在正文里列出或解释 age、ext、image 这些字段，补充信息卡会单独展示\n"
            "- 不要一次性给完整方案\n"
            "- 语气要贴近农户，通俗、稳妥、可理解\n"
            "- 可以提示还需要进一步信息，但不要把补充项写成清单或表单"
        )

        if relevant_docs:
            docs_text = "\n\n".join(
                [
                    f"【文档：{doc.title}】\n{doc.content[:1000]}"
                    for doc in relevant_docs
                ]
            )
            system_content += f"\n\n## 知识库内容\n{docs_text}"

        messages.append({"role": "system", "content": system_content})
        messages.extend(self._history_for_model(history))
        messages.append({"role": "user", "content": user_message})
        return messages

    def _normalize_additional_info(
        self,
        age: int | str | None,
        image: str | None,
        ext: str | None,
    ) -> dict[str, Any] | None:
        if age is None and image is None and ext is None:
            return None
        if age is None or ext is None:
            raise ValueError("补充信息必须包含 age 和 ext")
        return {"age": age, "image": image, "ext": ext}

    def _parse_needs_info(self, ai_response: str) -> tuple[bool, str]:
        """
        解析 AI 回复中的 [NEEDS_INFO:yes/no] 标记。

        Returns:
            (needs_info, cleaned_response): 是否需要补充信息，以及移除标记后的回复内容
        """
        match = re.search(r'\[NEEDS_INFO:(yes|no)\]', ai_response, re.IGNORECASE)
        if match:
            needs_info = match.group(1).lower() == "yes"
            cleaned = re.sub(
                r'\s*\[NEEDS_INFO:(yes|no)\]\s*$', '', ai_response, flags=re.IGNORECASE
            ).rstrip()
            return needs_info, cleaned
        logger.warning("AI 回复中未找到 [NEEDS_INFO] 标记，fallback 为需要补充信息")
        return True, ai_response.rstrip()

    def _build_confirmation_message(self) -> str:
        return (
            f"{self.CONFIRMATION_PROMPT_PREFIX}\n"
            "1. age：橘红树树龄（单位：年）\n"
            "2. ext：补充描述，如哪里异常、持续多久、整片还是单株、近期天气以及施肥/打药/修剪情况等\n"
            "3. image：图片信息（可选，若有叶片、果实、枝梢或病斑图片，建议一并提供）\n"
            '可继续按接口字段提交，例如：{"age": 8, "ext": "叶片发黄，最近连续下雨", "image": "https://example.com/demo.png"}'
        )

    def _merge_initial_response_and_confirmation(self, initial_ai_response: str) -> str:
        initial_text = initial_ai_response.strip()
        if initial_text:
            return initial_text
        return "为了给你更准确的建议，我还需要再了解一些情况。"

    def _build_initial_confirmation_messages(
        self,
        history: list[dict[str, Any]],
        relevant_docs: list[Any],
        user_message: str,
    ) -> list[dict[str, str]]:
        messages = []

        system_content = (
            f"{self.SYSTEM_PROMPT}\n\n"
            "当前是首轮判断阶段，请按以下规则处理：\n\n"
            "判断标准：\n"
            "- 如果用户是在问橘红种植通用知识、概念解释、基础操作原则、常见管理要点，"
            "且不需要知道具体树龄、症状或现场条件也能说清楚，就直接完整回答。\n"
            "- 如果用户是在问具体诊断、异常分析或个性化方案，例如叶片发黄、落果、裂果、病虫害怀疑、树势衰弱、施肥/用药/修剪怎么做等，"
            "通常需要结合树龄、症状细节、图片、天气和近期管理情况，此时只给 1-2 句初步判断，不要直接给完整方案。\n\n"
            "输出要求：\n"
            "- 不要输出 JSON，不要直接向用户索要 age、ext、image 这些字段名。\n"
            "- age 字段表示橘红树树龄，不是人的年龄。\n"
            "- 当信息不足但问题又需要诊断或个性化建议时，正文只做简短初判，最后一行输出 [NEEDS_INFO:yes]。\n"
            "- 当无需补充信息且可以直接完整回答时，最后一行输出 [NEEDS_INFO:no]。"
        )

        if relevant_docs:
            docs_text = "\n\n".join(
                [
                    f"【文档：{doc.title}】\n{doc.content[:1000]}"
                    for doc in relevant_docs
                ]
            )
            system_content += f"\n\n## 知识库内容\n{docs_text}"
        system_content += (
            "\n\n---\n"
            "【格式强制要求】回复的最后一行必须单独输出以下二者之一，不得遗漏：\n"
            "[NEEDS_INFO:yes] 或 [NEEDS_INFO:no]"
        )

        messages.append({"role": "system", "content": system_content})
        messages.extend(self._history_for_model(history))
        messages.append({"role": "user", "content": user_message})
        return messages

    def _has_pending_confirmation(self, history: list[dict[str, Any]]) -> bool:
        if not history:
            return False
        last_message = history[-1]
        return (
            last_message["role"] == "assistant"
            and (
                last_message.get("msg_type") == "confirmation_request"
                or self.CONFIRMATION_PROMPT_PREFIX in last_message["content"]
            )
        )

    def _extract_pending_user_message(self, history: list[dict[str, Any]]) -> str:
        for message in reversed(history[:-1]):
            if message["role"] == "user":
                return message["content"]
        raise ValueError("未找到待补充信息对应的原始问题")

    def _history_for_model(self, history: list[dict[str, Any]]) -> list[dict[str, str]]:
        return [
            {"role": message["role"], "content": message["content"]}
            for message in history
            if "role" in message and "content" in message
        ]

    def _build_search_query(self, original_message: str, ext: str) -> str:
        return f"{original_message}\n{ext}"

    def _build_final_user_message(
        self,
        original_message: str,
        additional_info: dict[str, Any],
        include_original_message: bool,
    ) -> str:
        lines: list[str] = []
        if include_original_message:
            lines.append(f"用户问题：{original_message}")
        lines.append("补充信息：")
        lines.append(f"age: {additional_info['age']}")
        if additional_info["image"]:
            lines.append(f"image: {additional_info['image']}")
        lines.append(f"ext: {additional_info['ext']}")
        lines.append("请结合以上信息给出最终答复。")
        return "\n".join(lines)

    def _format_additional_info(self, additional_info: dict[str, Any]) -> str:
        lines = [f"age: {additional_info['age']}"]
        if additional_info["image"]:
            lines.append(f"image: {additional_info['image']}")
        lines.append(f"ext: {additional_info['ext']}")
        return "\n".join(lines)

    def _trim_history(self, history: list[dict[str, Any]]) -> list[dict[str, Any]]:
        max_messages = self.history_limit * 4
        if len(history) > max_messages:
            return history[-max_messages:]
        return history

    async def _persist_messages(
        self,
        session_id: str,
        user_id: int,
        history: list[dict[str, Any]],
        user_content: str,
        assistant_content: str,
        title_source: str,
        user_msg_type: str = "text",
        assistant_msg_type: str = "text",
    ) -> None:
        history.append({"role": "user", "content": user_content, "msg_type": user_msg_type})
        history.append({"role": "assistant", "content": assistant_content, "msg_type": assistant_msg_type})
        history[:] = self._trim_history(history)
        await self._save_history_to_redis(session_id, history)

        if self.db:
            repo = AISessionRepository(self.db)
            await repo.add_message(session_id, "user", user_content, msg_type=user_msg_type)
            await repo.add_message(session_id, "assistant", assistant_content, msg_type=assistant_msg_type)
            message_count = await repo.get_message_count(session_id)
            if message_count == 2:
                title = title_source[:20] + ("..." if len(title_source) > 20 else "")
                await repo.update_session_title(session_id, title)
            else:
                await repo.update_session_timestamp(session_id)

        await self._update_redis_meta(session_id, user_id, title_source, len(history))
