from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.adopt import (
    AdoptMessageListResponse,
    AdoptOrderDetailResponse,
    AdoptPackageListResponse,
    AdoptQrCodeResponse,
    AdoptSharedTreeResponse,
    AdoptTreeListResponse,
    CreateAdoptOrderIn,
    CreateAdoptOrderResponse,
    EmptyDataResponse,
    TimelineListResponse,
    TreeActionIn,
    TreeActionResponse,
)
from app.services.adopt import AdoptService

router = APIRouter(prefix="/adopt", tags=["Adopt"])


@router.get("/trees", response_model=AdoptTreeListResponse)
async def get_adopt_trees(
    keyword: str | None = Query(None),
    yield_level: str | None = Query(None, alias="yieldLevel"),
    tags: list[str] | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100, alias="pageSize"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AdoptTreeListResponse:
    service = AdoptService(db)
    data = await service.get_tree_list(page, page_size, keyword, yield_level, tags)
    return AdoptTreeListResponse(data=data)


@router.get("/packages", response_model=AdoptPackageListResponse)
async def get_adopt_packages(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AdoptPackageListResponse:
    service = AdoptService(db)
    data = await service.get_package_list()
    return AdoptPackageListResponse(data=data)


@router.post("/orders", response_model=CreateAdoptOrderResponse)
async def create_adopt_order(
    payload: CreateAdoptOrderIn,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CreateAdoptOrderResponse:
    service = AdoptService(db)
    data = await service.create_order(current_user.id, payload)
    return CreateAdoptOrderResponse(data=data)


@router.get("/my", response_model=AdoptOrderDetailResponse)
async def get_my_adopt_detail(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AdoptOrderDetailResponse:
    service = AdoptService(db)
    data = await service.get_my_order_detail(current_user.id)
    return AdoptOrderDetailResponse(data=data)


@router.get("/orders/{order_id}", response_model=AdoptOrderDetailResponse)
async def get_adopt_order_detail(
    order_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AdoptOrderDetailResponse:
    service = AdoptService(db)
    data = await service.get_order_detail(current_user.id, order_id)
    return AdoptOrderDetailResponse(data=data)


@router.get("/orders/{order_id}/qrcode", response_model=AdoptQrCodeResponse)
async def get_adopt_order_qrcode(
    order_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AdoptQrCodeResponse:
    service = AdoptService(db)
    data = await service.get_order_qr_code(current_user.id, order_id)
    return AdoptQrCodeResponse(data=data)


@router.get("/orders/{order_id}/timeline", response_model=TimelineListResponse)
async def get_adopt_order_timeline(
    order_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TimelineListResponse:
    service = AdoptService(db)
    data = await service.get_timeline_by_order(current_user.id, order_id)
    return TimelineListResponse(data=data)


@router.get("/trees/{tree_id}/timeline", response_model=TimelineListResponse)
async def get_adopt_tree_timeline(
    tree_id: int,
    db: AsyncSession = Depends(get_db),
) -> TimelineListResponse:
    service = AdoptService(db)
    data = await service.get_timeline_by_tree(tree_id)
    return TimelineListResponse(data=data)


@router.post("/trees/{tree_id}/actions", response_model=TreeActionResponse)
async def post_tree_action(
    tree_id: int,
    payload: TreeActionIn,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TreeActionResponse:
    service = AdoptService(db)
    data = await service.do_tree_action(current_user.id, tree_id, payload.action)
    return TreeActionResponse(data=data)


@router.get("/messages", response_model=AdoptMessageListResponse)
async def get_adopt_messages(
    tree_id: int | None = Query(None, alias="treeId"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100, alias="pageSize"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AdoptMessageListResponse:
    service = AdoptService(db)
    data = await service.get_message_list(current_user.id, page, page_size, tree_id)
    return AdoptMessageListResponse(data=data)


@router.put("/messages/read-all", response_model=EmptyDataResponse)
async def read_all_adopt_messages(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EmptyDataResponse:
    service = AdoptService(db)
    await service.mark_all_messages_read(current_user.id)
    return EmptyDataResponse()


@router.put("/messages/{message_id}/read", response_model=EmptyDataResponse)
async def read_adopt_message(
    message_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EmptyDataResponse:
    service = AdoptService(db)
    await service.mark_message_read(current_user.id, message_id)
    return EmptyDataResponse()


@router.get("/share/{share_token}", response_model=AdoptSharedTreeResponse)
async def get_shared_adopt_tree(
    share_token: str,
    db: AsyncSession = Depends(get_db),
) -> AdoptSharedTreeResponse:
    service = AdoptService(db)
    data = await service.get_shared_tree(share_token)
    return AdoptSharedTreeResponse(data=data)
