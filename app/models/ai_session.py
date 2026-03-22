"""AI 对话会话模型"""

from sqlalchemy import String, Integer, ForeignKey, Text, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Optional

from app.models.base import Base, TimestampMixin


class AISession(Base, TimestampMixin):
    """AI 对话会话表"""

    __tablename__ = "ai_sessions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(36), unique=True, index=True, comment="会话 UUID")
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), index=True, comment="用户 ID")
    title: Mapped[str] = mapped_column(String(200), default="新对话", comment="会话标题")

    # 关联关系
    messages: Mapped[list["AIMessage"]] = relationship(
        "AIMessage",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="AIMessage.created_at",
    )


class AIMessage(Base, TimestampMixin):
    """AI 对话消息表"""

    __tablename__ = "ai_messages"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("ai_sessions.session_id", ondelete="CASCADE"),
        index=True,
        comment="会话 UUID",
    )
    role: Mapped[str] = mapped_column(
        Enum("user", "assistant", name="message_role"),
        comment="角色：user / assistant",
    )
    content: Mapped[str] = mapped_column(Text, comment="消息内容")
    msg_type: Mapped[Optional[str]] = mapped_column(
        Enum("text", "confirmation_request", "confirmation_reply", name="message_type"),
        nullable=True,
        default="text",
        comment="消息类型：text / confirmation_request / confirmation_reply",
    )

    # 关联关系
    session: Mapped["AISession"] = relationship("AISession", back_populates="messages")
