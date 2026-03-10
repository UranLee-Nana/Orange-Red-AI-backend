from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.schemas.auth import WxLoginRequest, TokenOut
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/login",
    response_model=TokenOut,
    summary="微信小程序登录/注册",
    description="前端传入 wx.login 获取的 code 和 getPhoneNumber 获取的加密数据，后端解密手机号并自动判断登录或注册",
    response_model_exclude_none=True,
)
async def wx_login(body: WxLoginRequest, db: AsyncSession = Depends(get_db)) -> TokenOut:
    service = AuthService(db)
    return await service.wx_login(
        code=body.code,
        encrypted_data=body.encrypted_data,
        iv=body.iv,
        nickname=body.nickname,
        avatar_url=body.avatar_url,
    )
