"""展厅动态 Service"""
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessError
from app.models.exhibition import Exhibition, ExhibitionComment
from app.repositories.exhibition import (
    ExhibitionRepository,
    ExhibitionLikeRepository,
    ExhibitionFavoriteRepository,
    ExhibitionCommentRepository
)


class ExhibitionService:
    """展厅动态业务逻辑层"""

    @staticmethod
    async def create_exhibition(db: AsyncSession, title: str, content: str, author_id: int) -> Exhibition:
        """创建展厅动态"""
        exhibition = await ExhibitionRepository.create(db, title, content, author_id)
        await db.commit()
        return exhibition

    @staticmethod
    async def get_exhibition(db: AsyncSession, exhibition_id: int, increment_view: bool = False) -> Exhibition:
        """获取展厅动态详情"""
        exhibition = await ExhibitionRepository.get_by_id(db, exhibition_id)
        if not exhibition:
            raise BusinessError(code="EXHIBITION_NOT_FOUND", message="展厅动态不存在", status_code=404)

        if increment_view:
            await ExhibitionRepository.increment_view_count(db, exhibition_id)
            await db.commit()

        return exhibition

    @staticmethod
    async def get_exhibition_list(
        db: AsyncSession,
        page: int = 1,
        page_size: int = 20,
        author_id: int | None = None,
        current_user_id: int | None = None
    ) -> tuple[list[Exhibition], int, dict[int, bool], dict[int, bool]]:
        """获取展厅动态列表，返回动态列表、总数、点赞状态、收藏状态"""
        exhibitions, total = await ExhibitionRepository.get_list(db, page, page_size, author_id)

        liked_map = {}
        favorited_map = {}
        if current_user_id and exhibitions:
            exhibition_ids = [e.id for e in exhibitions]
            liked_ids = await ExhibitionLikeRepository.get_user_liked_exhibition_ids(db, current_user_id, exhibition_ids)
            favorited_ids = await ExhibitionFavoriteRepository.get_user_favorited_exhibition_ids(db, current_user_id, exhibition_ids)

            liked_map = {eid: eid in liked_ids for eid in exhibition_ids}
            favorited_map = {eid: eid in favorited_ids for eid in exhibition_ids}

        return exhibitions, total, liked_map, favorited_map

    @staticmethod
    async def update_exhibition(
        db: AsyncSession,
        exhibition_id: int,
        user_id: int,
        title: str | None = None,
        content: str | None = None
    ) -> Exhibition:
        """更新展厅动态"""
        exhibition = await ExhibitionRepository.get_by_id(db, exhibition_id)
        if not exhibition:
            raise BusinessError(code="EXHIBITION_NOT_FOUND", message="展厅动态不存在", status_code=404)

        if exhibition.author_id != user_id:
            raise BusinessError(code="PERMISSION_DENIED", message="无权修改此动态", status_code=403)

        exhibition = await ExhibitionRepository.update(db, exhibition, title=title, content=content)
        await db.commit()
        return exhibition

    @staticmethod
    async def delete_exhibition(db: AsyncSession, exhibition_id: int, user_id: int) -> None:
        """删除展厅动态"""
        exhibition = await ExhibitionRepository.get_by_id(db, exhibition_id)
        if not exhibition:
            raise BusinessError(code="EXHIBITION_NOT_FOUND", message="展厅动态不存在", status_code=404)

        if exhibition.author_id != user_id:
            raise BusinessError(code="PERMISSION_DENIED", message="无权删除此动态", status_code=403)

        await ExhibitionRepository.delete(db, exhibition)
        await db.commit()

    @staticmethod
    async def like_exhibition(db: AsyncSession, exhibition_id: int, user_id: int) -> bool:
        """点赞返回 True，取消点赞返回 False"""
        exhibition = await ExhibitionRepository.get_by_id(db, exhibition_id)
        if not exhibition:
            raise BusinessError(code="EXHIBITION_NOT_FOUND", message="展厅动态不存在", status_code=404)

        existing_like = await ExhibitionLikeRepository.get_by_exhibition_and_user(db, exhibition_id, user_id)

        if existing_like:
            await ExhibitionLikeRepository.delete(db, existing_like)
            exhibition.like_count = max(0, exhibition.like_count - 1)
            await db.commit()
            return False
        else:
            await ExhibitionLikeRepository.create(db, exhibition_id, user_id)
            exhibition.like_count += 1
            await db.commit()
            return True

    @staticmethod
    async def favorite_exhibition(db: AsyncSession, exhibition_id: int, user_id: int) -> bool:
        """收藏返回 True，取消收藏返回 False"""
        exhibition = await ExhibitionRepository.get_by_id(db, exhibition_id)
        if not exhibition:
            raise BusinessError(code="EXHIBITION_NOT_FOUND", message="展厅动态不存在", status_code=404)

        existing_favorite = await ExhibitionFavoriteRepository.get_by_exhibition_and_user(db, exhibition_id, user_id)

        if existing_favorite:
            await ExhibitionFavoriteRepository.delete(db, existing_favorite)
            exhibition.favorite_count = max(0, exhibition.favorite_count - 1)
            await db.commit()
            return False
        else:
            await ExhibitionFavoriteRepository.create(db, exhibition_id, user_id)
            exhibition.favorite_count += 1
            await db.commit()
            return True


class ExhibitionCommentService:
    """展厅动态评论业务逻辑层"""

    @staticmethod
    async def create_comment(
        db: AsyncSession,
        exhibition_id: int,
        user_id: int,
        content: str,
        parent_id: int | None = None,
        reply_to_user_id: int | None = None
    ) -> ExhibitionComment:
        """创建评论"""
        exhibition = await ExhibitionRepository.get_by_id(db, exhibition_id)
        if not exhibition:
            raise BusinessError(code="EXHIBITION_NOT_FOUND", message="展厅动态不存在", status_code=404)

        if parent_id:
            parent_comment = await ExhibitionCommentRepository.get_by_id(db, parent_id)
            if not parent_comment:
                raise BusinessError(code="PARENT_NOT_FOUND", message="父评论不存在", status_code=404)
            if parent_comment.exhibition_id != exhibition_id:
                raise BusinessError(code="INVALID_PARENT_COMMENT", message="父评论不属于该动态", status_code=400)

        comment = await ExhibitionCommentRepository.create(
            db, exhibition_id, user_id, content, parent_id, reply_to_user_id
        )

        exhibition.comment_count += 1
        await db.commit()

        await db.refresh(comment)
        comment = await ExhibitionCommentRepository.get_by_id(db, comment.id)
        return comment

    @staticmethod
    async def get_comment_list(
        db: AsyncSession,
        exhibition_id: int,
        page: int = 1,
        page_size: int = 20
    ) -> tuple[list[ExhibitionComment], int]:
        """获取展厅动态评论列表"""
        exhibition = await ExhibitionRepository.get_by_id(db, exhibition_id)
        if not exhibition:
            raise BusinessError(code="EXHIBITION_NOT_FOUND", message="展厅动态不存在", status_code=404)

        comments, total = await ExhibitionCommentRepository.get_list_by_exhibition(db, exhibition_id, page, page_size)
        return comments, total

    @staticmethod
    async def delete_comment(db: AsyncSession, comment_id: int, user_id: int) -> None:
        """删除评论"""
        comment = await ExhibitionCommentRepository.get_by_id(db, comment_id)
        if not comment:
            raise BusinessError(code="COMMENT_NOT_FOUND", message="评论不存在", status_code=404)

        if comment.user_id != user_id:
            raise BusinessError(code="PERMISSION_DENIED", message="无权删除此评论", status_code=403)

        exhibition = await ExhibitionRepository.get_by_id(db, comment.exhibition_id)
        if exhibition:
            delete_count = 1 + len(comment.replies)
            exhibition.comment_count = max(0, exhibition.comment_count - delete_count)

        await ExhibitionCommentRepository.delete(db, comment)
        await db.commit()
