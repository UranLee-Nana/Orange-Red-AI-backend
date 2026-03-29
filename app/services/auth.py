import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import BusinessError
from app.core.security import create_access_token, decrypt_wx_data
from app.models.user import User, UserRole
from app.repositories.user import UserRepository
from app.schemas.auth import TokenOut

WX_CODE2SESSION_URL = "https://api.weixin.qq.com/sns/jscode2session"


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = UserRepository(db)

    async def wx_login(
        self,
        code: str,
        encrypted_data: str,
        iv: str,
        nickname: str | None = None,
        avatar_url: str | None = None,
    ) -> TokenOut:
        """微信小程序登录/注册。

        Args:
            code: wx.login 返回的临时登录凭证
            encrypted_data: getPhoneNumber 返回的加密数据
            iv: 加密算法的初始向量
            nickname: 用户昵称（可选）
            avatar_url: 用户头像 URL（可选）

        Returns:
            TokenOut: 包含 access_token 和 is_new_user 标识
        """
        # 1. 调用微信 API 获取 openid/unionid/session_key
        wx_data = await self._code2session(code)
        openid = wx_data["openid"]
        session_key = wx_data["session_key"]
        unionid = wx_data.get("unionid")  # 可能为空

        # 2. 使用 session_key 解密手机号
        phone_data = decrypt_wx_data(session_key, encrypted_data, iv)
        phone = phone_data.get("purePhoneNumber") or phone_data.get("phoneNumber")

        if not phone:
            raise BusinessError(
                code="WX_PHONE_NOT_FOUND",
                message="未能获取手机号",
            )

        # 3. 查询用户（优先用 openid，其次用 phone）
        user = await self.repo.get_by_openid(openid)
        if user is None:
            user = await self.repo.get_by_phone(phone)

        is_new_user = False

        # 4. 创建或更新用户
        if user is None:
            user = User(
                phone=phone,
                wx_openid=openid,
                wx_unionid=unionid,
                wx_session_key=session_key,
                nickname=nickname,
                avatar_url=avatar_url,
                role=UserRole.TOURIST,
            )
            user = await self.repo.create(user)
            is_new_user = True
        else:
            # 更新微信信息
            user.wx_openid = openid
            user.wx_unionid = unionid
            user.wx_session_key = session_key
            if nickname:
                user.nickname = nickname
            if avatar_url:
                user.avatar_url = avatar_url
            await self.repo.db.commit()

        # 5. 生成 JWT token
        token = create_access_token(subject=str(user.id))
        return TokenOut(access_token=token, is_new_user=is_new_user, role=user.role)

    async def _code2session(self, code: str) -> dict:
        """调用微信 code2session 接口获取用户信息。

        Args:
            code: wx.login 返回的临时登录凭证

        Returns:
            dict: 包含 openid, session_key, unionid（可选）的字典

        Raises:
            BusinessError: 微信 API 调用失败
        """
        params = {
            "appid": settings.WX_APPID,
            "secret": settings.WX_APP_SECRET,
            "js_code": code,
            "grant_type": "authorization_code",
        }
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(WX_CODE2SESSION_URL, params=params)
            data = resp.json()

        if "openid" not in data:
            errcode = data.get("errcode", "UNKNOWN")
            errmsg = data.get("errmsg", "微信登录失败")
            raise BusinessError(
                code=f"WX_LOGIN_FAILED_{errcode}",
                message=errmsg,
            )
        return data
