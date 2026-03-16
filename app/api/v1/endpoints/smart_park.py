"""智慧游园接口"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.schemas.smart_park import (
    SmartParkListResponse,
    SmartParkDetailOut,
    FavoriteActionResponse,
)
from app.services.smart_park import SmartParkService

router = APIRouter(prefix="/smart-parks", tags=["SmartPark"])


@router.get(
    "",
    response_model=SmartParkListResponse,
    summary="获取游园列表",
    description="获取智慧游园列表，支持分页和关键词搜索",
    response_model_exclude_none=True,
)
async def get_park_list(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    keyword: str | None = Query(None, description="关键词搜索（在名称、地区和地址中模糊匹配）"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SmartParkListResponse:
    """获取游园列表"""
    service = SmartParkService(db)
    return await service.get_park_list(page, page_size, keyword, current_user.id)


@router.get(
    "/favorites",
    response_model=SmartParkListResponse,
    summary="获取我的收藏",
    description="获取当前用户收藏的游园列表",
    response_model_exclude_none=True,
)
async def get_my_favorites(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SmartParkListResponse:
    """获取我的收藏列表"""
    service = SmartParkService(db)
    return await service.get_my_favorites(current_user.id, page, page_size)


@router.get(
    "/{park_id}",
    response_model=SmartParkDetailOut,
    summary="获取游园详情",
    description="获取指定游园的详细信息，包括开放时间、简介和路线图",
    response_model_exclude_none=True,
)
async def get_park_detail(
    park_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SmartParkDetailOut:
    """获取游园详情"""
    service = SmartParkService(db)
    return await service.get_park_detail(park_id, current_user.id)


@router.post(
    "/{park_id}/favorite",
    response_model=FavoriteActionResponse,
    summary="收藏/取消收藏游园",
    description="切换游园的收藏状态，如果已收藏则取消收藏，如果未收藏则添加收藏",
    response_model_exclude_none=True,
)
async def toggle_favorite(
    park_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FavoriteActionResponse:
    """收藏/取消收藏游园"""
    service = SmartParkService(db)
    return await service.toggle_favorite(current_user.id, park_id)
