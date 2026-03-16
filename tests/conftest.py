import os
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool, NullPool

from app.main import app
from app.api.deps import get_db, get_redis
from app.core.security import create_access_token
from redis.asyncio import Redis


# 测试数据库配置（优先使用 MySQL，fallback 到 SQLite）
TEST_DB_TYPE = os.getenv("TEST_DB_TYPE", "mysql")  # 默认使用 mysql

if TEST_DB_TYPE == "mysql":
    # MySQL 测试数据库
    TEST_DATABASE_URL = os.getenv(
        "TEST_DATABASE_URL",
        "mysql+aiomysql://root:123456@localhost:3306/orange_red_bot_test"
    )
    TEST_POOL_CLASS = NullPool
else:
    # SQLite 内存数据库（快速测试）
    TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"
    TEST_POOL_CLASS = StaticPool


@pytest.fixture(scope="session")
def event_loop():
    """创建事件循环"""
    import asyncio
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
async def db_session() -> AsyncSession:  # type: ignore[misc]
    """创建测试数据库会话"""
    # 导入所有模型以确保表结构被注册
    from app.models.base import Base
    from app.models.user import User  # noqa: F401
    from app.models.smart_park import SmartPark  # noqa: F401
    from app.models.park_favorite import ParkFavorite  # noqa: F401
    from app.models.ai_session import AISession, AIMessage  # noqa: F401
    from app.models.article import Article, ArticleLike, ArticleFavorite, ArticleComment  # noqa: F401

    # 根据数据库类型配置连接参数
    connect_args = {}
    if TEST_DB_TYPE == "sqlite":
        connect_args = {"check_same_thread": False}

    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args=connect_args,
        poolclass=TEST_POOL_CLASS,
        echo=False,
    )

    # 创建所有表
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # 创建会话
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        yield session
        await session.rollback()

    # 清理所有表
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest.fixture
async def redis_client() -> Redis:  # type: ignore[misc]
    """创建测试 Redis 客户端"""
    redis = Redis.from_url(
        "redis://localhost:6379/1",  # 使用 db=1 作为测试数据库
        decode_responses=True,
        encoding="utf-8",
    )

    # 清空测试数据库
    await redis.flushdb()

    yield redis

    # 清理
    await redis.flushdb()
    await redis.aclose()


@pytest.fixture
async def client(db_session: AsyncSession, redis_client: Redis) -> AsyncClient:  # type: ignore[misc]
    """创建测试客户端"""

    async def override_get_db():
        yield db_session

    async def override_get_redis():
        yield redis_client

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_redis] = override_get_redis

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
async def test_user(db_session: AsyncSession):
    """创建测试用户"""
    from app.models.user import User

    user = User(
        phone="13800138000",
        wx_openid="test_openid_123",
        nickname="测试用户",
        avatar_url="https://example.com/avatar.jpg",
        is_active=True,
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def auth_token(test_user):
    """生成测试用户的认证 token"""
    return create_access_token(subject=str(test_user.id))


@pytest.fixture
async def auth_client(client: AsyncClient, test_user, auth_token: str) -> AsyncClient:
    """创建带认证的测试客户端"""
    client.headers["Authorization"] = f"Bearer {auth_token}"
    return client


@pytest.fixture
async def test_user_token(test_user) -> str:
    """生成测试用户的 token"""
    return create_access_token(subject=str(test_user.id))


@pytest.fixture
async def test_user_id(test_user) -> int:
    """获取测试用户的 ID"""
    return test_user.id


@pytest.fixture
async def db(db_session: AsyncSession) -> AsyncSession:
    """数据库会话别名（简化测试代码）"""
    return db_session
