"""游园收藏模型"""

from sqlalchemy import Integer, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class ParkFavorite(Base, TimestampMixin):
    """游园收藏表"""

    __tablename__ = "park_favorites"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), index=True, comment="用户 ID")
    park_id: Mapped[int] = mapped_column(Integer, ForeignKey("smart_parks.id"), index=True, comment="游园 ID")

    # 联合唯一约束：一个用户对同一个游园只能收藏一次
    __table_args__ = (
        UniqueConstraint("user_id", "park_id", name="uq_user_park"),
    )
