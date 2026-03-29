from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.user import UserOut, UserUpdate
from app.services.user import UserService

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "/me",
    response_model=UserOut,
    summary="获取当前用户信息",
    response_model_exclude_none=True,
)
async def read_current_user(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.put(
    "/me",
    response_model=UserOut,
    summary="更新个人信息",
    response_model_exclude_none=True,
)
async def update_current_user(
    data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserOut:
    """更新当前用户的昵称和头像"""
    service = UserService(db)
    return await service.update_profile(current_user, data)
