from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.banner import BannerRepository
from app.schemas.banner import BannerItemOut, BannerListOut


class BannerService:
    def __init__(self, db: AsyncSession):
        self.repo = BannerRepository(db)

    async def get_home_banners(self) -> BannerListOut:
        return await self._get_banners("home")

    async def get_market_banners(self) -> BannerListOut:
        return await self._get_banners("market")

    async def _get_banners(self, position: str) -> BannerListOut:
        banners = await self.repo.get_active_banners(position)
        return BannerListOut(items=[BannerItemOut.model_validate(banner) for banner in banners])
