"""AI 对话会话 Repository"""

from datetime import datetime
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.ai_session import AISession, AIMessage


class AISessionRepository:
    """AI 会话数据访问层"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_session(self, session_id: str, user_id: int, title: str) -> AISession:
        """创建会话"""
        session = AISession(
            session_id=session_id,
            user_id=user_id,
            title=title,
        )
        self.db.add(session)
        await self.db.commit()
        await self.db.refresh(session)
        return session

    async def get_session_by_id(self, session_id: str) -> AISession | None:
        """根据 session_id 获取会话"""
        stmt = select(AISession).where(AISession.session_id == session_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_session_with_messages(self, session_id: str) -> AISession | None:
        """获取会话及其所有消息"""
        stmt = (
            select(AISession)
            .where(AISession.session_id == session_id)
            .options(selectinload(AISession.messages))
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_sessions(
        self, user_id: int, page: int = 1, page_size: int = 20,
        since: datetime | None = None,
    ) -> tuple[list[AISession], int]:
        """获取用户的会话列表（分页，可按时间过滤）"""
        base_cond = AISession.user_id == user_id
        if since:
            base_cond = and_(base_cond, AISession.updated_at >= since)

        # 查询总数
        count_stmt = select(func.count()).select_from(AISession).where(base_cond)
        total_result = await self.db.execute(count_stmt)
        total = total_result.scalar_one()

        # 分页查询
        offset = (page - 1) * page_size
        stmt = (
            select(AISession)
            .where(base_cond)
            .order_by(AISession.updated_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        result = await self.db.execute(stmt)
        sessions = list(result.scalars().all())

        return sessions, total

    async def update_session_title(self, session_id: str, title: str) -> None:
        """更新会话标题"""
        session = await self.get_session_by_id(session_id)
        if session:
            session.title = title
            session.updated_at = datetime.now()
            await self.db.commit()

    async def update_session_timestamp(self, session_id: str) -> None:
        """更新会话时间戳"""
        session = await self.get_session_by_id(session_id)
        if session:
            session.updated_at = datetime.now()
            await self.db.commit()

    async def delete_session(self, session_id: str) -> None:
        """删除会话（级联删除消息）"""
        session = await self.get_session_by_id(session_id)
        if session:
            await self.db.delete(session)
            await self.db.commit()

    async def add_message(self, session_id: str, role: str, content: str, msg_type: str = "text") -> AIMessage:
        """添加消息"""
        message = AIMessage(
            session_id=session_id,
            role=role,
            content=content,
            msg_type=msg_type,
        )
        self.db.add(message)
        await self.db.commit()
        await self.db.refresh(message)
        return message

    async def get_session_messages(self, session_id: str, limit: int | None = None) -> list[AIMessage]:
        """获取会话的消息列表"""
        stmt = (
            select(AIMessage)
            .where(AIMessage.session_id == session_id)
            .order_by(AIMessage.created_at.asc())
        )
        if limit:
            stmt = stmt.limit(limit)

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_message_count(self, session_id: str) -> int:
        """获取会话的消息数量"""
        stmt = select(func.count()).select_from(AIMessage).where(AIMessage.session_id == session_id)
        result = await self.db.execute(stmt)
        return result.scalar_one()
