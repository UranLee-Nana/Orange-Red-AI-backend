"""片区管理 Schema"""

from pydantic import BaseModel, Field, ConfigDict


# ── ZoneTodo Schemas ──

class ZoneTodoCreate(BaseModel):
    """创建待办事项请求"""

    title: str = Field(..., min_length=1, max_length=200, description="待办事项标题")
    sort_order: int = Field(default=0, description="排序权重")


class ZoneTodoUpdate(BaseModel):
    """更新待办事项请求"""

    title: str | None = Field(default=None, min_length=1, max_length=200, description="待办事项标题")
    is_completed: bool | None = Field(default=None, description="是否已完成")
    sort_order: int | None = Field(default=None, description="排序权重")


class ZoneTodoOut(BaseModel):
    """待办事项响应"""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., description="待办事项 ID")
    zone_id: int = Field(..., description="所属片区 ID")
    title: str = Field(..., description="待办事项标题")
    is_completed: bool = Field(..., description="是否已完成")
    sort_order: int = Field(..., description="排序权重")
    created_at: int = Field(..., description="创建时间（Unix 时间戳）")
    updated_at: int = Field(..., description="更新时间（Unix 时间戳）")


# ── Zone Schemas ──

class ZoneCreate(BaseModel):
    """创建片区请求"""

    code: str = Field(..., min_length=1, max_length=50, description="片区唯一标识")
    name: str = Field(..., min_length=1, max_length=100, description="片区名称")
    address: str = Field(..., min_length=1, max_length=200, description="果园地址")
    temperature: float = Field(default=0.0, description="温度（℃）")
    humidity: float = Field(default=0.0, description="湿度（%）")
    planting_density: float = Field(default=0.0, description="种植密度（株/亩）")
    description: str = Field(default="", max_length=2000, description="片区描述")


class ZoneUpdate(BaseModel):
    """更新片区请求"""

    name: str | None = Field(default=None, min_length=1, max_length=100, description="片区名称")
    address: str | None = Field(default=None, min_length=1, max_length=200, description="果园地址")
    temperature: float | None = Field(default=None, description="温度（℃）")
    humidity: float | None = Field(default=None, description="湿度（%）")
    planting_density: float | None = Field(default=None, description="种植密度（株/亩）")
    description: str | None = Field(default=None, max_length=2000, description="片区描述")


class ZoneListItem(BaseModel):
    """片区列表项"""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., description="片区 ID")
    code: str = Field(..., description="片区唯一标识")
    name: str = Field(..., description="片区名称")
    address: str = Field(..., description="果园地址")
    temperature: float = Field(..., description="温度（℃）")
    humidity: float = Field(..., description="湿度（%）")
    planting_density: float = Field(..., description="种植密度（株/亩）")


class ZoneDetailOut(BaseModel):
    """片区详情响应（含待办事项）"""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., description="片区 ID")
    code: str = Field(..., description="片区唯一标识")
    name: str = Field(..., description="片区名称")
    address: str = Field(..., description="果园地址")
    temperature: float = Field(..., description="温度（℃）")
    humidity: float = Field(..., description="湿度（%）")
    planting_density: float = Field(..., description="种植密度（株/亩）")
    description: str = Field(..., description="片区描述")
    todos: list[ZoneTodoOut] = Field(default_factory=list, description="待办事项列表")
    created_at: int = Field(..., description="创建时间（Unix 时间戳）")
    updated_at: int = Field(..., description="更新时间（Unix 时间戳）")


class ZoneListResponse(BaseModel):
    """片区列表响应"""

    total: int = Field(..., description="总数")
    page: int = Field(..., description="当前页码")
    page_size: int = Field(..., description="每页数量")
    items: list[ZoneListItem] = Field(..., description="片区列表")
