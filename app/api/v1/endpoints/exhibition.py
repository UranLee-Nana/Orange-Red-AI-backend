"""展厅动态相关接口"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.schemas.exhibition import (
    ExhibitionCreate,
    ExhibitionUpdate,
    ExhibitionOut,
    ExhibitionDetailOut,
    ExhibitionListOut,
    ExhibitionCommentCreate,
    ExhibitionCommentOut,
    ExhibitionCommentListOut,
    ActionResult
)
from app.services.exhibition import ExhibitionService, ExhibitionCommentService

router = APIRouter(prefix="/exhibitions", tags=["Exhibitions"])


@router.post("", response_model=ExhibitionOut, summary="创建展厅动态")
async def create_exhibition(
    data: ExhibitionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建新展厅动态"""
    exhibition = await ExhibitionService.create_exhibition(db, data.title, data.content, current_user.id)

    result = ExhibitionOut.model_validate(exhibition)
    result.is_liked = False
    result.is_favorited = False
    return result


@router.get("", response_model=ExhibitionListOut, summary="获取展厅动态列表")
async def get_exhibition_list(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    author_id: int | None = Query(None, description="作者ID筛选"),
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user)
):
    """获取展厅动态列表，支持分页和作者筛选"""
    user_id = current_user.id if current_user else None
    exhibitions, total, liked_map, favorited_map = await ExhibitionService.get_exhibition_list(
        db, page, page_size, author_id, user_id
    )

    items = []
    for exhibition in exhibitions:
        item = ExhibitionOut.model_validate(exhibition)
        item.is_liked = liked_map.get(exhibition.id, False)
        item.is_favorited = favorited_map.get(exhibition.id, False)
        items.append(item)

    return ExhibitionListOut(total=total, page=page, page_size=page_size, items=items)


@router.get("/{exhibition_id}", response_model=ExhibitionDetailOut, summary="获取展厅动态详情")
async def get_exhibition_detail(
    exhibition_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user)
):
    """获取展厅动态详情，自动增加浏览数"""
    exhibition = await ExhibitionService.get_exhibition(db, exhibition_id, increment_view=True)

    result = ExhibitionDetailOut.model_validate(exhibition)
    if current_user:
        from app.repositories.exhibition import ExhibitionLikeRepository, ExhibitionFavoriteRepository
        liked_ids = await ExhibitionLikeRepository.get_user_liked_exhibition_ids(db, current_user.id, [exhibition_id])
        favorited_ids = await ExhibitionFavoriteRepository.get_user_favorited_exhibition_ids(db, current_user.id, [exhibition_id])
        result.is_liked = exhibition_id in liked_ids
        result.is_favorited = exhibition_id in favorited_ids

    return result


@router.put("/{exhibition_id}", response_model=ExhibitionOut, summary="更新展厅动态")
async def update_exhibition(
    exhibition_id: int,
    data: ExhibitionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新展厅动态（仅作者可操作）"""
    exhibition = await ExhibitionService.update_exhibition(db, exhibition_id, current_user.id, data.title, data.content)

    result = ExhibitionOut.model_validate(exhibition)
    from app.repositories.exhibition import ExhibitionLikeRepository, ExhibitionFavoriteRepository
    liked_ids = await ExhibitionLikeRepository.get_user_liked_exhibition_ids(db, current_user.id, [exhibition_id])
    favorited_ids = await ExhibitionFavoriteRepository.get_user_favorited_exhibition_ids(db, current_user.id, [exhibition_id])
    result.is_liked = exhibition_id in liked_ids
    result.is_favorited = exhibition_id in favorited_ids

    return result


@router.delete("/{exhibition_id}", response_model=ActionResult, summary="删除展厅动态")
async def delete_exhibition(
    exhibition_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除展厅动态（仅作者可操作）"""
    await ExhibitionService.delete_exhibition(db, exhibition_id, current_user.id)
    return ActionResult(success=True, message="展厅动态已删除")


@router.post("/{exhibition_id}/like", response_model=ActionResult, summary="点赞/取消点赞")
async def like_exhibition(
    exhibition_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """点赞或取消点赞展厅动态"""
    is_liked = await ExhibitionService.like_exhibition(db, exhibition_id, current_user.id)
    message = "点赞成功" if is_liked else "取消点赞"
    return ActionResult(success=True, message=message)


@router.post("/{exhibition_id}/favorite", response_model=ActionResult, summary="收藏/取消收藏")
async def favorite_exhibition(
    exhibition_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """收藏或取消收藏展厅动态"""
    is_favorited = await ExhibitionService.favorite_exhibition(db, exhibition_id, current_user.id)
    message = "收藏成功" if is_favorited else "取消收藏"
    return ActionResult(success=True, message=message)


# ============ 评论相关接口 ============

@router.post("/{exhibition_id}/comments", response_model=ExhibitionCommentOut, summary="创建评论")
async def create_comment(
    exhibition_id: int,
    data: ExhibitionCommentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建评论或子评论"""
    comment = await ExhibitionCommentService.create_comment(
        db, exhibition_id, current_user.id, data.content, data.parent_id, data.reply_to_user_id
    )
    return ExhibitionCommentOut.model_validate(comment)


@router.get("/{exhibition_id}/comments", response_model=ExhibitionCommentListOut, summary="获取评论列表")
async def get_comment_list(
    exhibition_id: int,
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: AsyncSession = Depends(get_db)
):
    """获取展厅动态的评论列表（包含子评论）"""
    comments, total = await ExhibitionCommentService.get_comment_list(db, exhibition_id, page, page_size)

    items = [ExhibitionCommentOut.model_validate(c) for c in comments]
    return ExhibitionCommentListOut(total=total, page=page, page_size=page_size, items=items)


@router.delete("/comments/{comment_id}", response_model=ActionResult, summary="删除评论")
async def delete_comment(
    comment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除评论（仅评论作者可操作）"""
    await ExhibitionCommentService.delete_comment(db, comment_id, current_user.id)
    return ActionResult(success=True, message="评论已删除")
