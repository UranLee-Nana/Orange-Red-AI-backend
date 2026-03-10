"""AI 对话相关 Schema"""

from pydantic import BaseModel, Field


class SessionCreateOut(BaseModel):
    """创建会话响应"""

    session_id: str = Field(..., description="会话 ID")


class ChatRequest(BaseModel):
    """发送消息请求"""

    message: str = Field(..., min_length=1, max_length=2000, description="用户消息")


class ChatResponse(BaseModel):
    """发送消息响应"""

    session_id: str = Field(..., description="会话 ID")
    user_message: str = Field(..., description="用户消息")
    ai_response: str = Field(..., description="AI 回复")


class MessageItem(BaseModel):
    """对话消息项"""

    role: str = Field(..., description="角色：user / assistant")
    content: str = Field(..., description="消息内容")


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
