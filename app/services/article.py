"""文章 Service"""
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessError
from app.models.article import Article, ArticleLike, ArticleFavorite, ArticleComment
from app.repositories.article import (
    ArticleRepository,
    ArticleLikeRepository,
    ArticleFavoriteRepository,
    ArticleCommentRepository
)


class ArticleService:
    """文章业务逻辑层"""

    @staticmethod
    async def create_article(db: AsyncSession, title: str, content: str, author_id: int) -> Article:
        """创建文章"""
        article = await ArticleRepository.create(db, title, content, author_id)
        await db.commit()
        return article

    @staticmethod
    async def get_article(db: AsyncSession, article_id: int, increment_view: bool = False) -> Article:
        """获取文章详情"""
        article = await ArticleRepository.get_by_id(db, article_id)
        if not article:
            raise BusinessError(code="ARTICLE_NOT_FOUND", message="文章不存在", status_code=404)

        # 增加浏览数
        if increment_view:
            await ArticleRepository.increment_view_count(db, article_id)
            await db.commit()

        return article

    @staticmethod
    async def get_article_list(
        db: AsyncSession,
        page: int = 1,
        page_size: int = 20,
        author_id: int | None = None,
        current_user_id: int | None = None
    ) -> tuple[list[Article], int, dict[int, bool], dict[int, bool]]:
        """获取文章列表，返回文章列表、总数、点赞状态、收藏状态"""
        articles, total = await ArticleRepository.get_list(db, page, page_size, author_id)

        # 查询当前用户的点赞和收藏状态
        liked_map = {}
        favorited_map = {}
        if current_user_id and articles:
            article_ids = [a.id for a in articles]
            liked_ids = await ArticleLikeRepository.get_user_liked_article_ids(db, current_user_id, article_ids)
            favorited_ids = await ArticleFavoriteRepository.get_user_favorited_article_ids(db, current_user_id, article_ids)

            liked_map = {aid: aid in liked_ids for aid in article_ids}
            favorited_map = {aid: aid in favorited_ids for aid in article_ids}

        return articles, total, liked_map, favorited_map

    @staticmethod
    async def update_article(
        db: AsyncSession,
        article_id: int,
        user_id: int,
        title: str | None = None,
        content: str | None = None
    ) -> Article:
        """更新文章"""
        article = await ArticleRepository.get_by_id(db, article_id)
        if not article:
            raise BusinessError(code="ARTICLE_NOT_FOUND", message="文章不存在", status_code=404)

        # 权限检查：只有作者可以修改
        if article.author_id != user_id:
            raise BusinessError(code="PERMISSION_DENIED", message="无权修改此文章", status_code=403)

        article = await ArticleRepository.update(db, article, title=title, content=content)
        await db.commit()
        return article

    @staticmethod
    async def delete_article(db: AsyncSession, article_id: int, user_id: int) -> None:
        """删除文章"""
        article = await ArticleRepository.get_by_id(db, article_id)
        if not article:
            raise BusinessError(code="ARTICLE_NOT_FOUND", message="文章不存在", status_code=404)

        # 权限检查：只有作者可以删除
        if article.author_id != user_id:
            raise BusinessError(code="PERMISSION_DENIED", message="无权删除此文章", status_code=403)

        await ArticleRepository.delete(db, article)
        await db.commit()

    @staticmethod
    async def like_article(db: AsyncSession, article_id: int, user_id: int) -> bool:
        """成功点赞（True）或取消点赞（False）"""
        # 检查文章是否存在
        article = await ArticleRepository.get_by_id(db, article_id)
        if not article:
            raise BusinessError(code="ARTICLE_NOT_FOUND", message="文章不存在", status_code=404)

        # 检查是否已点赞
        existing_like = await ArticleLikeRepository.get_by_article_and_user(db, article_id, user_id)

        if existing_like:
            # 取消点赞
            await ArticleLikeRepository.delete(db, existing_like)
            article.like_count = max(0, article.like_count - 1)
            await db.commit()
            return False
        else:
            # 点赞
            await ArticleLikeRepository.create(db, article_id, user_id)
            article.like_count += 1
            await db.commit()
            return True

    @staticmethod
    async def favorite_article(db: AsyncSession, article_id: int, user_id: int) -> bool:
        """收藏文章，返回是否成功收藏（True）或取消收藏（False）"""
        # 检查文章是否存在
        article = await ArticleRepository.get_by_id(db, article_id)
        if not article:
            raise BusinessError(code="ARTICLE_NOT_FOUND", message="文章不存在", status_code=404)

        # 检查是否已收藏
        existing_favorite = await ArticleFavoriteRepository.get_by_article_and_user(db, article_id, user_id)

        if existing_favorite:
            # 取消收藏
            await ArticleFavoriteRepository.delete(db, existing_favorite)
            article.favorite_count = max(0, article.favorite_count - 1)
            await db.commit()
            return False
        else:
            # 收藏
            await ArticleFavoriteRepository.create(db, article_id, user_id)
            article.favorite_count += 1
            await db.commit()
            return True


class ArticleCommentService:
    """文章评论业务逻辑层"""

    @staticmethod
    async def create_comment(
        db: AsyncSession,
        article_id: int,
        user_id: int,
        content: str,
        parent_id: int | None = None,
        reply_to_user_id: int | None = None
    ) -> ArticleComment:
        """创建评论"""
        # 检查文章是否存在
        article = await ArticleRepository.get_by_id(db, article_id)
        if not article:
            raise BusinessError(code="ARTICLE_NOT_FOUND", message="文章不存在", status_code=404)

        # 如果是子评论，检查父评论是否存在
        if parent_id:
            parent_comment = await ArticleCommentRepository.get_by_id(db, parent_id)
            if not parent_comment:
                raise BusinessError(code="PARENT_NOT_FOUND", message="父评论不存在", status_code=404)
            if parent_comment.article_id != article_id:
                raise BusinessError(code="INVALID_PARENT_COMMENT", message="父评论不属于该文章", status_code=400)

        # 创建评论
        comment = await ArticleCommentRepository.create(
            db, article_id, user_id, content, parent_id, reply_to_user_id
        )

        # 更新文章评论数
        article.comment_count += 1

        await db.commit()

        # 重新加载评论以获取关系数据
        await db.refresh(comment)
        comment = await ArticleCommentRepository.get_by_id(db, comment.id)
        return comment

    @staticmethod
    async def get_comment_list(
        db: AsyncSession,
        article_id: int,
        page: int = 1,
        page_size: int = 20
    ) -> tuple[list[ArticleComment], int]:
        """获取文章评论列表"""
        # 检查文章是否存在
        article = await ArticleRepository.get_by_id(db, article_id)
        if not article:
            raise BusinessError(code="ARTICLE_NOT_FOUND", message="文章不存在", status_code=404)

        comments, total = await ArticleCommentRepository.get_list_by_article(db, article_id, page, page_size)
        return comments, total

    @staticmethod
    async def delete_comment(db: AsyncSession, comment_id: int, user_id: int) -> None:
        """删除评论"""
        comment = await ArticleCommentRepository.get_by_id(db, comment_id)
        if not comment:
            raise BusinessError(code="COMMENT_NOT_FOUND", message="评论不存在", status_code=404)

        # 权限检查：只有评论作者可以删除
        if comment.user_id != user_id:
            raise BusinessError(code="PERMISSION_DENIED", message="无权删除此评论", status_code=403)

        # 更新文章评论数（包括子评论）
        article = await ArticleRepository.get_by_id(db, comment.article_id)
        if article:
            # 计算要删除的评论数（包括所有子评论）
            delete_count = 1 + len(comment.replies)
            article.comment_count = max(0, article.comment_count - delete_count)

        await ArticleCommentRepository.delete(db, comment)
        await db.commit()
