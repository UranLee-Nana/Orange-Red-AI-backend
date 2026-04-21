from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole


class UserRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, user_id: int) -> User | None:
        return await self.db.get(User, user_id)

    async def get_by_phone(self, phone: str) -> User | None:
        stmt = select(User).where(User.phone == phone)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_openid(self, openid: str) -> User | None:
        stmt = select(User).where(User.wx_openid == openid)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def update(self, user: User, **kwargs: object) -> User:
        for key, value in kwargs.items():
            if value is not None and hasattr(user, key):
                setattr(user, key, value)
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def create(self, user: User) -> User:
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def list_users(
        self,
        page: int = 1,
        page_size: int = 20,
        role: UserRole | None = None,
    ) -> tuple[list[User], int]:
        base_stmt = select(User)
        if role is not None:
            base_stmt = base_stmt.where(User.role == role)

        count_stmt = select(func.count()).select_from(base_stmt.subquery())
        total: int = (await self.db.execute(count_stmt)).scalar_one()

        offset = (page - 1) * page_size
        rows_stmt = base_stmt.order_by(User.id.desc()).offset(offset).limit(page_size)
        result = await self.db.execute(rows_stmt)
        users = list(result.scalars().all())

        return users, total
