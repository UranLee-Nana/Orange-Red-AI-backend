from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.schemas.user import UserCreate, UserOut
from app.services.user import UserService

router = APIRouter(prefix="/users", tags=["Users"])


@router.post(
    "",
    response_model=UserOut,
    status_code=201,
    summary="Create a new user",
    response_model_exclude_none=True,
)
async def create_user(body: UserCreate, db: AsyncSession = Depends(get_db)) -> UserOut:
    service = UserService(db)
    user = await service.create(body)
    return user


@router.get(
    "/me",
    response_model=UserOut,
    summary="Get current user profile",
    response_model_exclude_none=True,
)
async def read_current_user(current_user: dict = Depends(get_current_user)) -> dict:
    return current_user
