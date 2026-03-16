"""文章相关 Schema"""
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


# ============ 文章 Schema ============

class ArticleCreate(BaseModel):
    """创建文章请求"""
    title: str = Field(..., min_length=1, max_length=200, description="文章标题")
    content: str = Field(..., min_length=1, description="文章正文")


class ArticleUpdate(BaseModel):
    """更新文章请求"""
    title: str | None = Field(None, min_length=1, max_length=200, description="文章标题")
    content: str | None = Field(None, min_length=1, description="文章正文")


class ArticleAuthorOut(BaseModel):
    """文章作者信息"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    nickname: str | None
    avatar_url: str | None


class ArticleOut(BaseModel):
    """文章列表输出"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    author_id: int
    author: ArticleAuthorOut
    like_count: int
    favorite_count: int
    comment_count: int
    view_count: int
    created_at: datetime
    updated_at: datetime

    # 当前用户的交互状态
    is_liked: bool = False
    is_favorited: bool = False


class ArticleDetailOut(ArticleOut):
    """文章详情输出（继承列表输出）"""
    pass


# ============ 评论 Schema ============

class CommentCreate(BaseModel):
    """创建评论请求"""
    content: str = Field(..., min_length=1, max_length=1000, description="评论内容")
    parent_id: int | None = Field(None, description="父评论ID（子评论时必填）")
    reply_to_user_id: int | None = Field(None, description="回复目标用户ID（子评论时必填）")


class CommentUserOut(BaseModel):
    """评论用户信息"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    nickname: str | None
    avatar_url: str | None


class CommentOut(BaseModel):
    """评论输出"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    article_id: int
    user_id: int
    user: CommentUserOut
    content: str
    parent_id: int | None
    reply_to_user_id: int | None
    reply_to_user: CommentUserOut | None
    created_at: datetime
    updated_at: datetime

    # 子评论列表
    replies: list["CommentOut"] = []


# ============ 通用响应 Schema ============

class ListOut(BaseModel):
    """列表响应"""
    total: int
    page: int
    page_size: int
    items: list


class ArticleListOut(ListOut):
    """文章列表响应"""
    items: list[ArticleOut]


class CommentListOut(ListOut):
    """评论列表响应"""
    items: list[CommentOut]


class ActionResult(BaseModel):
    """操作结果"""
    success: bool
    message: str = ""
