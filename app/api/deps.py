from collections.abc import AsyncGenerator

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessError
from app.core.security import decode_access_token
from app.db.redis import get_redis_client
from app.db.session import get_async_session
from app.models.user import User, UserRole
from app.repositories.user import UserRepository

bearer_scheme = HTTPBearer()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async for session in get_async_session():
        yield session


async def get_redis() -> Redis:
    return await get_redis_client()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    try:
        payload = decode_access_token(credentials.credentials)
    except JWTError:
        raise BusinessError(code="INVALID_TOKEN", message="无效的登录凭证", status_code=401)

    user_id_str: str | None = payload.get("sub")
    if user_id_str is None:
        raise BusinessError(code="INVALID_TOKEN", message="Token 缺少用户标识", status_code=401)

    repo = UserRepository(db)
    user = await repo.get_by_id(int(user_id_str))
    if user is None:
        raise BusinessError(code="USER_NOT_FOUND", message="用户不存在", status_code=401)
    if not user.is_active:
        raise BusinessError(code="USER_DISABLED", message="用户已被禁用", status_code=403)

    return user


async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.ADMIN:
        raise BusinessError(code="ADMIN_REQUIRED", message="需要管理员权限", status_code=403)
    return current_user


async def require_farmer(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role not in (UserRole.FARMER, UserRole.ADMIN):
        raise BusinessError(code="FARMER_REQUIRED", message="需要农户或管理员权限", status_code=403)
    return current_user
