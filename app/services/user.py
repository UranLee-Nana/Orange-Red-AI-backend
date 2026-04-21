from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessError
from app.models.user import User, UserRole
from app.repositories.user import UserRepository
from app.schemas.user import AdminUserOut, UserOut, UserPageOut, UserUpdate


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


class AdminUserService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = UserRepository(db)

    async def list_users(
        self,
        page: int = 1,
        page_size: int = 20,
        role: UserRole | None = None,
    ) -> UserPageOut:
        users, total = await self.repo.list_users(page=page, page_size=page_size, role=role)
        return UserPageOut(
            total=total,
            page=page,
            page_size=page_size,
            items=[AdminUserOut.model_validate(u) for u in users],
        )

    async def get_user(self, user_id: int) -> AdminUserOut:
        user = await self.repo.get_by_id(user_id)
        if user is None:
            raise BusinessError(code="USER_NOT_FOUND", message="用户不存在", status_code=404)
        return AdminUserOut.model_validate(user)

    async def change_role(self, user_id: int, new_role: UserRole) -> AdminUserOut:
        user = await self.repo.get_by_id(user_id)
        if user is None:
            raise BusinessError(code="USER_NOT_FOUND", message="用户不存在", status_code=404)
        user = await self.repo.update(user, role=new_role)
        return AdminUserOut.model_validate(user)

    async def change_status(self, user_id: int, is_active: bool) -> AdminUserOut:
        user = await self.repo.get_by_id(user_id)
        if user is None:
            raise BusinessError(code="USER_NOT_FOUND", message="用户不存在", status_code=404)
        user = await self.repo.update(user, is_active=is_active)
        return AdminUserOut.model_validate(user)
