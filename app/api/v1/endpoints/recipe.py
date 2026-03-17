"""养生食谱相关接口"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.schemas.recipe import (
    RecipeCreate,
    RecipeUpdate,
    RecipeOut,
    RecipeDetailOut,
    RecipeListOut,
    ActionResult,
)
from app.services.recipe import RecipeService

router = APIRouter(prefix="/recipes", tags=["Recipes"])


@router.post("", response_model=RecipeOut, summary="创建食谱")
async def create_recipe(
    data: RecipeCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建新的养生食谱"""
    recipe = await RecipeService.create_recipe(
        db, data.title, data.description, data.cover_image,
        data.ingredients, data.steps, current_user.id
    )

    result = RecipeOut.model_validate(recipe)
    result.is_liked = False
    result.is_favorited = False
    return result


@router.get("", response_model=RecipeListOut, summary="获取食谱列表")
async def get_recipe_list(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    author_id: int | None = Query(None, description="作者ID筛选"),
    sort_by: str = Query("created_at", enum=["created_at", "hot"], description="排序方式：created_at=最新, hot=热度"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取养生食谱列表，支持按热度排行"""
    user_id = current_user.id if current_user else None
    recipes, total, liked_map, favorited_map = await RecipeService.get_recipe_list(
        db, page, page_size, author_id, sort_by, user_id
    )

    items = []
    for recipe in recipes:
        item = RecipeOut.model_validate(recipe)
        item.is_liked = liked_map.get(recipe.id, False)
        item.is_favorited = favorited_map.get(recipe.id, False)
        items.append(item)

    return RecipeListOut(total=total, page=page, page_size=page_size, items=items)


@router.get("/{recipe_id}", response_model=RecipeDetailOut, summary="获取食谱详情")
async def get_recipe_detail(
    recipe_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取食谱详情，包含食材和步骤，自动增加浏览数"""
    recipe = await RecipeService.get_recipe(db, recipe_id, increment_view=True)

    result = RecipeDetailOut.model_validate(recipe)

    if current_user:
        from app.repositories.recipe import RecipeLikeRepository, RecipeFavoriteRepository
        liked_ids = await RecipeLikeRepository.get_user_liked_recipe_ids(db, current_user.id, [recipe_id])
        favorited_ids = await RecipeFavoriteRepository.get_user_favorited_recipe_ids(db, current_user.id, [recipe_id])
        result.is_liked = recipe_id in liked_ids
        result.is_favorited = recipe_id in favorited_ids

    return result


@router.put("/{recipe_id}", response_model=RecipeOut, summary="更新食谱")
async def update_recipe(
    recipe_id: int,
    data: RecipeUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新食谱（仅作者可操作）"""
    recipe = await RecipeService.update_recipe(
        db, recipe_id, current_user.id,
        data.title, data.description, data.cover_image,
        data.ingredients, data.steps
    )

    result = RecipeOut.model_validate(recipe)
    from app.repositories.recipe import RecipeLikeRepository, RecipeFavoriteRepository
    liked_ids = await RecipeLikeRepository.get_user_liked_recipe_ids(db, current_user.id, [recipe_id])
    favorited_ids = await RecipeFavoriteRepository.get_user_favorited_recipe_ids(db, current_user.id, [recipe_id])
    result.is_liked = recipe_id in liked_ids
    result.is_favorited = recipe_id in favorited_ids

    return result


@router.delete("/{recipe_id}", response_model=ActionResult, summary="删除食谱")
async def delete_recipe(
    recipe_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除食谱（仅作者可操作）"""
    await RecipeService.delete_recipe(db, recipe_id, current_user.id)
    return ActionResult(success=True, message="食谱已删除")


@router.post("/{recipe_id}/like", response_model=ActionResult, summary="喜欢/取消喜欢")
async def like_recipe(
    recipe_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """喜欢或取消喜欢食谱"""
    is_liked = await RecipeService.like_recipe(db, recipe_id, current_user.id)
    message = "喜欢成功" if is_liked else "取消喜欢"
    return ActionResult(success=True, message=message)


@router.post("/{recipe_id}/favorite", response_model=ActionResult, summary="收藏/取消收藏")
async def favorite_recipe(
    recipe_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """收藏或取消收藏食谱"""
    is_favorited = await RecipeService.favorite_recipe(db, recipe_id, current_user.id)
    message = "收藏成功" if is_favorited else "取消收藏"
    return ActionResult(success=True, message=message)
