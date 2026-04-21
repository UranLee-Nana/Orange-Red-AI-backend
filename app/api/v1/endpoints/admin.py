from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_admin
from app.models.user import User, UserRole
from app.schemas.user import AdminUserOut, UserPageOut, UserRoleUpdate, UserStatusUpdate
from app.services.user import AdminUserService

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get(
    "/users",
    response_model=UserPageOut,
    summary="管理员：获取用户列表",
    description="支持按角色过滤，分页返回，按注册时间倒序",
)
async def list_users(
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(20, ge=1, le=100, description="每页条数"),
    role: UserRole | None = Query(None, description="按角色过滤：farmer / tourist / admin"),
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> UserPageOut:
    service = AdminUserService(db)
    return await service.list_users(page=page, page_size=page_size, role=role)


@router.get(
    "/users/{user_id}",
    response_model=AdminUserOut,
    summary="管理员：获取单个用户详情",
)
async def get_user(
    user_id: int,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> AdminUserOut:
    service = AdminUserService(db)
    return await service.get_user(user_id)


@router.put(
    "/users/{user_id}/role",
    response_model=AdminUserOut,
    summary="管理员：修改用户角色",
    description="将用户角色切换为 farmer / tourist / admin",
)
async def change_user_role(
    user_id: int,
    body: UserRoleUpdate,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> AdminUserOut:
    service = AdminUserService(db)
    return await service.change_role(user_id, body.role)


@router.put(
    "/users/{user_id}/status",
    response_model=AdminUserOut,
    summary="管理员：启用或禁用用户",
)
async def change_user_status(
    user_id: int,
    body: UserStatusUpdate,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> AdminUserOut:
    service = AdminUserService(db)
    return await service.change_status(user_id, body.is_active)
