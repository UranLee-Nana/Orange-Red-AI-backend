"""片区管理模型"""

from sqlalchemy import String, Boolean, Integer, Text, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class Zone(Base, TimestampMixin):
    """片区表"""

    __tablename__ = "zones"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, index=True, comment="片区唯一标识")
    name: Mapped[str] = mapped_column(String(100), comment="片区名称")
    address: Mapped[str] = mapped_column(String(200), comment="果园地址")
    temperature: Mapped[float] = mapped_column(Float, default=0.0, comment="温度（℃）")
    humidity: Mapped[float] = mapped_column(Float, default=0.0, comment="湿度（%）")
    planting_density: Mapped[float] = mapped_column(Float, default=0.0, comment="种植密度（株/亩）")
    description: Mapped[str] = mapped_column(Text, default="", comment="片区描述")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True, comment="是否启用")
    sort_order: Mapped[int] = mapped_column(Integer, default=0, comment="排序权重，数值越大越靠前")

    todos: Mapped[list["ZoneTodo"]] = relationship("ZoneTodo", back_populates="zone", lazy="selectin")


class ZoneTodo(Base, TimestampMixin):
    """片区待办事项表"""

    __tablename__ = "zone_todos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    zone_id: Mapped[int] = mapped_column(Integer, ForeignKey("zones.id", ondelete="CASCADE"), index=True, comment="所属片区 ID")
    title: Mapped[str] = mapped_column(String(200), comment="待办事项标题")
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否已完成")
    sort_order: Mapped[int] = mapped_column(Integer, default=0, comment="排序权重")

    zone: Mapped["Zone"] = relationship("Zone", back_populates="todos")
