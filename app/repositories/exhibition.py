"""展厅动态 Repository"""
from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.exhibition import Exhibition, ExhibitionLike, ExhibitionFavorite, ExhibitionComment


class ExhibitionRepository:
    """展厅动态数据访问层"""

    @staticmethod
    async def create(db: AsyncSession, title: str, content: str, author_id: int) -> Exhibition:
        """创建展厅动态"""
        exhibition = Exhibition(title=title, content=content, author_id=author_id)
        db.add(exhibition)
        await db.flush()
        await db.refresh(exhibition)
        return exhibition

    @staticmethod
    async def get_by_id(db: AsyncSession, exhibition_id: int) -> Exhibition | None:
        """根据ID获取展厅动态"""
        stmt = select(Exhibition).where(Exhibition.id == exhibition_id).options(
            selectinload(Exhibition.author)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_list(
        db: AsyncSession,
        page: int = 1,
        page_size: int = 20,
        author_id: int | None = None
    ) -> tuple[list[Exhibition], int]:
        """获取展厅动态列表"""
        conditions = []
        if author_id:
            conditions.append(Exhibition.author_id == author_id)

        count_stmt = select(func.count(Exhibition.id))
        if conditions:
            count_stmt = count_stmt.where(and_(*conditions))
        total_result = await db.execute(count_stmt)
        total = total_result.scalar_one()

        stmt = select(Exhibition).options(selectinload(Exhibition.author))
        if conditions:
            stmt = stmt.where(and_(*conditions))
        stmt = stmt.order_by(desc(Exhibition.created_at)).offset((page - 1) * page_size).limit(page_size)

        result = await db.execute(stmt)
        exhibitions = list(result.scalars().all())

        return exhibitions, total

    @staticmethod
    async def update(db: AsyncSession, exhibition: Exhibition, **kwargs) -> Exhibition:
        """更新展厅动态"""
        for key, value in kwargs.items():
            if value is not None and hasattr(exhibition, key):
                setattr(exhibition, key, value)
        await db.flush()
        await db.refresh(exhibition)
        return exhibition

    @staticmethod
    async def delete(db: AsyncSession, exhibition: Exhibition) -> None:
        """删除展厅动态"""
        await db.delete(exhibition)
        await db.flush()

    @staticmethod
    async def increment_view_count(db: AsyncSession, exhibition_id: int) -> None:
        """增加浏览数"""
        exhibition = await ExhibitionRepository.get_by_id(db, exhibition_id)
        if exhibition:
            exhibition.view_count += 1
            await db.flush()


class ExhibitionLikeRepository:
    """展厅动态点赞 Repository"""

    @staticmethod
    async def create(db: AsyncSession, exhibition_id: int, user_id: int) -> ExhibitionLike:
        """创建点赞"""
        like = ExhibitionLike(exhibition_id=exhibition_id, user_id=user_id)
        db.add(like)
        await db.flush()
        return like

    @staticmethod
    async def get_by_exhibition_and_user(
        db: AsyncSession, exhibition_id: int, user_id: int
    ) -> ExhibitionLike | None:
        """查询用户是否点赞"""
        stmt = select(ExhibitionLike).where(
            and_(ExhibitionLike.exhibition_id == exhibition_id, ExhibitionLike.user_id == user_id)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def delete(db: AsyncSession, like: ExhibitionLike) -> None:
        """删除点赞"""
        await db.delete(like)
        await db.flush()

    @staticmethod
    async def get_user_liked_exhibition_ids(
        db: AsyncSession, user_id: int, exhibition_ids: list[int]
    ) -> set[int]:
        """批量查询用户点赞的动态ID"""
        if not exhibition_ids:
            return set()
        stmt = select(ExhibitionLike.exhibition_id).where(
            and_(ExhibitionLike.user_id == user_id, ExhibitionLike.exhibition_id.in_(exhibition_ids))
        )
        result = await db.execute(stmt)
        return set(result.scalars().all())


class ExhibitionFavoriteRepository:
    """展厅动态收藏 Repository"""

    @staticmethod
    async def create(db: AsyncSession, exhibition_id: int, user_id: int) -> ExhibitionFavorite:
        """创建收藏"""
        favorite = ExhibitionFavorite(exhibition_id=exhibition_id, user_id=user_id)
        db.add(favorite)
        await db.flush()
        return favorite

    @staticmethod
    async def get_by_exhibition_and_user(
        db: AsyncSession, exhibition_id: int, user_id: int
    ) -> ExhibitionFavorite | None:
        """查询用户是否收藏"""
        stmt = select(ExhibitionFavorite).where(
            and_(ExhibitionFavorite.exhibition_id == exhibition_id, ExhibitionFavorite.user_id == user_id)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def delete(db: AsyncSession, favorite: ExhibitionFavorite) -> None:
        """删除收藏"""
        await db.delete(favorite)
        await db.flush()

    @staticmethod
    async def get_user_favorited_exhibition_ids(
        db: AsyncSession, user_id: int, exhibition_ids: list[int]
    ) -> set[int]:
        """批量查询用户收藏的动态ID"""
        if not exhibition_ids:
            return set()
        stmt = select(ExhibitionFavorite.exhibition_id).where(
            and_(ExhibitionFavorite.user_id == user_id, ExhibitionFavorite.exhibition_id.in_(exhibition_ids))
        )
        result = await db.execute(stmt)
        return set(result.scalars().all())


class ExhibitionCommentRepository:
    """展厅动态评论 Repository"""

    @staticmethod
    async def create(
        db: AsyncSession,
        exhibition_id: int,
        user_id: int,
        content: str,
        parent_id: int | None = None,
        reply_to_user_id: int | None = None
    ) -> ExhibitionComment:
        """创建评论"""
        comment = ExhibitionComment(
            exhibition_id=exhibition_id,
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
    async def get_by_id(db: AsyncSession, comment_id: int) -> ExhibitionComment | None:
        """根据ID获取评论"""
        stmt = select(ExhibitionComment).where(ExhibitionComment.id == comment_id).options(
            selectinload(ExhibitionComment.user),
            selectinload(ExhibitionComment.reply_to_user),
            selectinload(ExhibitionComment.replies).selectinload(ExhibitionComment.user),
            selectinload(ExhibitionComment.replies).selectinload(ExhibitionComment.reply_to_user)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_list_by_exhibition(
        db: AsyncSession,
        exhibition_id: int,
        page: int = 1,
        page_size: int = 20
    ) -> tuple[list[ExhibitionComment], int]:
        """获取展厅动态的顶级评论列表（不包含子评论）"""
        count_stmt = select(func.count(ExhibitionComment.id)).where(
            and_(ExhibitionComment.exhibition_id == exhibition_id, ExhibitionComment.parent_id.is_(None))
        )
        total_result = await db.execute(count_stmt)
        total = total_result.scalar_one()

        stmt = (
            select(ExhibitionComment)
            .where(and_(ExhibitionComment.exhibition_id == exhibition_id, ExhibitionComment.parent_id.is_(None)))
            .options(
                selectinload(ExhibitionComment.user),
                selectinload(ExhibitionComment.reply_to_user),
                selectinload(ExhibitionComment.replies).selectinload(ExhibitionComment.user),
                selectinload(ExhibitionComment.replies).selectinload(ExhibitionComment.reply_to_user)
            )
            .order_by(desc(ExhibitionComment.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        result = await db.execute(stmt)
        comments = list(result.scalars().all())

        return comments, total

    @staticmethod
    async def delete(db: AsyncSession, comment: ExhibitionComment) -> None:
        """删除评论"""
        await db.delete(comment)
        await db.flush()
