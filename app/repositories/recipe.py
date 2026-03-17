"""养生食谱 Repository"""
from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.recipe import Recipe, RecipeLike, RecipeFavorite


class RecipeRepository:
    """食谱数据访问层"""

    @staticmethod
    async def create(db: AsyncSession, title: str, description: str, cover_image: str | None,
                     ingredients: str, steps: str, author_id: int) -> Recipe:
        """创建食谱"""
        recipe = Recipe(
            title=title, description=description, cover_image=cover_image,
            ingredients=ingredients, steps=steps, author_id=author_id
        )
        db.add(recipe)
        await db.flush()
        await db.refresh(recipe)
        return recipe

    @staticmethod
    async def get_by_id(db: AsyncSession, recipe_id: int) -> Recipe | None:
        """根据ID获取食谱"""
        stmt = select(Recipe).where(Recipe.id == recipe_id).options(
            selectinload(Recipe.author)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_list(
        db: AsyncSession,
        page: int = 1,
        page_size: int = 20,
        author_id: int | None = None,
        sort_by: str = "created_at"
    ) -> tuple[list[Recipe], int]:
        """获取食谱列表，支持按热度或创建时间排序"""
        conditions = []
        if author_id:
            conditions.append(Recipe.author_id == author_id)

        # 查询总数
        count_stmt = select(func.count(Recipe.id))
        if conditions:
            count_stmt = count_stmt.where(and_(*conditions))
        total_result = await db.execute(count_stmt)
        total = total_result.scalar_one()

        # 查询列表
        stmt = select(Recipe).options(selectinload(Recipe.author))
        if conditions:
            stmt = stmt.where(and_(*conditions))

        # 排序：热度 = like_count + favorite_count + view_count
        if sort_by == "hot":
            stmt = stmt.order_by(
                desc(Recipe.like_count + Recipe.favorite_count + Recipe.view_count),
                desc(Recipe.created_at)
            )
        else:
            stmt = stmt.order_by(desc(Recipe.created_at))

        stmt = stmt.offset((page - 1) * page_size).limit(page_size)
        result = await db.execute(stmt)
        recipes = list(result.scalars().all())

        return recipes, total

    @staticmethod
    async def update(db: AsyncSession, recipe: Recipe, **kwargs) -> Recipe:
        """更新食谱"""
        for key, value in kwargs.items():
            if value is not None and hasattr(recipe, key):
                setattr(recipe, key, value)
        await db.flush()
        await db.refresh(recipe)
        return recipe

    @staticmethod
    async def delete(db: AsyncSession, recipe: Recipe) -> None:
        """删除食谱"""
        await db.delete(recipe)
        await db.flush()

    @staticmethod
    async def increment_view_count(db: AsyncSession, recipe_id: int) -> None:
        """增加浏览数"""
        recipe = await RecipeRepository.get_by_id(db, recipe_id)
        if recipe:
            recipe.view_count += 1
            await db.flush()


class RecipeLikeRepository:
    """食谱喜欢 Repository"""

    @staticmethod
    async def create(db: AsyncSession, recipe_id: int, user_id: int) -> RecipeLike:
        """创建喜欢"""
        like = RecipeLike(recipe_id=recipe_id, user_id=user_id)
        db.add(like)
        await db.flush()
        return like

    @staticmethod
    async def get_by_recipe_and_user(
        db: AsyncSession, recipe_id: int, user_id: int
    ) -> RecipeLike | None:
        """查询用户是否喜欢"""
        stmt = select(RecipeLike).where(
            and_(RecipeLike.recipe_id == recipe_id, RecipeLike.user_id == user_id)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def delete(db: AsyncSession, like: RecipeLike) -> None:
        """删除喜欢"""
        await db.delete(like)
        await db.flush()

    @staticmethod
    async def get_user_liked_recipe_ids(
        db: AsyncSession, user_id: int, recipe_ids: list[int]
    ) -> set[int]:
        """批量查询用户喜欢的食谱ID"""
        if not recipe_ids:
            return set()
        stmt = select(RecipeLike.recipe_id).where(
            and_(RecipeLike.user_id == user_id, RecipeLike.recipe_id.in_(recipe_ids))
        )
        result = await db.execute(stmt)
        return set(result.scalars().all())

    @staticmethod
    async def get_user_liked_recipes(
        db: AsyncSession, user_id: int, page: int = 1, page_size: int = 20
    ) -> tuple[list[Recipe], int]:
        """获取用户喜欢的食谱列表"""
        count_stmt = select(func.count(RecipeLike.id)).where(RecipeLike.user_id == user_id)
        total_result = await db.execute(count_stmt)
        total = total_result.scalar_one()

        stmt = (
            select(Recipe)
            .join(RecipeLike, Recipe.id == RecipeLike.recipe_id)
            .where(RecipeLike.user_id == user_id)
            .options(selectinload(Recipe.author))
            .order_by(desc(RecipeLike.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await db.execute(stmt)
        recipes = list(result.scalars().all())
        return recipes, total


class RecipeFavoriteRepository:
    """食谱收藏 Repository"""

    @staticmethod
    async def create(db: AsyncSession, recipe_id: int, user_id: int) -> RecipeFavorite:
        """创建收藏"""
        favorite = RecipeFavorite(recipe_id=recipe_id, user_id=user_id)
        db.add(favorite)
        await db.flush()
        return favorite

    @staticmethod
    async def get_by_recipe_and_user(
        db: AsyncSession, recipe_id: int, user_id: int
    ) -> RecipeFavorite | None:
        """查询用户是否收藏"""
        stmt = select(RecipeFavorite).where(
            and_(RecipeFavorite.recipe_id == recipe_id, RecipeFavorite.user_id == user_id)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def delete(db: AsyncSession, favorite: RecipeFavorite) -> None:
        """删除收藏"""
        await db.delete(favorite)
        await db.flush()

    @staticmethod
    async def get_user_favorited_recipe_ids(
        db: AsyncSession, user_id: int, recipe_ids: list[int]
    ) -> set[int]:
        """批量查询用户收藏的食谱ID"""
        if not recipe_ids:
            return set()
        stmt = select(RecipeFavorite.recipe_id).where(
            and_(RecipeFavorite.user_id == user_id, RecipeFavorite.recipe_id.in_(recipe_ids))
        )
        result = await db.execute(stmt)
        return set(result.scalars().all())

    @staticmethod
    async def get_user_favorited_recipes(
        db: AsyncSession, user_id: int, page: int = 1, page_size: int = 20
    ) -> tuple[list[Recipe], int]:
        """获取用户收藏的食谱列表"""
        count_stmt = select(func.count(RecipeFavorite.id)).where(RecipeFavorite.user_id == user_id)
        total_result = await db.execute(count_stmt)
        total = total_result.scalar_one()

        stmt = (
            select(Recipe)
            .join(RecipeFavorite, Recipe.id == RecipeFavorite.recipe_id)
            .where(RecipeFavorite.user_id == user_id)
            .options(selectinload(Recipe.author))
            .order_by(desc(RecipeFavorite.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await db.execute(stmt)
        recipes = list(result.scalars().all())
        return recipes, total
