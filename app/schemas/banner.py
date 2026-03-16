from pydantic import BaseModel, ConfigDict


class BannerItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    image_url: str
    link: str | None = None
    sort_order: int


class BannerListOut(BaseModel):
    items: list[BannerItemOut]
