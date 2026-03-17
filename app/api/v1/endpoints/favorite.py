"""统一收藏/喜欢列表接口"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.schemas.favorite import (
    FavoriteType,
    LikeType,
    FavoriteListOut,
    LikeListOut,
)
from app.services.favorite import FavoriteService, LikeService

router = APIRouter(prefix="/me", tags=["MyCollections"])


@router.get(
    "/favorites",
    response_model=FavoriteListOut,
    summary="获取我的收藏列表（分类）",
    description="获取当前用户的收藏列表，按类型分类：park=景点, article=文章, recipe=食谱",
    response_model_exclude_none=True,
)
async def get_my_favorites(
    type: FavoriteType = Query(..., description="收藏类型: park=景点, article=文章, recipe=食谱"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FavoriteListOut:
    """获取我的收藏列表"""
    return await FavoriteService.get_favorites(db, current_user.id, type, page, page_size)


@router.get(
    "/likes",
    response_model=LikeListOut,
    summary="获取我的喜欢列表（分类）",
    description="获取当前用户的喜欢列表，按类型分类：article=文章, recipe=食谱",
    response_model_exclude_none=True,
)
async def get_my_likes(
    type: LikeType = Query(..., description="喜欢类型: article=文章, recipe=食谱"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LikeListOut:
    """获取我的喜欢列表"""
    return await LikeService.get_likes(db, current_user.id, type, page, page_size)
