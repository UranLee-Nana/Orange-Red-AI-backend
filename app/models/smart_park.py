"""智慧游园模型"""

from sqlalchemy import String, Boolean, Integer, Text, Time
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class SmartPark(Base, TimestampMixin):
    """智慧游园表"""

    __tablename__ = "smart_parks"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), comment="游园名称")
    region: Mapped[str] = mapped_column(String(50), index=True, comment="地区名")
    address: Mapped[str] = mapped_column(String(200), comment="具体地址")
    cover_image: Mapped[str] = mapped_column(String(512), comment="封面图片 OSS 对象名")
    open_time_start: Mapped[str] = mapped_column(Time, comment="开放开始时间")
    open_time_end: Mapped[str] = mapped_column(Time, comment="开放结束时间")
    description: Mapped[str] = mapped_column(Text, comment="简介文字")
    route_map: Mapped[str] = mapped_column(String(512), comment="路线图 OSS 对象名")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True, comment="是否启用")
    sort_order: Mapped[int] = mapped_column(Integer, default=0, comment="排序权重，数值越大越靠前")
