"""片区管理 Service"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessError
from app.models.zone import Zone, ZoneTodo
from app.repositories.zone import ZoneRepository
from app.repositories.zone_todo import ZoneTodoRepository
from app.schemas.zone import (
    ZoneCreate,
    ZoneUpdate,
    ZoneListItem,
    ZoneListResponse,
    ZoneDetailOut,
    ZoneTodoCreate,
    ZoneTodoUpdate,
    ZoneTodoOut,
)


class ZoneService:
    """片区管理业务逻辑层"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = ZoneRepository(db)
        self.todo_repo = ZoneTodoRepository(db)

    # ── 片区 CRUD ──

    async def get_zone_list(
        self,
        page: int = 1,
        page_size: int = 20,
        keyword: str | None = None,
    ) -> ZoneListResponse:
        """
        获取片区列表

        Args:
            page: 页码
            page_size: 每页数量
            keyword: 关键词搜索

        Returns:
            片区列表响应
        """
        zones, total = await self.repo.get_list(page, page_size, keyword)

        items = [ZoneListItem.model_validate(zone) for zone in zones]

        return ZoneListResponse(
            total=total,
            page=page,
            page_size=page_size,
            items=items,
        )

    async def get_zone_by_code(self, code: str) -> ZoneDetailOut:
        """
        根据唯一标识获取片区详情

        Args:
            code: 片区唯一标识

        Returns:
            片区详情（含待办事项）

        Raises:
            BusinessError: 片区不存在或未启用
        """
        zone = await self.repo.get_by_code(code)

        if not zone or not zone.is_active:
            raise BusinessError(
                code="ZONE_NOT_FOUND",
                message="片区不存在或未启用",
                status_code=404,
            )

        return self._build_zone_detail(zone)

    async def get_zone_detail(self, zone_id: int) -> ZoneDetailOut:
        """
        根据 ID 获取片区详情

        Args:
            zone_id: 片区 ID

        Returns:
            片区详情（含待办事项）

        Raises:
            BusinessError: 片区不存在或未启用
        """
        zone = await self.repo.get_by_id(zone_id)

        if not zone or not zone.is_active:
            raise BusinessError(
                code="ZONE_NOT_FOUND",
                message="片区不存在或未启用",
                status_code=404,
            )

        return self._build_zone_detail(zone)

    async def create_zone(self, data: ZoneCreate) -> ZoneDetailOut:
        """
        创建片区

        Args:
            data: 创建片区请求

        Returns:
            片区详情

        Raises:
            BusinessError: 片区标识已存在
        """
        existing = await self.repo.get_by_code(data.code)
        if existing:
            raise BusinessError(
                code="ZONE_CODE_EXISTS",
                message=f"片区标识 '{data.code}' 已存在",
                status_code=409,
            )

        zone = Zone(
            code=data.code,
            name=data.name,
            address=data.address,
            temperature=data.temperature,
            humidity=data.humidity,
            planting_density=data.planting_density,
            description=data.description,
        )
        zone = await self.repo.create(zone)
        await self.db.commit()
        await self.db.refresh(zone)

        return self._build_zone_detail(zone)

    async def update_zone(self, zone_id: int, data: ZoneUpdate) -> ZoneDetailOut:
        """
        更新片区信息

        Args:
            zone_id: 片区 ID
            data: 更新请求

        Returns:
            更新后的片区详情

        Raises:
            BusinessError: 片区不存在
        """
        zone = await self.repo.get_by_id(zone_id)

        if not zone or not zone.is_active:
            raise BusinessError(
                code="ZONE_NOT_FOUND",
                message="片区不存在或未启用",
                status_code=404,
            )

        update_data = data.model_dump(exclude_none=True)
        for field, value in update_data.items():
            setattr(zone, field, value)

        zone = await self.repo.update(zone)
        await self.db.commit()
        await self.db.refresh(zone)

        return self._build_zone_detail(zone)

    # ── 待办事项 CRUD ──

    async def create_todo(self, zone_id: int, data: ZoneTodoCreate) -> ZoneTodoOut:
        """
        为片区创建待办事项

        Args:
            zone_id: 片区 ID
            data: 创建待办事项请求

        Returns:
            待办事项响应

        Raises:
            BusinessError: 片区不存在
        """
        zone = await self.repo.get_by_id(zone_id)
        if not zone or not zone.is_active:
            raise BusinessError(
                code="ZONE_NOT_FOUND",
                message="片区不存在或未启用",
                status_code=404,
            )

        todo = ZoneTodo(
            zone_id=zone_id,
            title=data.title,
            sort_order=data.sort_order,
        )
        todo = await self.todo_repo.create(todo)
        await self.db.commit()
        await self.db.refresh(todo)

        return self._build_todo_out(todo)

    async def update_todo(self, zone_id: int, todo_id: int, data: ZoneTodoUpdate) -> ZoneTodoOut:
        """
        更新待办事项

        Args:
            zone_id: 片区 ID
            todo_id: 待办事项 ID
            data: 更新请求

        Returns:
            更新后的待办事项

        Raises:
            BusinessError: 待办事项不存在或不属于该片区
        """
        todo = await self.todo_repo.get_by_id(todo_id)

        if not todo or todo.zone_id != zone_id:
            raise BusinessError(
                code="TODO_NOT_FOUND",
                message="待办事项不存在",
                status_code=404,
            )

        update_data = data.model_dump(exclude_none=True)
        for field, value in update_data.items():
            setattr(todo, field, value)

        todo = await self.todo_repo.update(todo)
        await self.db.commit()
        await self.db.refresh(todo)

        return self._build_todo_out(todo)

    async def delete_todo(self, zone_id: int, todo_id: int) -> None:
        """
        删除待办事项

        Args:
            zone_id: 片区 ID
            todo_id: 待办事项 ID

        Raises:
            BusinessError: 待办事项不存在或不属于该片区
        """
        todo = await self.todo_repo.get_by_id(todo_id)

        if not todo or todo.zone_id != zone_id:
            raise BusinessError(
                code="TODO_NOT_FOUND",
                message="待办事项不存在",
                status_code=404,
            )

        await self.todo_repo.delete(todo)
        await self.db.commit()

    async def toggle_todo(self, zone_id: int, todo_id: int) -> ZoneTodoOut:
        """
        切换待办事项完成状态

        Args:
            zone_id: 片区 ID
            todo_id: 待办事项 ID

        Returns:
            更新后的待办事项

        Raises:
            BusinessError: 待办事项不存在或不属于该片区
        """
        todo = await self.todo_repo.get_by_id(todo_id)

        if not todo or todo.zone_id != zone_id:
            raise BusinessError(
                code="TODO_NOT_FOUND",
                message="待办事项不存在",
                status_code=404,
            )

        todo.is_completed = not todo.is_completed
        todo = await self.todo_repo.update(todo)
        await self.db.commit()
        await self.db.refresh(todo)

        return self._build_todo_out(todo)

    # ── 私有方法 ──

    @staticmethod
    def _build_zone_detail(zone: Zone) -> ZoneDetailOut:
        """构造片区详情响应"""
        todos = [
            ZoneTodoOut(
                id=todo.id,
                zone_id=todo.zone_id,
                title=todo.title,
                is_completed=todo.is_completed,
                sort_order=todo.sort_order,
                created_at=int(todo.created_at.timestamp()),
                updated_at=int(todo.updated_at.timestamp()),
            )
            for todo in zone.todos
        ]

        return ZoneDetailOut(
            id=zone.id,
            code=zone.code,
            name=zone.name,
            address=zone.address,
            temperature=zone.temperature,
            humidity=zone.humidity,
            planting_density=zone.planting_density,
            description=zone.description,
            todos=todos,
            created_at=int(zone.created_at.timestamp()),
            updated_at=int(zone.updated_at.timestamp()),
        )

    @staticmethod
    def _build_todo_out(todo: ZoneTodo) -> ZoneTodoOut:
        """构造待办事项响应"""
        return ZoneTodoOut(
            id=todo.id,
            zone_id=todo.zone_id,
            title=todo.title,
            is_completed=todo.is_completed,
            sort_order=todo.sort_order,
            created_at=int(todo.created_at.timestamp()),
            updated_at=int(todo.updated_at.timestamp()),
        )
