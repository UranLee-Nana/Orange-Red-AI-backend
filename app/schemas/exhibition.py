"""展厅动态相关 Schema"""
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


# ============ 展厅动态 Schema ============

class ExhibitionCreate(BaseModel):
    """创建展厅动态请求"""
    title: str = Field(..., min_length=1, max_length=200, description="动态标题")
    content: str = Field(..., min_length=1, description="动态正文")


class ExhibitionUpdate(BaseModel):
    """更新展厅动态请求"""
    title: str | None = Field(None, min_length=1, max_length=200, description="动态标题")
    content: str | None = Field(None, min_length=1, description="动态正文")


class ExhibitionAuthorOut(BaseModel):
    """展厅动态作者信息"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    nickname: str | None
    avatar_url: str | None


class ExhibitionOut(BaseModel):
    """展厅动态列表输出"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    author_id: int
    author: ExhibitionAuthorOut
    like_count: int
    favorite_count: int
    comment_count: int
    view_count: int
    created_at: datetime
    updated_at: datetime

    # 当前用户的交互状态
    is_liked: bool = False
    is_favorited: bool = False


class ExhibitionDetailOut(ExhibitionOut):
    """展厅动态详情输出（继承列表输出）"""
    pass


# ============ 评论 Schema ============

class ExhibitionCommentCreate(BaseModel):
    """创建评论请求"""
    content: str = Field(..., min_length=1, max_length=1000, description="评论内容")
    parent_id: int | None = Field(None, description="父评论ID（子评论时必填）")
    reply_to_user_id: int | None = Field(None, description="回复目标用户ID（子评论时必填）")


class ExhibitionCommentUserOut(BaseModel):
    """评论用户信息"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    nickname: str | None
    avatar_url: str | None


class ExhibitionCommentOut(BaseModel):
    """评论输出"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    exhibition_id: int
    user_id: int
    user: ExhibitionCommentUserOut
    content: str
    parent_id: int | None
    reply_to_user_id: int | None
    reply_to_user: ExhibitionCommentUserOut | None
    created_at: datetime
    updated_at: datetime

    # 子评论列表
    replies: list["ExhibitionCommentOut"] = []


# ============ 通用响应 Schema ============

class ExhibitionListOut(BaseModel):
    """展厅动态列表响应"""
    total: int
    page: int
    page_size: int
    items: list[ExhibitionOut]


class ExhibitionCommentListOut(BaseModel):
    """评论列表响应"""
    total: int
    page: int
    page_size: int
    items: list[ExhibitionCommentOut]


class ActionResult(BaseModel):
    """操作结果"""
    success: bool
    message: str = ""
