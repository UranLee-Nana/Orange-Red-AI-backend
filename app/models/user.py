from sqlalchemy import String, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    phone: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    wx_openid: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    wx_unionid: Mapped[str | None] = mapped_column(String(128), unique=True, index=True, nullable=True)
    wx_session_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    nickname: Mapped[str | None] = mapped_column(String(64), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # 文章关系
    articles: Mapped[list["Article"]] = relationship("Article", back_populates="author")
    # 食谱关系
    recipes: Mapped[list["Recipe"]] = relationship("Recipe", back_populates="author")
    # 展厅动态关系
    exhibitions: Mapped[list["Exhibition"]] = relationship("Exhibition", back_populates="author")
