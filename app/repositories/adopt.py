from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.adopt import AdoptGridSnapshot, AdoptMessage, AdoptOrder, AdoptTimelineEvent, AdoptTree


class AdoptTreeRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_available_list(
        self,
        page: int = 1,
        page_size: int = 20,
        keyword: str | None = None,
        yield_level: str | None = None,
        tags: list[str] | None = None,
    ) -> tuple[list[AdoptTree], int]:
        stmt = select(AdoptTree).where(AdoptTree.is_active.is_(True), AdoptTree.is_available.is_(True))

        if keyword:
            stmt = stmt.where(AdoptTree.name.like(f"%{keyword}%"))

        if yield_level == "low":
            stmt = stmt.where(AdoptTree.yield_score.between(0, 29))
        elif yield_level == "medium":
            stmt = stmt.where(AdoptTree.yield_score.between(30, 69))
        elif yield_level == "high":
            stmt = stmt.where(AdoptTree.yield_score.between(70, 100))

        if tags:
            stmt = stmt.where(or_(*[AdoptTree.tags.like(f"%{tag}%") for tag in tags]))

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total_result = await self.db.execute(count_stmt)
        total = total_result.scalar_one()

        offset = (page - 1) * page_size
        stmt = stmt.order_by(AdoptTree.sort_order.desc(), AdoptTree.created_at.desc()).offset(offset).limit(page_size)
        result = await self.db.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_id(self, tree_id: int) -> AdoptTree | None:
        stmt = (
            select(AdoptTree)
            .where(AdoptTree.id == tree_id)
            .options(
                selectinload(AdoptTree.orders),
                selectinload(AdoptTree.timeline_events),
                selectinload(AdoptTree.messages),
            )
            .execution_options(populate_existing=True)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def update(self, tree: AdoptTree) -> AdoptTree:
        await self.db.flush()
        await self.db.refresh(tree)
        return tree


class AdoptOrderRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, order: AdoptOrder) -> AdoptOrder:
        self.db.add(order)
        await self.db.flush()
        await self.db.refresh(order)
        return order

    async def get_by_order_no_for_user(self, order_no: str, user_id: int) -> AdoptOrder | None:
        stmt = (
            select(AdoptOrder)
            .where(AdoptOrder.order_no == order_no, AdoptOrder.user_id == user_id)
            .options(selectinload(AdoptOrder.tree))
            .execution_options(populate_existing=True)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_order_no(self, order_no: str) -> AdoptOrder | None:
        stmt = (
            select(AdoptOrder)
            .where(AdoptOrder.order_no == order_no)
            .options(selectinload(AdoptOrder.tree))
            .execution_options(populate_existing=True)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_latest_for_user(self, user_id: int) -> AdoptOrder | None:
        stmt = (
            select(AdoptOrder)
            .where(AdoptOrder.user_id == user_id)
            .options(selectinload(AdoptOrder.tree))
            .order_by(AdoptOrder.created_at.desc(), AdoptOrder.id.desc())
            .limit(1)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_tree_order(self, user_id: int, tree_id: int) -> AdoptOrder | None:
        stmt = (
            select(AdoptOrder)
            .where(AdoptOrder.user_id == user_id, AdoptOrder.tree_id == tree_id)
            .options(selectinload(AdoptOrder.tree))
            .order_by(AdoptOrder.created_at.desc(), AdoptOrder.id.desc())
            .limit(1)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()


class AdoptTimelineRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_tree_id(self, tree_id: int) -> list[AdoptTimelineEvent]:
        stmt = (
            select(AdoptTimelineEvent)
            .where(AdoptTimelineEvent.tree_id == tree_id, AdoptTimelineEvent.is_active.is_(True))
            .order_by(
                AdoptTimelineEvent.event_date.desc(),
                AdoptTimelineEvent.sort_order.desc(),
                AdoptTimelineEvent.created_at.desc(),
            )
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def create(self, event: AdoptTimelineEvent) -> AdoptTimelineEvent:
        self.db.add(event)
        await self.db.flush()
        await self.db.refresh(event)
        return event


class AdoptMessageRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, message: AdoptMessage) -> AdoptMessage:
        self.db.add(message)
        await self.db.flush()
        await self.db.refresh(message)
        return message

    async def get_list(
        self,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        tree_id: int | None = None,
    ) -> tuple[list[AdoptMessage], int, int]:
        filters = [AdoptMessage.user_id == user_id]

        if tree_id is not None:
            filters.append(AdoptMessage.tree_id == tree_id)

        total_stmt = select(func.count()).select_from(AdoptMessage).where(*filters)
        total_result = await self.db.execute(total_stmt)
        total = total_result.scalar_one()

        unread_stmt = select(func.count()).select_from(AdoptMessage).where(
            *filters,
            AdoptMessage.is_read.is_(False),
        )
        unread_result = await self.db.execute(unread_stmt)
        unread_count = unread_result.scalar_one()

        offset = (page - 1) * page_size
        stmt = (
            select(AdoptMessage)
            .where(*filters)
            .options(selectinload(AdoptMessage.tree))
            .order_by(AdoptMessage.created_at.desc(), AdoptMessage.id.desc())
            .offset(offset)
            .limit(page_size)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all()), total, unread_count

    async def get_by_id_for_user(self, message_id: int, user_id: int) -> AdoptMessage | None:
        stmt = (
            select(AdoptMessage)
            .where(AdoptMessage.id == message_id, AdoptMessage.user_id == user_id)
            .options(selectinload(AdoptMessage.tree))
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def update(self, message: AdoptMessage) -> AdoptMessage:
        await self.db.flush()
        await self.db.refresh(message)
        return message

    async def mark_all_read(self, user_id: int) -> None:
        stmt = update(AdoptMessage).where(AdoptMessage.user_id == user_id).values(is_read=True)
        await self.db.execute(stmt)
        await self.db.flush()


class AdoptGridSnapshotRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_grid_id(self, grid_id: int) -> AdoptGridSnapshot | None:
        stmt = select(AdoptGridSnapshot).where(
            AdoptGridSnapshot.grid_id == grid_id,
            AdoptGridSnapshot.is_active.is_(True),
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
