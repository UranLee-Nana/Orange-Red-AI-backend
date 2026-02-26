from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessError
from app.core.security import hash_password
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserCreate, UserOut


class UserService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = UserRepository(db)

    async def create(self, data: UserCreate) -> UserOut:
        if await self.repo.get_by_email(data.email):
            raise BusinessError(code="EMAIL_EXISTS", message="Email already registered")
        if await self.repo.get_by_username(data.username):
            raise BusinessError(code="USERNAME_EXISTS", message="Username already taken")

        user = User(
            username=data.username,
            email=data.email,
            password_hash=hash_password(data.password),
        )
        user = await self.repo.create(user)
        return UserOut.model_validate(user)
