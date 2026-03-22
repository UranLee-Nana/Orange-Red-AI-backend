"""片区待办事项 Repository"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.zone import ZoneTodo


class ZoneTodoRepository:
    """片区待办事项数据访问层"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, todo_id: int) -> ZoneTodo | None:
        """根据 ID 获取待办事项"""
        return await self.db.get(ZoneTodo, todo_id)

    async def get_by_zone_id(self, zone_id: int) -> list[ZoneTodo]:
        """获取片区的所有待办事项"""
        stmt = (
            select(ZoneTodo)
            .where(ZoneTodo.zone_id == zone_id)
            .order_by(ZoneTodo.sort_order.desc(), ZoneTodo.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def create(self, todo: ZoneTodo) -> ZoneTodo:
        """创建待办事项"""
        self.db.add(todo)
        await self.db.flush()
        await self.db.refresh(todo)
        return todo

    async def update(self, todo: ZoneTodo) -> ZoneTodo:
        """更新待办事项"""
        await self.db.flush()
        await self.db.refresh(todo)
        return todo

    async def delete(self, todo: ZoneTodo) -> None:
        """删除待办事项"""
        await self.db.delete(todo)
        await self.db.flush()
