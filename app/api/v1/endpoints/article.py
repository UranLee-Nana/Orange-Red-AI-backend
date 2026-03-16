"""文章相关接口"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.schemas.article import (
    ArticleCreate,
    ArticleUpdate,
    ArticleOut,
    ArticleDetailOut,
    ArticleListOut,
    CommentCreate,
    CommentOut,
    CommentListOut,
    ActionResult
)
from app.services.article import ArticleService, ArticleCommentService

router = APIRouter(prefix="/articles", tags=["Articles"])


@router.post("", response_model=ArticleOut, summary="创建文章")
async def create_article(
    data: ArticleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建新文章"""
    article = await ArticleService.create_article(db, data.title, data.content, current_user.id)

    # 构造响应
    result = ArticleOut.model_validate(article)
    result.is_liked = False
    result.is_favorited = False
    return result


@router.get("", response_model=ArticleListOut, summary="获取文章列表")
async def get_article_list(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    author_id: int | None = Query(None, description="作者ID筛选"),
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user)
):
    """获取文章列表，支持分页和作者筛选"""
    user_id = current_user.id if current_user else None
    articles, total, liked_map, favorited_map = await ArticleService.get_article_list(
        db, page, page_size, author_id, user_id
    )

    # 构造响应
    items = []
    for article in articles:
        item = ArticleOut.model_validate(article)
        item.is_liked = liked_map.get(article.id, False)
        item.is_favorited = favorited_map.get(article.id, False)
        items.append(item)

    return ArticleListOut(total=total, page=page, page_size=page_size, items=items)


@router.get("/{article_id}", response_model=ArticleDetailOut, summary="获取文章详情")
async def get_article_detail(
    article_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user)
):
    """获取文章详情，自动增加浏览数"""
    article = await ArticleService.get_article(db, article_id, increment_view=True)

    # 查询当前用户的点赞和收藏状态
    result = ArticleDetailOut.model_validate(article)
    if current_user:
        from app.repositories.article import ArticleLikeRepository, ArticleFavoriteRepository
        liked_ids = await ArticleLikeRepository.get_user_liked_article_ids(db, current_user.id, [article_id])
        favorited_ids = await ArticleFavoriteRepository.get_user_favorited_article_ids(db, current_user.id, [article_id])
        result.is_liked = article_id in liked_ids
        result.is_favorited = article_id in favorited_ids

    return result


@router.put("/{article_id}", response_model=ArticleOut, summary="更新文章")
async def update_article(
    article_id: int,
    data: ArticleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新文章（仅作者可操作）"""
    article = await ArticleService.update_article(db, article_id, current_user.id, data.title, data.content)

    result = ArticleOut.model_validate(article)
    # 查询点赞收藏状态
    from app.repositories.article import ArticleLikeRepository, ArticleFavoriteRepository
    liked_ids = await ArticleLikeRepository.get_user_liked_article_ids(db, current_user.id, [article_id])
    favorited_ids = await ArticleFavoriteRepository.get_user_favorited_article_ids(db, current_user.id, [article_id])
    result.is_liked = article_id in liked_ids
    result.is_favorited = article_id in favorited_ids

    return result


@router.delete("/{article_id}", response_model=ActionResult, summary="删除文章")
async def delete_article(
    article_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除文章（仅作者可操作）"""
    await ArticleService.delete_article(db, article_id, current_user.id)
    return ActionResult(success=True, message="文章已删除")


@router.post("/{article_id}/like", response_model=ActionResult, summary="点赞/取消点赞")
async def like_article(
    article_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """点赞或取消点赞文章"""
    is_liked = await ArticleService.like_article(db, article_id, current_user.id)
    message = "点赞成功" if is_liked else "取消点赞"
    return ActionResult(success=True, message=message)


@router.post("/{article_id}/favorite", response_model=ActionResult, summary="收藏/取消收藏")
async def favorite_article(
    article_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """收藏或取消收藏文章"""
    is_favorited = await ArticleService.favorite_article(db, article_id, current_user.id)
    message = "收藏成功" if is_favorited else "取消收藏"
    return ActionResult(success=True, message=message)


# ============ 评论相关接口 ============

@router.post("/{article_id}/comments", response_model=CommentOut, summary="创建评论")
async def create_comment(
    article_id: int,
    data: CommentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建评论或子评论"""
    comment = await ArticleCommentService.create_comment(
        db, article_id, current_user.id, data.content, data.parent_id, data.reply_to_user_id
    )
    return CommentOut.model_validate(comment)


@router.get("/{article_id}/comments", response_model=CommentListOut, summary="获取评论列表")
async def get_comment_list(
    article_id: int,
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: AsyncSession = Depends(get_db)
):
    """获取文章的评论列表（包含子评论）"""
    comments, total = await ArticleCommentService.get_comment_list(db, article_id, page, page_size)

    items = [CommentOut.model_validate(c) for c in comments]
    return CommentListOut(total=total, page=page, page_size=page_size, items=items)


@router.delete("/comments/{comment_id}", response_model=ActionResult, summary="删除评论")
async def delete_comment(
    comment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除评论（仅评论作者可操作）"""
    await ArticleCommentService.delete_comment(db, comment_id, current_user.id)
    return ActionResult(success=True, message="评论已删除")
