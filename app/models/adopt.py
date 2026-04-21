from datetime import date

from sqlalchemy import Boolean, Date, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class AdoptTree(Base, TimestampMixin):
    __tablename__ = "adopt_trees"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), index=True)
    display_name: Mapped[str] = mapped_column(String(100), default="化橘红")
    age_label: Mapped[str] = mapped_column(String(50))
    estimated_yield_label: Mapped[str] = mapped_column(String(50))
    yield_score: Mapped[int] = mapped_column(Integer, default=0, index=True)
    status_text: Mapped[str] = mapped_column(String(100))
    weather_tag: Mapped[str] = mapped_column(String(100), default="")
    image_url: Mapped[str] = mapped_column(String(512))
    tags: Mapped[str] = mapped_column(String(500), default="")
    blockchain_hash: Mapped[str] = mapped_column(String(255), default="")
    farmer_name: Mapped[str] = mapped_column(String(100), default="")
    farmer_avatar: Mapped[str | None] = mapped_column(String(512), nullable=True)
    weather_location: Mapped[str] = mapped_column(String(100), default="")
    weather_wind: Mapped[str] = mapped_column(String(100), default="")
    weather_temperature: Mapped[int] = mapped_column(Integer, default=0)
    growth_stage: Mapped[str] = mapped_column(String(50), default="幼苗期")
    growth_progress: Mapped[int] = mapped_column(Integer, default=0)
    power_value: Mapped[int] = mapped_column(Integer, default=0)
    grid_id: Mapped[int | None] = mapped_column(Integer, index=True, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    orders: Mapped[list["AdoptOrder"]] = relationship("AdoptOrder", back_populates="tree", lazy="selectin")
    timeline_events: Mapped[list["AdoptTimelineEvent"]] = relationship(
        "AdoptTimelineEvent", back_populates="tree", lazy="selectin"
    )
    messages: Mapped[list["AdoptMessage"]] = relationship("AdoptMessage", back_populates="tree", lazy="selectin")


class AdoptOrder(Base, TimestampMixin):
    __tablename__ = "adopt_orders"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    order_no: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    tree_id: Mapped[int] = mapped_column(Integer, ForeignKey("adopt_trees.id", ondelete="RESTRICT"), index=True)
    package_id: Mapped[int] = mapped_column(Integer)
    package_name: Mapped[str] = mapped_column(String(100))
    package_price: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(50), default="pending_payment", index=True)

    tree: Mapped[AdoptTree] = relationship("AdoptTree", back_populates="orders", lazy="selectin")


class AdoptTimelineEvent(Base, TimestampMixin):
    __tablename__ = "adopt_timeline_events"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    tree_id: Mapped[int] = mapped_column(Integer, ForeignKey("adopt_trees.id", ondelete="CASCADE"), index=True)
    event_type: Mapped[str] = mapped_column(String(100))
    tag_type: Mapped[str] = mapped_column(String(20))
    event_date: Mapped[date] = mapped_column(Date, index=True)
    description: Mapped[str] = mapped_column(Text)
    image_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    alert_info: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)

    tree: Mapped[AdoptTree] = relationship("AdoptTree", back_populates="timeline_events", lazy="selectin")


class AdoptMessage(Base, TimestampMixin):
    __tablename__ = "adopt_messages"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    tree_id: Mapped[int] = mapped_column(Integer, ForeignKey("adopt_trees.id", ondelete="CASCADE"), index=True)
    tag: Mapped[str] = mapped_column(String(50))
    tag_type: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(Text)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, index=True)

    tree: Mapped[AdoptTree] = relationship("AdoptTree", back_populates="messages", lazy="selectin")


class AdoptGridSnapshot(Base, TimestampMixin):
    __tablename__ = "adopt_grid_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    grid_id: Mapped[int] = mapped_column(Integer, unique=True, index=True)
    soil_moisture: Mapped[int] = mapped_column(Integer, default=0)
    temperature: Mapped[int] = mapped_column(Integer, default=0)
    ai_health_score: Mapped[int] = mapped_column(Integer, default=0)
    panorama_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
