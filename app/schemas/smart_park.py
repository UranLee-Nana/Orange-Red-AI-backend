"""智慧游园 Schema"""

from pydantic import BaseModel, Field, ConfigDict


class SmartParkListItem(BaseModel):
    """游园列表项"""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., description="游园 ID")
    name: str = Field(..., description="游园名称")
    region: str = Field(..., description="地区名")
    address: str = Field(..., description="具体地址")
    cover_image: str = Field(..., description="封面图片 URL")
    is_favorited: bool = Field(default=False, description="是否已收藏")


class SmartParkDetailOut(BaseModel):
    """游园详情响应"""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., description="游园 ID")
    name: str = Field(..., description="游园名称")
    region: str = Field(..., description="地区名")
    address: str = Field(..., description="具体地址")
    cover_image: str = Field(..., description="封面图片 URL")
    open_time: str = Field(..., description="开放时间（HH:MM:SS - HH:MM:SS）")
    description: str = Field(..., description="简介文字")
    route_map: str = Field(..., description="路线图 URL")
    is_favorited: bool = Field(default=False, description="是否已收藏")
    created_at: int = Field(..., description="创建时间（Unix 时间戳）")
    updated_at: int = Field(..., description="更新时间（Unix 时间戳）")


class SmartParkListResponse(BaseModel):
    """游园列表响应"""

    total: int = Field(..., description="总数")
    page: int = Field(..., description="当前页码")
    page_size: int = Field(..., description="每页数量")
    items: list[SmartParkListItem] = Field(..., description="游园列表")


class FavoriteActionResponse(BaseModel):
    """收藏操作响应"""

    success: bool = Field(..., description="操作是否成功")
    is_favorited: bool = Field(..., description="当前收藏状态")
    message: str = Field(..., description="提示信息")
