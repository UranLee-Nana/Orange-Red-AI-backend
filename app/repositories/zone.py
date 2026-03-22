"""片区管理 Repository"""

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.zone import Zone


class ZoneRepository:
    """片区数据访问层"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, zone_id: int) -> Zone | None:
        """根据 ID 获取片区（含待办事项）"""
        stmt = (
            select(Zone)
            .where(Zone.id == zone_id)
            .options(selectinload(Zone.todos))
            .execution_options(populate_existing=True)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_code(self, code: str) -> Zone | None:
        """根据唯一标识获取片区（含待办事项）"""
        stmt = (
            select(Zone)
            .where(Zone.code == code)
            .options(selectinload(Zone.todos))
            .execution_options(populate_existing=True)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_list(
        self,
        page: int = 1,
        page_size: int = 20,
        keyword: str | None = None,
    ) -> tuple[list[Zone], int]:
        """
        分页获取片区列表

        Args:
            page: 页码
            page_size: 每页数量
            keyword: 关键词搜索（名称、地址模糊匹配）

        Returns:
            (片区列表, 总数)
        """
        stmt = select(Zone).where(Zone.is_active == True)

        if keyword:
            search_pattern = f"%{keyword}%"
            stmt = stmt.where(
                Zone.name.like(search_pattern) | Zone.address.like(search_pattern)
            )

        # 查询总数
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total_result = await self.db.execute(count_stmt)
        total = total_result.scalar_one()

        # 分页查询
        offset = (page - 1) * page_size
        stmt = (
            stmt.order_by(Zone.sort_order.desc(), Zone.created_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        result = await self.db.execute(stmt)
        zones = list(result.scalars().all())

        return zones, total

    async def create(self, zone: Zone) -> Zone:
        """创建片区"""
        self.db.add(zone)
        await self.db.flush()
        await self.db.refresh(zone)
        return zone

    async def update(self, zone: Zone) -> Zone:
        """更新片区"""
        await self.db.flush()
        await self.db.refresh(zone)
        return zone

    async def delete(self, zone: Zone) -> None:
        """删除片区"""
        await self.db.delete(zone)
        await self.db.flush()
