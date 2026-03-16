from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.schemas.banner import BannerListOut
from app.services.banner import BannerService

router = APIRouter(prefix="/banners", tags=["Banner"])


@router.get(
    "/home",
    response_model=BannerListOut,
    response_model_exclude_none=True,

)
async def get_home_banners(
    db: AsyncSession = Depends(get_db),
) -> BannerListOut:
    service = BannerService(db)
    return await service.get_home_banners()


@router.get(
    "/market",
    response_model=BannerListOut,
    response_model_exclude_none=True,
)
async def get_market_banners(
    db: AsyncSession = Depends(get_db),
) -> BannerListOut:
    service = BannerService(db)
    return await service.get_market_banners()
