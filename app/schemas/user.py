from pydantic import BaseModel, ConfigDict

from app.models.user import UserRole


class UserUpdate(BaseModel):
    nickname: str | None = None
    avatar_url: str | None = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    phone: str
    nickname: str | None = None
    avatar_url: str | None = None
    role: UserRole


class UserDetailOut(UserOut):
    is_active: bool
    wx_openid: str
