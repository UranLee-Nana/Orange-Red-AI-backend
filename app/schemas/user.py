from pydantic import BaseModel, ConfigDict


class UserUpdate(BaseModel):
    nickname: str | None = None
    avatar_url: str | None = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    phone: str
    nickname: str | None = None
    avatar_url: str | None = None


class UserDetailOut(UserOut):
    is_active: bool
    wx_openid: str
