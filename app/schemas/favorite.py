"""统一收藏/喜欢相关 Schema"""
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, ConfigDict


class FavoriteType(str, Enum):
    """收藏类型枚举"""
    park = "park"
    article = "article"
    recipe = "recipe"


class LikeType(str, Enum):
    """喜欢类型枚举"""
    article = "article"
    recipe = "recipe"


# ============ 收藏列表项 Schema ============

class FavoriteItemBase(BaseModel):
    """收藏项基础信息"""
    id: int
    type: str = Field(..., description="收藏类型: park/article/recipe")
    title: str = Field(..., description="标题")
    cover_image: str | None = Field(None, description="封面图片")
    favorited_at: datetime = Field(..., description="收藏时间")


class FavoriteParkItem(FavoriteItemBase):
    """收藏的景点"""
    type: str = "park"
    region: str | None = Field(None, description="地区")
    address: str | None = Field(None, description="地址")


class FavoriteArticleItem(FavoriteItemBase):
    """收藏的文章"""
    type: str = "article"
    author_nickname: str | None = Field(None, description="作者昵称")
    like_count: int = Field(0, description="点赞数")


class FavoriteRecipeItem(FavoriteItemBase):
    """收藏的食谱"""
    type: str = "recipe"
    author_nickname: str | None = Field(None, description="作者昵称")
    like_count: int = Field(0, description="喜欢数")


class FavoriteListOut(BaseModel):
    """收藏列表响应"""
    total: int
    page: int
    page_size: int
    type: str = Field(..., description="收藏类型")
    items: list[FavoriteItemBase]


# ============ 喜欢列表项 Schema ============

class LikeItemBase(BaseModel):
    """喜欢项基础信息"""
    id: int
    type: str = Field(..., description="喜欢类型: article/recipe")
    title: str = Field(..., description="标题")
    cover_image: str | None = Field(None, description="封面图片")
    liked_at: datetime = Field(..., description="喜欢时间")


class LikeArticleItem(LikeItemBase):
    """喜欢的文章"""
    type: str = "article"
    author_nickname: str | None = Field(None, description="作者昵称")
    like_count: int = Field(0, description="点赞数")


class LikeRecipeItem(LikeItemBase):
    """喜欢的食谱"""
    type: str = "recipe"
    author_nickname: str | None = Field(None, description="作者昵称")
    like_count: int = Field(0, description="喜欢数")


class LikeListOut(BaseModel):
    """喜欢列表响应"""
    total: int
    page: int
    page_size: int
    type: str = Field(..., description="喜欢类型")
    items: list[LikeItemBase]
