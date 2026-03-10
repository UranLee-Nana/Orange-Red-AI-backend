"""健康检查端点。"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.db.redis import get_redis_client
from app.schemas.common import HealthCheckItem, HealthCheckOut

router = APIRouter(tags=["Health"])


@router.get(
    "/healthz",
    summary="存活探针",
    description="基础健康检查，用于 Kubernetes liveness probe",
    status_code=status.HTTP_200_OK,
)
async def healthz() -> dict[str, str]:
    """基础存活探针，始终返回 OK。"""
    return {"status": "ok"}


@router.get(
    "/readyz",
    summary="就绪探针",
    description="依赖就绪检查（DB + Redis），用于 Kubernetes readiness probe",
    status_code=status.HTTP_200_OK,
    response_model=HealthCheckOut,
)
async def readyz(db: AsyncSession = Depends(get_db)) -> HealthCheckOut:
    """就绪探针，检查数据库和 Redis 连通性。"""
    checks: dict[str, HealthCheckItem] = {}

    # 检查数据库连接
    try:
        result = await db.execute(text("SELECT 1"))
        result.scalar()
        checks["database"] = HealthCheckItem(status="ok")
    except Exception as e:
        checks["database"] = HealthCheckItem(status="error", message=str(e))

    # 检查 Redis 连接
    try:
        redis = get_redis_client()
        await redis.ping()
        checks["redis"] = HealthCheckItem(status="ok")
    except Exception as e:
        checks["redis"] = HealthCheckItem(status="error", message=str(e))

    # 如果任何检查失败，返回 503
    if any(check.status == "error" for check in checks.values()):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "unhealthy", "checks": checks},
        )

    return HealthCheckOut(status="healthy", checks=checks)
