from collections.abc import AsyncGenerator

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessError
from app.core.security import decode_access_token
from app.db.session import get_async_session

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async for session in get_async_session():
        yield session


async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    """解析 JWT，返回用户信息。实际项目中应查库返回 User 模型。"""
    try:
        payload = decode_access_token(token)
    except JWTError:
        raise BusinessError(code="INVALID_TOKEN", message="Could not validate credentials", status_code=401)
    sub: str | None = payload.get("sub")
    if sub is None:
        raise BusinessError(code="INVALID_TOKEN", message="Token missing subject", status_code=401)
    return {"id": sub}


async def require_admin(current_user: dict = Depends(get_current_user)) -> dict:
    """示例：要求管理员权限。实际项目中应检查用户角色。"""
    # TODO: 查库校验角色
    return current_user
