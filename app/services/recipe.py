"""养生食谱 Service"""
import json
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessError
from app.models.recipe import Recipe
from app.repositories.recipe import (
    RecipeRepository,
    RecipeLikeRepository,
    RecipeFavoriteRepository,
)


class RecipeService:
    """养生食谱业务逻辑层"""

    @staticmethod
    async def create_recipe(
        db: AsyncSession,
        title: str,
        description: str,
        cover_image: str | None,
        ingredients: list[str],
        steps: list[str],
        author_id: int
    ) -> Recipe:
        """创建食谱"""
        recipe = await RecipeRepository.create(
            db, title, description, cover_image,
            json.dumps(ingredients, ensure_ascii=False),
            json.dumps(steps, ensure_ascii=False),
            author_id
        )
        await db.commit()
        return recipe

    @staticmethod
    async def get_recipe(db: AsyncSession, recipe_id: int, increment_view: bool = False) -> Recipe:
        """获取食谱详情"""
        recipe = await RecipeRepository.get_by_id(db, recipe_id)
        if not recipe:
            raise BusinessError(code="RECIPE_NOT_FOUND", message="食谱不存在", status_code=404)

        if increment_view:
            await RecipeRepository.increment_view_count(db, recipe_id)
            await db.commit()

        return recipe

    @staticmethod
    async def get_recipe_list(
        db: AsyncSession,
        page: int = 1,
        page_size: int = 20,
        author_id: int | None = None,
        sort_by: str = "created_at",
        current_user_id: int | None = None
    ) -> tuple[list[Recipe], int, dict[int, bool], dict[int, bool]]:
        """获取食谱列表，返回食谱列表、总数、喜欢状态、收藏状态"""
        recipes, total = await RecipeRepository.get_list(db, page, page_size, author_id, sort_by)

        liked_map: dict[int, bool] = {}
        favorited_map: dict[int, bool] = {}
        if current_user_id and recipes:
            recipe_ids = [r.id for r in recipes]
            liked_ids = await RecipeLikeRepository.get_user_liked_recipe_ids(db, current_user_id, recipe_ids)
            favorited_ids = await RecipeFavoriteRepository.get_user_favorited_recipe_ids(db, current_user_id, recipe_ids)

            liked_map = {rid: rid in liked_ids for rid in recipe_ids}
            favorited_map = {rid: rid in favorited_ids for rid in recipe_ids}

        return recipes, total, liked_map, favorited_map

    @staticmethod
    async def update_recipe(
        db: AsyncSession,
        recipe_id: int,
        user_id: int,
        title: str | None = None,
        description: str | None = None,
        cover_image: str | None = None,
        ingredients: list[str] | None = None,
        steps: list[str] | None = None
    ) -> Recipe:
        """更新食谱"""
        recipe = await RecipeRepository.get_by_id(db, recipe_id)
        if not recipe:
            raise BusinessError(code="RECIPE_NOT_FOUND", message="食谱不存在", status_code=404)

        if recipe.author_id != user_id:
            raise BusinessError(code="PERMISSION_DENIED", message="无权修改此食谱", status_code=403)

        kwargs: dict = {}
        if title is not None:
            kwargs["title"] = title
        if description is not None:
            kwargs["description"] = description
        if cover_image is not None:
            kwargs["cover_image"] = cover_image
        if ingredients is not None:
            kwargs["ingredients"] = json.dumps(ingredients, ensure_ascii=False)
        if steps is not None:
            kwargs["steps"] = json.dumps(steps, ensure_ascii=False)

        recipe = await RecipeRepository.update(db, recipe, **kwargs)
        await db.commit()
        return recipe

    @staticmethod
    async def delete_recipe(db: AsyncSession, recipe_id: int, user_id: int) -> None:
        """删除食谱"""
        recipe = await RecipeRepository.get_by_id(db, recipe_id)
        if not recipe:
            raise BusinessError(code="RECIPE_NOT_FOUND", message="食谱不存在", status_code=404)

        if recipe.author_id != user_id:
            raise BusinessError(code="PERMISSION_DENIED", message="无权删除此食谱", status_code=403)

        await RecipeRepository.delete(db, recipe)
        await db.commit()

    @staticmethod
    async def like_recipe(db: AsyncSession, recipe_id: int, user_id: int) -> bool:
        """喜欢/取消喜欢食谱，返回True=喜欢，False=取消"""
        recipe = await RecipeRepository.get_by_id(db, recipe_id)
        if not recipe:
            raise BusinessError(code="RECIPE_NOT_FOUND", message="食谱不存在", status_code=404)

        existing_like = await RecipeLikeRepository.get_by_recipe_and_user(db, recipe_id, user_id)

        if existing_like:
            await RecipeLikeRepository.delete(db, existing_like)
            recipe.like_count = max(0, recipe.like_count - 1)
            await db.commit()
            return False
        else:
            await RecipeLikeRepository.create(db, recipe_id, user_id)
            recipe.like_count += 1
            await db.commit()
            return True

    @staticmethod
    async def favorite_recipe(db: AsyncSession, recipe_id: int, user_id: int) -> bool:
        """收藏/取消收藏食谱，返回True=收藏，False=取消"""
        recipe = await RecipeRepository.get_by_id(db, recipe_id)
        if not recipe:
            raise BusinessError(code="RECIPE_NOT_FOUND", message="食谱不存在", status_code=404)

        existing_favorite = await RecipeFavoriteRepository.get_by_recipe_and_user(db, recipe_id, user_id)

        if existing_favorite:
            await RecipeFavoriteRepository.delete(db, existing_favorite)
            recipe.favorite_count = max(0, recipe.favorite_count - 1)
            await db.commit()
            return False
        else:
            await RecipeFavoriteRepository.create(db, recipe_id, user_id)
            recipe.favorite_count += 1
            await db.commit()
            return True

    @staticmethod
    def parse_ingredients(recipe: Recipe) -> list[str]:
        """解析食材JSON"""
        try:
            return json.loads(recipe.ingredients)
        except (json.JSONDecodeError, TypeError):
            return []

    @staticmethod
    def parse_steps(recipe: Recipe) -> list[str]:
        """解析步骤JSON"""
        try:
            return json.loads(recipe.steps)
        except (json.JSONDecodeError, TypeError):
            return []
