from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserOut, UserUpdate


class UserService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = UserRepository(db)

    async def get_by_id(self, user_id: int) -> UserOut | None:
        user = await self.repo.get_by_id(user_id)
        if user is None:
            return None
        return UserOut.model_validate(user)

    async def update_profile(self, user: User, data: UserUpdate) -> UserOut:
        """更新用户个人信息（昵称、头像）"""
        update_fields = data.model_dump(exclude_unset=True)
        user = await self.repo.update(user, **update_fields)
        return UserOut.model_validate(user)
