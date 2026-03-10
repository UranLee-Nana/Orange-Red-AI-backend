"""AI 对话服务 - 多轮对话管理（混合存储：Redis + MySQL）"""

import json
import uuid
from typing import Any

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.repositories.ai_session import AISessionRepository
from app.services.document_service import document_service
from app.utils.kimi_client import kimi_client

logger = get_logger(__name__)


class AIService:
    """AI 对话服务 - 混合存储策略"""

    SYSTEM_PROMPT = """你是一个专业的 AI 助手，基于提供的知识库文档回答用户问题。

规则：
1. 优先使用知识库中的信息回答问题
2. 如果知识库中没有相关信息，可以基于常识回答，但要明确告知用户
3. 回答要准确、简洁、友好
4. 支持多轮对话，可以结合上下文理解用户意图
"""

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

    async def chat(self, session_id: str, user_id: int, user_message: str) -> str:
        """
        处理用户消息（双写策略）

        Args:
            session_id: 会话 ID
            user_id: 用户 ID
            user_message: 用户消息

        Returns:
            AI 回复
        """
        # 1. 加载历史对话（优先 Redis，降级 MySQL）
        history = await self._load_history(session_id)

        # 2. 检索相关文档
        relevant_docs = document_service.search(user_message, top_k=3)
        logger.info(f"检索到 {len(relevant_docs)} 个相关文档")

        # 3. 构建 prompt
        messages = self._build_messages(history, relevant_docs, user_message)

        # 4. 调用 Kimi API
        ai_response = await kimi_client.chat_completion(messages)

        # 5. 保存对话（双写：Redis + MySQL）
        history.append({"role": "user", "content": user_message})
        history.append({"role": "assistant", "content": ai_response})

        # 限制历史长度（每轮 = user + assistant 2 条消息）
        max_messages = self.history_limit * 2
        if len(history) > max_messages:
            history = history[-max_messages:]

        # 保存到 Redis（热数据）
        await self._save_history_to_redis(session_id, history)

        # 保存到 MySQL（持久化）
        if self.db:
            repo = AISessionRepository(self.db)
            await repo.add_message(session_id, "user", user_message)
            await repo.add_message(session_id, "assistant", ai_response)

            # 如果是第一条消息，更新标题
            message_count = await repo.get_message_count(session_id)
            if message_count == 2:  # 第一轮对话（user + assistant）
                title = user_message[:20] + ("..." if len(user_message) > 20 else "")
                await repo.update_session_title(session_id, title)
            else:
                await repo.update_session_timestamp(session_id)

        # 更新 Redis 元数据
        await self._update_redis_meta(session_id, user_id, user_message, len(history))

        logger.info(f"会话 {session_id} 完成对话，历史长度: {len(history)}")
        return ai_response

    async def get_user_sessions(
        self, user_id: int, page: int = 1, page_size: int = 20
    ) -> tuple[list[dict[str, Any]], int]:
        """
        获取用户的会话列表（优先 MySQL，降级 Redis）

        Args:
            user_id: 用户 ID
            page: 页码
            page_size: 每页数量

        Returns:
            (会话列表, 总数)
        """
        # 优先从 MySQL 读取（持久化数据）
        if self.db:
            repo = AISessionRepository(self.db)
            sessions_orm, total = await repo.get_user_sessions(user_id, page, page_size)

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
                {"role": msg.role, "content": msg.content}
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

    async def _load_history(self, session_id: str) -> list[dict[str, str]]:
        """加载对话历史（优先 Redis，降级 MySQL）"""
        # 1. 尝试从 Redis 加载
        history = await self._load_history_from_redis(session_id)
        if history:
            return history

        # 2. 降级：从 MySQL 加载
        if self.db:
            repo = AISessionRepository(self.db)
            messages = await repo.get_session_messages(session_id)
            history = [{"role": msg.role, "content": msg.content} for msg in messages]

            # 回写到 Redis
            if history:
                await self._save_history_to_redis(session_id, history)

            return history

        return []

    async def _load_history_from_redis(self, session_id: str) -> list[dict[str, str]]:
        """从 Redis 加载对话历史"""
        key = f"ai:session:{session_id}"
        data = await self.redis.get(key)
        if data:
            return json.loads(data)
        return []

    async def _save_history_to_redis(
        self, session_id: str, history: list[dict[str, str]]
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
        history: list[dict[str, str]],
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
        messages.extend(history)
        messages.append({"role": "user", "content": user_message})

        return messages
