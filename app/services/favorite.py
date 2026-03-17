"""统一收藏/喜欢 Service"""
from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.park_favorite import ParkFavorite
from app.models.smart_park import SmartPark
from app.models.article import Article, ArticleLike, ArticleFavorite
from app.models.recipe import Recipe, RecipeLike, RecipeFavorite
from app.schemas.favorite import (
    FavoriteType,
    LikeType,
    FavoriteParkItem,
    FavoriteArticleItem,
    FavoriteRecipeItem,
    FavoriteListOut,
    LikeArticleItem,
    LikeRecipeItem,
    LikeListOut,
)


class FavoriteService:
    """统一收藏业务逻辑层"""

    @staticmethod
    async def get_favorites(
        db: AsyncSession,
        user_id: int,
        favorite_type: FavoriteType,
        page: int = 1,
        page_size: int = 20
    ) -> FavoriteListOut:
        """获取分类收藏列表"""
        if favorite_type == FavoriteType.park:
            return await FavoriteService._get_park_favorites(db, user_id, page, page_size)
        elif favorite_type == FavoriteType.article:
            return await FavoriteService._get_article_favorites(db, user_id, page, page_size)
        elif favorite_type == FavoriteType.recipe:
            return await FavoriteService._get_recipe_favorites(db, user_id, page, page_size)

    @staticmethod
    async def _get_park_favorites(
        db: AsyncSession, user_id: int, page: int, page_size: int
    ) -> FavoriteListOut:
        """获取景点收藏列表"""
        count_stmt = (
            select(func.count())
            .select_from(ParkFavorite)
            .join(SmartPark, ParkFavorite.park_id == SmartPark.id)
            .where(and_(ParkFavorite.user_id == user_id, SmartPark.is_active == True))
        )
        total_result = await db.execute(count_stmt)
        total = total_result.scalar_one()

        stmt = (
            select(SmartPark, ParkFavorite.created_at.label("favorited_at"))
            .join(ParkFavorite, SmartPark.id == ParkFavorite.park_id)
            .where(and_(ParkFavorite.user_id == user_id, SmartPark.is_active == True))
            .order_by(desc(ParkFavorite.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await db.execute(stmt)
        rows = result.all()

        items = []
        for park, favorited_at in rows:
            items.append(FavoriteParkItem(
                id=park.id,
                title=park.name,
                cover_image=park.cover_image,
                favorited_at=favorited_at,
                region=park.region,
                address=park.address,
            ))

        return FavoriteListOut(
            total=total, page=page, page_size=page_size,
            type="park", items=items
        )

    @staticmethod
    async def _get_article_favorites(
        db: AsyncSession, user_id: int, page: int, page_size: int
    ) -> FavoriteListOut:
        """获取文章收藏列表"""
        count_stmt = (
            select(func.count())
            .select_from(ArticleFavorite)
            .where(ArticleFavorite.user_id == user_id)
        )
        total_result = await db.execute(count_stmt)
        total = total_result.scalar_one()

        stmt = (
            select(Article, ArticleFavorite.created_at.label("favorited_at"))
            .join(ArticleFavorite, Article.id == ArticleFavorite.article_id)
            .where(ArticleFavorite.user_id == user_id)
            .options(selectinload(Article.author))
            .order_by(desc(ArticleFavorite.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await db.execute(stmt)
        rows = result.all()

        items = []
        for article, favorited_at in rows:
            items.append(FavoriteArticleItem(
                id=article.id,
                title=article.title,
                cover_image=None,
                favorited_at=favorited_at,
                author_nickname=article.author.nickname if article.author else None,
                like_count=article.like_count,
            ))

        return FavoriteListOut(
            total=total, page=page, page_size=page_size,
            type="article", items=items
        )

    @staticmethod
    async def _get_recipe_favorites(
        db: AsyncSession, user_id: int, page: int, page_size: int
    ) -> FavoriteListOut:
        """获取食谱收藏列表"""
        count_stmt = (
            select(func.count())
            .select_from(RecipeFavorite)
            .where(RecipeFavorite.user_id == user_id)
        )
        total_result = await db.execute(count_stmt)
        total = total_result.scalar_one()

        stmt = (
            select(Recipe, RecipeFavorite.created_at.label("favorited_at"))
            .join(RecipeFavorite, Recipe.id == RecipeFavorite.recipe_id)
            .where(RecipeFavorite.user_id == user_id)
            .options(selectinload(Recipe.author))
            .order_by(desc(RecipeFavorite.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await db.execute(stmt)
        rows = result.all()

        items = []
        for recipe, favorited_at in rows:
            items.append(FavoriteRecipeItem(
                id=recipe.id,
                title=recipe.title,
                cover_image=recipe.cover_image,
                favorited_at=favorited_at,
                author_nickname=recipe.author.nickname if recipe.author else None,
                like_count=recipe.like_count,
            ))

        return FavoriteListOut(
            total=total, page=page, page_size=page_size,
            type="recipe", items=items
        )


class LikeService:
    """统一喜欢业务逻辑层"""

    @staticmethod
    async def get_likes(
        db: AsyncSession,
        user_id: int,
        like_type: LikeType,
        page: int = 1,
        page_size: int = 20
    ) -> LikeListOut:
        """获取分类喜欢列表"""
        if like_type == LikeType.article:
            return await LikeService._get_article_likes(db, user_id, page, page_size)
        elif like_type == LikeType.recipe:
            return await LikeService._get_recipe_likes(db, user_id, page, page_size)

    @staticmethod
    async def _get_article_likes(
        db: AsyncSession, user_id: int, page: int, page_size: int
    ) -> LikeListOut:
        """获取文章喜欢列表"""
        count_stmt = (
            select(func.count())
            .select_from(ArticleLike)
            .where(ArticleLike.user_id == user_id)
        )
        total_result = await db.execute(count_stmt)
        total = total_result.scalar_one()

        stmt = (
            select(Article, ArticleLike.created_at.label("liked_at"))
            .join(ArticleLike, Article.id == ArticleLike.article_id)
            .where(ArticleLike.user_id == user_id)
            .options(selectinload(Article.author))
            .order_by(desc(ArticleLike.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await db.execute(stmt)
        rows = result.all()

        items = []
        for article, liked_at in rows:
            items.append(LikeArticleItem(
                id=article.id,
                title=article.title,
                cover_image=None,
                liked_at=liked_at,
                author_nickname=article.author.nickname if article.author else None,
                like_count=article.like_count,
            ))

        return LikeListOut(
            total=total, page=page, page_size=page_size,
            type="article", items=items
        )

    @staticmethod
    async def _get_recipe_likes(
        db: AsyncSession, user_id: int, page: int, page_size: int
    ) -> LikeListOut:
        """获取食谱喜欢列表"""
        count_stmt = (
            select(func.count())
            .select_from(RecipeLike)
            .where(RecipeLike.user_id == user_id)
        )
        total_result = await db.execute(count_stmt)
        total = total_result.scalar_one()

        stmt = (
            select(Recipe, RecipeLike.created_at.label("liked_at"))
            .join(RecipeLike, Recipe.id == RecipeLike.recipe_id)
            .where(RecipeLike.user_id == user_id)
            .options(selectinload(Recipe.author))
            .order_by(desc(RecipeLike.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await db.execute(stmt)
        rows = result.all()

        items = []
        for recipe, liked_at in rows:
            items.append(LikeRecipeItem(
                id=recipe.id,
                title=recipe.title,
                cover_image=recipe.cover_image,
                liked_at=liked_at,
                author_nickname=recipe.author.nickname if recipe.author else None,
                like_count=recipe.like_count,
            ))

        return LikeListOut(
            total=total, page=page, page_size=page_size,
            type="recipe", items=items
        )
