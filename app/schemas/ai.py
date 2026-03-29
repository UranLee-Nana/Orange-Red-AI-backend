"""AI 对话相关 Schema"""

from typing import Literal

from pydantic import BaseModel, Field, model_validator


class SessionCreateOut(BaseModel):
    """创建会话响应"""

    session_id: str = Field(..., description="会话 ID")


class ChatRequest(BaseModel):
    """发送消息请求"""

    message: str | None = Field(None, min_length=1, max_length=2000, description="用户消息")
    age: int | str | None = Field(None, description="橘红树树龄")
    image: str | None = Field(None, max_length=4000, description="图片信息")
    ext: str | None = Field(None, min_length=1, max_length=2000, description="额外补充描述，如症状、地块情况、近期管理情况等")

    @model_validator(mode="after")
    def validate_request(self) -> "ChatRequest":
        has_message = self.message is not None
        has_additional_info = (
            self.age is not None
            or self.image is not None
            or self.ext is not None
        )

        if not has_message and not has_additional_info:
            raise ValueError("message 和补充信息不能同时为空")

        if has_additional_info and (self.age is None or self.ext is None):
            raise ValueError("补充信息必须包含 age（橘红树树龄）和 ext（补充描述）")

        return self


class ChatResponse(BaseModel):
    """发送消息响应"""

    session_id: str = Field(..., description="会话 ID")
    user_message: str = Field(..., description="用户消息")
    ai_response: str = Field(..., description="AI 回复")
    status: Literal["needs_confirmation", "completed"] = Field(..., description="对话状态")
    required_fields: list[str] = Field(default_factory=list, description="必填补充字段")
    optional_fields: list[str] = Field(default_factory=list, description="可选补充字段")


class MessageItem(BaseModel):
    """对话消息项"""

    role: str = Field(..., description="角色：user / assistant")
    content: str = Field(..., description="消息内容")
    msg_type: str = Field(default="text", description="消息类型：text / confirmation_request / confirmation_reply")


class HistoryResponse(BaseModel):
    """对话历史响应"""

    session_id: str = Field(..., description="会话 ID")
    messages: list[MessageItem] = Field(..., description="对话历史")


class SessionItem(BaseModel):
    """会话列表项"""

    session_id: str = Field(..., description="会话 ID")
    title: str = Field(..., description="会话标题")
    created_at: int = Field(..., description="创建时间（Unix 时间戳）")
    updated_at: int = Field(..., description="最后更新时间（Unix 时间戳）")
    message_count: int = Field(..., description="消息数量")


class SessionListResponse(BaseModel):
    """会话列表响应"""

    total: int = Field(..., description="总数")
    page: int = Field(..., description="当前页码")
    page_size: int = Field(..., description="每页数量")
    items: list[SessionItem] = Field(..., description="会话列表")


class SessionDetailResponse(BaseModel):
    """会话详情响应"""

    session_id: str = Field(..., description="会话 ID")
    title: str = Field(..., description="会话标题")
    created_at: int = Field(..., description="创建时间（Unix 时间戳）")
    updated_at: int = Field(..., description="最后更新时间（Unix 时间戳）")
    message_count: int = Field(..., description="消息数量")
    messages: list[MessageItem] = Field(..., description="对话历史")
