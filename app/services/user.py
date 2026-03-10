from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.user import UserRepository
from app.schemas.user import UserOut


class UserService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = UserRepository(db)

    async def get_by_id(self, user_id: int) -> UserOut | None:
        user = await self.repo.get_by_id(user_id)
        if user is None:
            return None
        return UserOut.model_validate(user)
