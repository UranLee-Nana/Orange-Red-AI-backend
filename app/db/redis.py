from redis.asyncio import Redis

from app.core.config import settings

redis_client = Redis.from_url(settings.REDIS_URL, decode_responses=True)


def get_redis_client() -> Redis:
    """直接获取 Redis 客户端实例（用于非依赖注入场景）。"""
    return redis_client


async def get_redis() -> Redis:  # type: ignore[misc]
    """依赖注入用的 Redis 客户端生成器。"""
    yield redis_client
