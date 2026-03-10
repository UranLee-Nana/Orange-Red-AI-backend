from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.user import UserOut

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "/me",
    response_model=UserOut,
    summary="获取当前用户信息",
    response_model_exclude_none=True,
)
async def read_current_user(current_user: User = Depends(get_current_user)) -> User:
    return current_user
