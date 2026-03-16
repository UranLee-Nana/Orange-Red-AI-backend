from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.banner import Banner


class BannerRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_active_banners(self, position: str) -> list[Banner]:
        stmt = (
            select(Banner)
            .where(Banner.position == position, Banner.is_active == True)
            .order_by(Banner.sort_order.desc(), Banner.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
