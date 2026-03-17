"""养生食谱模型"""
from datetime import datetime
from sqlalchemy import String, Text, Integer, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base


class Recipe(Base):
    """养生食谱表"""
    __tablename__ = "recipes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, comment="食谱标题")
    description: Mapped[str] = mapped_column(Text, nullable=False, comment="食谱简介")
    cover_image: Mapped[str | None] = mapped_column(String(512), nullable=True, comment="封面图片URL")
    ingredients: Mapped[str] = mapped_column(Text, nullable=False, comment="相关食材（JSON格式）")
    steps: Mapped[str] = mapped_column(Text, nullable=False, comment="制作步骤（JSON格式）")
    author_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, comment="作者ID")

    # 统计字段
    like_count: Mapped[int] = mapped_column(Integer, default=0, comment="喜欢数")
    favorite_count: Mapped[int] = mapped_column(Integer, default=0, comment="收藏数")
    view_count: Mapped[int] = mapped_column(Integer, default=0, comment="浏览数")

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")

    # 关系
    author: Mapped["User"] = relationship("User", back_populates="recipes")
    likes: Mapped[list["RecipeLike"]] = relationship("RecipeLike", back_populates="recipe", cascade="all, delete-orphan")
    favorites: Mapped[list["RecipeFavorite"]] = relationship("RecipeFavorite", back_populates="recipe", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_recipe_author_created", "author_id", "created_at"),
        Index("idx_recipe_created_at", "created_at"),
        Index("idx_recipe_like_count", "like_count"),
        Index("idx_recipe_view_count", "view_count"),
    )


class RecipeLike(Base):
    """食谱喜欢表"""
    __tablename__ = "recipe_likes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    recipe_id: Mapped[int] = mapped_column(Integer, ForeignKey("recipes.id"), nullable=False, comment="食谱ID")
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, comment="用户ID")
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, comment="喜欢时间")

    # 关系
    recipe: Mapped["Recipe"] = relationship("Recipe", back_populates="likes")
    user: Mapped["User"] = relationship("User")

    __table_args__ = (
        Index("idx_recipe_likes_recipe_user", "recipe_id", "user_id", unique=True),
        Index("idx_recipe_likes_user_created", "user_id", "created_at"),
    )


class RecipeFavorite(Base):
    """食谱收藏表"""
    __tablename__ = "recipe_favorites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    recipe_id: Mapped[int] = mapped_column(Integer, ForeignKey("recipes.id"), nullable=False, comment="食谱ID")
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, comment="用户ID")
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, comment="收藏时间")

    # 关系
    recipe: Mapped["Recipe"] = relationship("Recipe", back_populates="favorites")
    user: Mapped["User"] = relationship("User")

    __table_args__ = (
        Index("idx_recipe_favorites_recipe_user", "recipe_id", "user_id", unique=True),
        Index("idx_recipe_favorites_user_created", "user_id", "created_at"),
    )
