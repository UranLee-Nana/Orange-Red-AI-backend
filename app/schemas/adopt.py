from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AdoptBaseModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class AdoptTreeItem(AdoptBaseModel):
    id: int
    name: str
    age: str
    estimated_yield: str = Field(alias="estimatedYield")
    status: str
    weather_tag: str = Field(alias="weatherTag")
    image_url: str = Field(alias="imageUrl")


class AdoptTreeListData(AdoptBaseModel):
    total: int
    list: list[AdoptTreeItem]


class AdoptPackageItem(AdoptBaseModel):
    id: int
    name: str
    desc: str
    price: int
    tag: str
    period: str


class AdoptPackageListData(AdoptBaseModel):
    list: list[AdoptPackageItem]


class PaymentInfoOut(AdoptBaseModel):
    time_stamp: str = Field(alias="timeStamp")
    nonce_str: str = Field(alias="nonceStr")
    package: str
    sign_type: str = Field(alias="signType")
    pay_sign: str = Field(alias="paySign")


class CreateAdoptOrderIn(AdoptBaseModel):
    tree_id: int = Field(alias="treeId")
    package_id: int = Field(alias="packageId")


class CreateAdoptOrderData(AdoptBaseModel):
    order_id: str = Field(alias="orderId")
    status: str
    payment_info: PaymentInfoOut = Field(alias="paymentInfo")


class OrderPackageOut(AdoptBaseModel):
    id: int
    name: str


class WeatherInfoOut(AdoptBaseModel):
    location: str
    wind: str
    temperature: int


class AdoptOrderTreeOut(AdoptBaseModel):
    id: int
    name: str
    display_name: str = Field(alias="displayName")
    image_url: str = Field(alias="imageUrl")
    age: str
    blockchain_hash: str = Field(alias="blockchainHash")
    farmer_name: str = Field(alias="farmerName")
    farmer_avatar: str | None = Field(alias="farmerAvatar")
    weather_info: WeatherInfoOut = Field(alias="weatherInfo")
    growth_stage: str = Field(alias="growthStage")
    growth_progress: int = Field(alias="growthProgress")
    power_value: int = Field(alias="powerValue")


class AdoptOrderDetailData(AdoptBaseModel):
    order_id: str = Field(alias="orderId")
    package: OrderPackageOut
    tree: AdoptOrderTreeOut


class TimelineItemOut(AdoptBaseModel):
    id: int
    type: str
    tag_type: str = Field(alias="tagType")
    date: str
    desc: str
    image_url: str | None = Field(alias="imageUrl")
    alert_info: str | None = Field(alias="alertInfo")


class TimelineListData(AdoptBaseModel):
    list: list[TimelineItemOut]


class TreeActionIn(AdoptBaseModel):
    action: Literal["water", "fertilize"]


class TreeActionData(AdoptBaseModel):
    message: str
    power_value: int = Field(alias="powerValue")


class AdoptMessageItem(AdoptBaseModel):
    id: int
    tag: str
    tag_type: str = Field(alias="tagType")
    title: str
    content: str
    tree_name: str = Field(alias="treeName")
    time: str
    read: bool


class AdoptMessageListData(AdoptBaseModel):
    total: int
    unread_count: int = Field(alias="unreadCount")
    list: list[AdoptMessageItem]


class GridSnapshotData(AdoptBaseModel):
    soil_moisture: int = Field(alias="soilMoisture")
    temperature: int
    ai_health_score: int = Field(alias="aiHealthScore")
    panorama_url: str | None = Field(alias="panoramaUrl")


class AdoptQrCodeData(AdoptBaseModel):
    order_id: str = Field(alias="orderId")
    tree_id: int = Field(alias="treeId")
    blockchain_hash: str = Field(alias="blockchainHash")
    share_token: str = Field(alias="shareToken")
    share_url: str = Field(alias="shareUrl")
    qr_code_data_url: str = Field(alias="qrCodeDataUrl")


class AdoptSharedTreeData(AdoptBaseModel):
    order_id: str = Field(alias="orderId")
    tree: AdoptOrderTreeOut


class AdoptApiResponseBase(AdoptBaseModel):
    code: int = 0
    message: str = "ok"


class AdoptTreeListResponse(AdoptApiResponseBase):
    data: AdoptTreeListData


class AdoptPackageListResponse(AdoptApiResponseBase):
    data: AdoptPackageListData


class CreateAdoptOrderResponse(AdoptApiResponseBase):
    data: CreateAdoptOrderData


class AdoptOrderDetailResponse(AdoptApiResponseBase):
    data: AdoptOrderDetailData


class TimelineListResponse(AdoptApiResponseBase):
    data: TimelineListData


class TreeActionResponse(AdoptApiResponseBase):
    data: TreeActionData


class AdoptMessageListResponse(AdoptApiResponseBase):
    data: AdoptMessageListData


class GridSnapshotResponse(AdoptApiResponseBase):
    data: GridSnapshotData


class AdoptQrCodeResponse(AdoptApiResponseBase):
    data: AdoptQrCodeData


class AdoptSharedTreeResponse(AdoptApiResponseBase):
    data: AdoptSharedTreeData


class EmptyDataResponse(AdoptApiResponseBase):
    data: None = None
