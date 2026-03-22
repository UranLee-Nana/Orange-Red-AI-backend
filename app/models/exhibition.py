"""展厅动态模型"""
from datetime import datetime
from sqlalchemy import String, Text, Integer, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base


class Exhibition(Base):
    """展厅动态表"""
    __tablename__ = "exhibitions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, comment="动态标题")
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="动态正文")
    author_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, comment="作者ID")

    # 统计字段
    like_count: Mapped[int] = mapped_column(Integer, default=0, comment="点赞数")
    favorite_count: Mapped[int] = mapped_column(Integer, default=0, comment="收藏数")
    comment_count: Mapped[int] = mapped_column(Integer, default=0, comment="评论数")
    view_count: Mapped[int] = mapped_column(Integer, default=0, comment="浏览数")

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")

    # 关系
    author: Mapped["User"] = relationship("User", back_populates="exhibitions")
    likes: Mapped[list["ExhibitionLike"]] = relationship("ExhibitionLike", back_populates="exhibition", cascade="all, delete-orphan")
    favorites: Mapped[list["ExhibitionFavorite"]] = relationship("ExhibitionFavorite", back_populates="exhibition", cascade="all, delete-orphan")
    comments: Mapped[list["ExhibitionComment"]] = relationship("ExhibitionComment", back_populates="exhibition", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_exhibition_author_created", "author_id", "created_at"),
        Index("idx_exhibition_created_at", "created_at"),
    )


class ExhibitionLike(Base):
    """展厅动态点赞表"""
    __tablename__ = "exhibition_likes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    exhibition_id: Mapped[int] = mapped_column(Integer, ForeignKey("exhibitions.id"), nullable=False, comment="动态ID")
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, comment="用户ID")
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, comment="点赞时间")

    # 关系
    exhibition: Mapped["Exhibition"] = relationship("Exhibition", back_populates="likes")
    user: Mapped["User"] = relationship("User")

    __table_args__ = (
        Index("idx_exhibition_likes_exhibition_user", "exhibition_id", "user_id", unique=True),
        Index("idx_exhibition_likes_user_created", "user_id", "created_at"),
    )


class ExhibitionFavorite(Base):
    """展厅动态收藏表"""
    __tablename__ = "exhibition_favorites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    exhibition_id: Mapped[int] = mapped_column(Integer, ForeignKey("exhibitions.id"), nullable=False, comment="动态ID")
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, comment="用户ID")
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, comment="收藏时间")

    # 关系
    exhibition: Mapped["Exhibition"] = relationship("Exhibition", back_populates="favorites")
    user: Mapped["User"] = relationship("User")

    __table_args__ = (
        Index("idx_exhibition_favorites_exhibition_user", "exhibition_id", "user_id", unique=True),
        Index("idx_exhibition_favorites_user_created", "user_id", "created_at"),
    )


class ExhibitionComment(Base):
    """展厅动态评论表（支持子评论）"""
    __tablename__ = "exhibition_comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    exhibition_id: Mapped[int] = mapped_column(Integer, ForeignKey("exhibitions.id"), nullable=False, comment="动态ID")
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, comment="评论用户ID")
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="评论内容")

    # 父评论ID，为空表示顶级评论
    parent_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("exhibition_comments.id"), nullable=True, comment="父评论ID")
    # 回复目标用户ID（子评论时使用）
    reply_to_user_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True, comment="回复目标用户ID")

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, comment="评论时间")
    updated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")

    # 关系
    exhibition: Mapped["Exhibition"] = relationship("Exhibition", back_populates="comments")
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])
    reply_to_user: Mapped["User"] = relationship("User", foreign_keys=[reply_to_user_id])

    # 自关联：父评论和子评论
    parent: Mapped["ExhibitionComment | None"] = relationship("ExhibitionComment", remote_side=[id], back_populates="replies")
    replies: Mapped[list["ExhibitionComment"]] = relationship("ExhibitionComment", back_populates="parent", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_exhibition_comment_created", "exhibition_id", "created_at"),
        Index("idx_exhibition_comment_parent_created", "parent_id", "created_at"),
        Index("idx_exhibition_comment_user_created", "user_id", "created_at"),
    )
