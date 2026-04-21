from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.adopt import GridSnapshotResponse
from app.services.adopt import GridService

router = APIRouter(prefix="/grid", tags=["Grid"])


@router.get("/{grid_id}/snapshot", response_model=GridSnapshotResponse)
async def get_grid_snapshot(
    grid_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GridSnapshotResponse:
    service = GridService(db)
    data = await service.get_snapshot(grid_id)
    return GridSnapshotResponse(data=data)
