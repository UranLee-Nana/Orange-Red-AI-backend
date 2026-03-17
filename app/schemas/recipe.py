"""养生食谱相关 Schema"""
import json
from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict, field_validator


# ============ 食谱 Schema ============

class RecipeCreate(BaseModel):
    """创建食谱请求"""
    title: str = Field(..., min_length=1, max_length=200, description="食谱标题")
    description: str = Field(..., min_length=1, description="食谱简介")
    cover_image: str | None = Field(None, max_length=512, description="封面图片URL")
    ingredients: list[str] = Field(..., min_length=1, description="相关食材列表")
    steps: list[str] = Field(..., min_length=1, description="制作步骤列表")


class RecipeUpdate(BaseModel):
    """更新食谱请求"""
    title: str | None = Field(None, min_length=1, max_length=200, description="食谱标题")
    description: str | None = Field(None, min_length=1, description="食谱简介")
    cover_image: str | None = Field(None, max_length=512, description="封面图片URL")
    ingredients: list[str] | None = Field(None, min_length=1, description="相关食材列表")
    steps: list[str] | None = Field(None, min_length=1, description="制作步骤列表")


class RecipeAuthorOut(BaseModel):
    """食谱作者信息"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    nickname: str | None
    avatar_url: str | None


class RecipeOut(BaseModel):
    """食谱列表输出"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    cover_image: str | None
    author_id: int
    author: RecipeAuthorOut
    like_count: int
    favorite_count: int
    view_count: int
    created_at: datetime
    updated_at: datetime

    # 当前用户的交互状态
    is_liked: bool = False
    is_favorited: bool = False


class RecipeDetailOut(RecipeOut):
    """食谱详情输出（包含食材和步骤）"""
    ingredients: list[str] = Field(default_factory=list, description="相关食材列表")
    steps: list[str] = Field(default_factory=list, description="制作步骤列表")

    @field_validator("ingredients", "steps", mode="before")
    @classmethod
    def parse_json_string(cls, v: str | list) -> list[str]:
        """将 JSON 字符串解析为列表"""
        if isinstance(v, str):
            try:
                return json.loads(v)
            except (json.JSONDecodeError, TypeError):
                return []
        return v if isinstance(v, list) else []


# ============ 通用响应 Schema ============

class RecipeListOut(BaseModel):
    """食谱列表响应"""
    total: int
    page: int
    page_size: int
    items: list[RecipeOut]


class ActionResult(BaseModel):
    """操作结果"""
    success: bool
    message: str = ""
