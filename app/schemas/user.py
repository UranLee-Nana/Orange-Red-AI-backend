from pydantic import BaseModel, ConfigDict, Field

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


class UserRoleUpdate(BaseModel):
    role: UserRole = Field(..., description="目标角色：farmer / tourist / admin")


class UserStatusUpdate(BaseModel):
    is_active: bool = Field(..., description="true=启用，false=禁用")


class AdminUserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    phone: str
    nickname: str | None = None
    avatar_url: str | None = None
    role: UserRole
    is_active: bool
    wx_openid: str


class UserPageOut(BaseModel):
    total: int = Field(..., description="符合条件的用户总数")
    page: int = Field(..., description="当前页码（从 1 开始）")
    page_size: int = Field(..., description="每页条数")
    items: list[AdminUserOut]
