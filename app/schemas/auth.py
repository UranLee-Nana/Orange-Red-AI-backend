from pydantic import BaseModel, Field

from app.models.user import UserRole


class WxLoginRequest(BaseModel):
    code: str = Field(..., description="wx.login 返回的临时登录凭证")
    encrypted_data: str = Field(..., description="getPhoneNumber 返回的加密数据")
    iv: str = Field(..., description="加密算法的初始向量")
    nickname: str | None = Field(None, max_length=64, description="用户昵称（可选）")
    avatar_url: str | None = Field(None, max_length=512, description="用户头像 URL（可选）")


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    is_new_user: bool = Field(description="是否为新注册用户")
    role: UserRole = Field(description="用户角色：farmer / tourist / admin")
