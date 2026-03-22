"""片区管理接口"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.schemas.zone import (
    ZoneCreate,
    ZoneUpdate,
    ZoneListResponse,
    ZoneDetailOut,
    ZoneTodoCreate,
    ZoneTodoUpdate,
    ZoneTodoOut,
)
from app.services.zone import ZoneService

router = APIRouter(prefix="/zones", tags=["Zone"])


# ── 片区接口 ──


@router.get(
    "",
    response_model=ZoneListResponse,
    summary="获取片区列表",
    description="获取所有片区列表，支持分页和关键词搜索",
    response_model_exclude_none=True,
)
async def get_zone_list(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    keyword: str | None = Query(None, description="关键词搜索（名称、地址模糊匹配）"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ZoneListResponse:
    """获取片区列表"""
    service = ZoneService(db)
    return await service.get_zone_list(page, page_size, keyword)


@router.post(
    "",
    response_model=ZoneDetailOut,
    summary="创建片区",
    description="创建一个新的片区，code 为唯一标识",
    response_model_exclude_none=True,
    status_code=201,
)
async def create_zone(
    data: ZoneCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ZoneDetailOut:
    """创建片区"""
    service = ZoneService(db)
    return await service.create_zone(data)


@router.get(
    "/code/{code}",
    response_model=ZoneDetailOut,
    summary="根据唯一标识获取片区详情",
    description="通过片区唯一标识（code）获取片区详细信息，包括果园信息和待办事项",
    response_model_exclude_none=True,
)
async def get_zone_by_code(
    code: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ZoneDetailOut:
    """根据唯一标识获取片区详情"""
    service = ZoneService(db)
    return await service.get_zone_by_code(code)


@router.get(
    "/{zone_id}",
    response_model=ZoneDetailOut,
    summary="获取片区详情",
    description="获取指定片区的详细信息，包括果园温度、湿度、地址、种植密度及待办事项",
    response_model_exclude_none=True,
)
async def get_zone_detail(
    zone_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ZoneDetailOut:
    """获取片区详情"""
    service = ZoneService(db)
    return await service.get_zone_detail(zone_id)


@router.patch(
    "/{zone_id}",
    response_model=ZoneDetailOut,
    summary="更新片区信息",
    description="部分更新片区信息（温度、湿度、地址、种植密度等）",
    response_model_exclude_none=True,
)
async def update_zone(
    zone_id: int,
    data: ZoneUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ZoneDetailOut:
    """更新片区信息"""
    service = ZoneService(db)
    return await service.update_zone(zone_id, data)


# ── 片区待办事项接口 ──


@router.post(
    "/{zone_id}/todos",
    response_model=ZoneTodoOut,
    summary="创建待办事项",
    description="为指定片区创建一条待办事项",
    response_model_exclude_none=True,
    status_code=201,
)
async def create_zone_todo(
    zone_id: int,
    data: ZoneTodoCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ZoneTodoOut:
    """创建待办事项"""
    service = ZoneService(db)
    return await service.create_todo(zone_id, data)


@router.patch(
    "/{zone_id}/todos/{todo_id}",
    response_model=ZoneTodoOut,
    summary="更新待办事项",
    description="更新指定待办事项的标题、完成状态等",
    response_model_exclude_none=True,
)
async def update_zone_todo(
    zone_id: int,
    todo_id: int,
    data: ZoneTodoUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ZoneTodoOut:
    """更新待办事项"""
    service = ZoneService(db)
    return await service.update_todo(zone_id, todo_id, data)


@router.post(
    "/{zone_id}/todos/{todo_id}/toggle",
    response_model=ZoneTodoOut,
    summary="切换待办事项完成状态",
    description="切换待办事项的完成/未完成状态（如标记'已浇水'）",
    response_model_exclude_none=True,
)
async def toggle_zone_todo(
    zone_id: int,
    todo_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ZoneTodoOut:
    """切换待办事项完成状态"""
    service = ZoneService(db)
    return await service.toggle_todo(zone_id, todo_id)


@router.delete(
    "/{zone_id}/todos/{todo_id}",
    summary="删除待办事项",
    description="删除指定的待办事项",
    status_code=204,
)
async def delete_zone_todo(
    zone_id: int,
    todo_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """删除待办事项"""
    service = ZoneService(db)
    await service.delete_todo(zone_id, todo_id)
