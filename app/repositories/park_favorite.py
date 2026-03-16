"""游园收藏 Repository"""

from sqlalchemy import select, func, and_, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.park_favorite import ParkFavorite
from app.models.smart_park import SmartPark


class ParkFavoriteRepository:
    """游园收藏数据访问层"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def add_favorite(self, user_id: int, park_id: int) -> ParkFavorite:
        """添加收藏"""
        favorite = ParkFavorite(user_id=user_id, park_id=park_id)
        self.db.add(favorite)
        await self.db.commit()
        await self.db.refresh(favorite)
        return favorite

    async def remove_favorite(self, user_id: int, park_id: int) -> None:
        """取消收藏"""
        stmt = delete(ParkFavorite).where(
            and_(
                ParkFavorite.user_id == user_id,
                ParkFavorite.park_id == park_id,
            )
        )
        await self.db.execute(stmt)
        await self.db.commit()

    async def is_favorited(self, user_id: int, park_id: int) -> bool:
        """检查是否已收藏"""
        stmt = select(ParkFavorite).where(
            and_(
                ParkFavorite.user_id == user_id,
                ParkFavorite.park_id == park_id,
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def get_user_favorites(
        self, user_id: int, page: int = 1, page_size: int = 20
    ) -> tuple[list[SmartPark], int]:
        """
        获取用户的收藏列表

        Args:
            user_id: 用户 ID
            page: 页码
            page_size: 每页数量

        Returns:
            (游园列表, 总数)
        """
        # 查询总数
        count_stmt = (
            select(func.count())
            .select_from(ParkFavorite)
            .join(SmartPark, ParkFavorite.park_id == SmartPark.id)
            .where(
                and_(
                    ParkFavorite.user_id == user_id,
                    SmartPark.is_active == True,
                )
            )
        )
        total_result = await self.db.execute(count_stmt)
        total = total_result.scalar_one()

        # 分页查询
        offset = (page - 1) * page_size
        stmt = (
            select(SmartPark)
            .join(ParkFavorite, SmartPark.id == ParkFavorite.park_id)
            .where(
                and_(
                    ParkFavorite.user_id == user_id,
                    SmartPark.is_active == True,
                )
            )
            .order_by(ParkFavorite.created_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        result = await self.db.execute(stmt)
        parks = list(result.scalars().all())

        return parks, total

    async def get_favorited_park_ids(self, user_id: int, park_ids: list[int]) -> set[int]:
        """
        批量检查游园是否已收藏

        Args:
            user_id: 用户 ID
            park_ids: 游园 ID 列表

        Returns:
            已收藏的游园 ID 集合
        """
        if not park_ids:
            return set()

        stmt = select(ParkFavorite.park_id).where(
            and_(
                ParkFavorite.user_id == user_id,
                ParkFavorite.park_id.in_(park_ids),
            )
        )
        result = await self.db.execute(stmt)
        return set(result.scalars().all())
