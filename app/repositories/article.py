"""文章 Repository"""
from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.article import Article, ArticleLike, ArticleFavorite, ArticleComment


class ArticleRepository:
    """文章数据访问层"""

    @staticmethod
    async def create(db: AsyncSession, title: str, content: str, author_id: int) -> Article:
        """创建文章"""
        article = Article(title=title, content=content, author_id=author_id)
        db.add(article)
        await db.flush()
        await db.refresh(article)
        return article

    @staticmethod
    async def get_by_id(db: AsyncSession, article_id: int) -> Article | None:
        """根据ID获取文章"""
        stmt = select(Article).where(Article.id == article_id).options(
            selectinload(Article.author)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_list(
        db: AsyncSession,
        page: int = 1,
        page_size: int = 20,
        author_id: int | None = None
    ) -> tuple[list[Article], int]:
        """获取文章列表"""
        # 构建查询条件
        conditions = []
        if author_id:
            conditions.append(Article.author_id == author_id)

        # 查询总数
        count_stmt = select(func.count(Article.id))
        if conditions:
            count_stmt = count_stmt.where(and_(*conditions))
        total_result = await db.execute(count_stmt)
        total = total_result.scalar_one()

        # 查询列表
        stmt = select(Article).options(selectinload(Article.author))
        if conditions:
            stmt = stmt.where(and_(*conditions))
        stmt = stmt.order_by(desc(Article.created_at)).offset((page - 1) * page_size).limit(page_size)

        result = await db.execute(stmt)
        articles = list(result.scalars().all())

        return articles, total

    @staticmethod
    async def update(db: AsyncSession, article: Article, **kwargs) -> Article:
        """更新文章"""
        for key, value in kwargs.items():
            if value is not None and hasattr(article, key):
                setattr(article, key, value)
        await db.flush()
        await db.refresh(article)
        return article

    @staticmethod
    async def delete(db: AsyncSession, article: Article) -> None:
        """删除文章"""
        await db.delete(article)
        await db.flush()

    @staticmethod
    async def increment_view_count(db: AsyncSession, article_id: int) -> None:
        """增加浏览数"""
        article = await ArticleRepository.get_by_id(db, article_id)
        if article:
            article.view_count += 1
            await db.flush()


class ArticleLikeRepository:
    """文章点赞 Repository"""

    @staticmethod
    async def create(db: AsyncSession, article_id: int, user_id: int) -> ArticleLike:
        """创建点赞"""
        like = ArticleLike(article_id=article_id, user_id=user_id)
        db.add(like)
        await db.flush()
        return like

    @staticmethod
    async def get_by_article_and_user(
        db: AsyncSession, article_id: int, user_id: int
    ) -> ArticleLike | None:
        """查询用户是否点赞"""
        stmt = select(ArticleLike).where(
            and_(ArticleLike.article_id == article_id, ArticleLike.user_id == user_id)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def delete(db: AsyncSession, like: ArticleLike) -> None:
        """删除点赞"""
        await db.delete(like)
        await db.flush()

    @staticmethod
    async def get_user_liked_article_ids(
        db: AsyncSession, user_id: int, article_ids: list[int]
    ) -> set[int]:
        """批量查询用户点赞的文章ID"""
        if not article_ids:
            return set()
        stmt = select(ArticleLike.article_id).where(
            and_(ArticleLike.user_id == user_id, ArticleLike.article_id.in_(article_ids))
        )
        result = await db.execute(stmt)
        return set(result.scalars().all())


class ArticleFavoriteRepository:
    """文章收藏 Repository"""

    @staticmethod
    async def create(db: AsyncSession, article_id: int, user_id: int) -> ArticleFavorite:
        """创建收藏"""
        favorite = ArticleFavorite(article_id=article_id, user_id=user_id)
        db.add(favorite)
        await db.flush()
        return favorite

    @staticmethod
    async def get_by_article_and_user(
        db: AsyncSession, article_id: int, user_id: int
    ) -> ArticleFavorite | None:
        """查询用户是否收藏"""
        stmt = select(ArticleFavorite).where(
            and_(ArticleFavorite.article_id == article_id, ArticleFavorite.user_id == user_id)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def delete(db: AsyncSession, favorite: ArticleFavorite) -> None:
        """删除收藏"""
        await db.delete(favorite)
        await db.flush()

    @staticmethod
    async def get_user_favorited_article_ids(
        db: AsyncSession, user_id: int, article_ids: list[int]
    ) -> set[int]:
        """批量查询用户收藏的文章ID"""
        if not article_ids:
            return set()
        stmt = select(ArticleFavorite.article_id).where(
            and_(ArticleFavorite.user_id == user_id, ArticleFavorite.article_id.in_(article_ids))
        )
        result = await db.execute(stmt)
        return set(result.scalars().all())


class ArticleCommentRepository:
    """文章评论 Repository"""

    @staticmethod
    async def create(
        db: AsyncSession,
        article_id: int,
        user_id: int,
        content: str,
        parent_id: int | None = None,
        reply_to_user_id: int | None = None
    ) -> ArticleComment:
        """创建评论"""
        comment = ArticleComment(
            article_id=article_id,
            user_id=user_id,
            content=content,
            parent_id=parent_id,
            reply_to_user_id=reply_to_user_id
        )
        db.add(comment)
        await db.flush()
        await db.refresh(comment)
        return comment

    @staticmethod
    async def get_by_id(db: AsyncSession, comment_id: int) -> ArticleComment | None:
        """根据ID获取评论"""
        stmt = select(ArticleComment).where(ArticleComment.id == comment_id).options(
            selectinload(ArticleComment.user),
            selectinload(ArticleComment.reply_to_user),
            selectinload(ArticleComment.replies).selectinload(ArticleComment.user),
            selectinload(ArticleComment.replies).selectinload(ArticleComment.reply_to_user)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_list_by_article(
        db: AsyncSession,
        article_id: int,
        page: int = 1,
        page_size: int = 20
    ) -> tuple[list[ArticleComment], int]:
        """获取文章的顶级评论列表（不包含子评论）"""
        # 查询总数（只统计顶级评论）
        count_stmt = select(func.count(ArticleComment.id)).where(
            and_(ArticleComment.article_id == article_id, ArticleComment.parent_id.is_(None))
        )
        total_result = await db.execute(count_stmt)
        total = total_result.scalar_one()

        # 查询顶级评论
        stmt = (
            select(ArticleComment)
            .where(and_(ArticleComment.article_id == article_id, ArticleComment.parent_id.is_(None)))
            .options(
                selectinload(ArticleComment.user),
                selectinload(ArticleComment.reply_to_user),
                selectinload(ArticleComment.replies).selectinload(ArticleComment.user),
                selectinload(ArticleComment.replies).selectinload(ArticleComment.reply_to_user)
            )
            .order_by(desc(ArticleComment.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        result = await db.execute(stmt)
        comments = list(result.scalars().all())

        return comments, total

    @staticmethod
    async def delete(db: AsyncSession, comment: ArticleComment) -> None:
        """删除评论"""
        await db.delete(comment)
        await db.flush()
