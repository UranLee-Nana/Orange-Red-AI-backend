"""智慧游园 Repository"""

from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.smart_park import SmartPark


class SmartParkRepository:
    """智慧游园数据访问层"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, park_id: int) -> SmartPark | None:
        """根据 ID 获取游园"""
        return await self.db.get(SmartPark, park_id)

    async def get_list(
        self,
        page: int = 1,
        page_size: int = 20,
        keyword: str | None = None,
    ) -> tuple[list[SmartPark], int]:
        """
        分页获取游园列表

        Args:
            page: 页码
            page_size: 每页数量
            keyword: 关键词搜索（可选，在名称、地区和地址中模糊匹配）

        Returns:
            (游园列表, 总数)
        """
        # 构建基础查询条件
        stmt = select(SmartPark).where(SmartPark.is_active == True)

        # 关键词搜索（在名称、地区和地址中模糊匹配）
        if keyword:
            search_pattern = f"%{keyword}%"
            stmt = stmt.where(
                or_(
                    SmartPark.name.like(search_pattern),
                    SmartPark.region.like(search_pattern),
                    SmartPark.address.like(search_pattern),
                )
            )

        # 查询总数
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total_result = await self.db.execute(count_stmt)
        total = total_result.scalar_one()

        # 分页查询
        offset = (page - 1) * page_size
        stmt = (
            stmt.order_by(SmartPark.sort_order.desc(), SmartPark.created_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        result = await self.db.execute(stmt)
        parks = list(result.scalars().all())

        return parks, total
