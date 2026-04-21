import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.user import User, UserRole


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
async def admin_user(db_session: AsyncSession) -> User:
    user = User(
        phone="13900000001",
        wx_openid="admin_openid_001",
        nickname="管理员",
        role=UserRole.ADMIN,
        is_active=True,
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def farmer_user(db_session: AsyncSession) -> User:
    user = User(
        phone="13900000002",
        wx_openid="farmer_openid_002",
        nickname="农户甲",
        role=UserRole.FARMER,
        is_active=True,
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def tourist_user(db_session: AsyncSession) -> User:
    user = User(
        phone="13900000003",
        wx_openid="tourist_openid_003",
        nickname="游客乙",
        role=UserRole.TOURIST,
        is_active=True,
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def admin_client(client: AsyncClient, admin_user: User) -> AsyncClient:
    token = create_access_token(subject=str(admin_user.id))
    client.headers["Authorization"] = f"Bearer {token}"
    return client


@pytest.fixture
async def farmer_client(client: AsyncClient, farmer_user: User) -> AsyncClient:
    token = create_access_token(subject=str(farmer_user.id))
    client.headers["Authorization"] = f"Bearer {token}"
    return client


# ---------------------------------------------------------------------------
# 权限拦截测试
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_list_users_requires_admin(farmer_client: AsyncClient) -> None:
    resp = await farmer_client.get("/api/v1/admin/users")
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_require_farmer_blocks_tourist(client: AsyncClient, tourist_user: User) -> None:
    token = create_access_token(subject=str(tourist_user.id))
    client.headers["Authorization"] = f"Bearer {token}"
    resp = await client.get("/api/v1/admin/users")
    assert resp.status_code == 403


# ---------------------------------------------------------------------------
# 用户列表
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_admin_list_users_returns_page(
    admin_client: AsyncClient,
    admin_user: User,
    farmer_user: User,
    tourist_user: User,
) -> None:
    resp = await admin_client.get("/api/v1/admin/users")
    assert resp.status_code == 200
    data = resp.json()
    assert "total" in data
    assert "items" in data
    assert data["total"] >= 3
    phones = [item["phone"] for item in data["items"]]
    assert admin_user.phone in phones


@pytest.mark.asyncio
async def test_admin_list_users_filter_by_role(
    admin_client: AsyncClient,
    farmer_user: User,
    tourist_user: User,
) -> None:
    resp = await admin_client.get("/api/v1/admin/users", params={"role": "farmer"})
    assert resp.status_code == 200
    data = resp.json()
    assert all(item["role"] == "farmer" for item in data["items"])
    phones = [item["phone"] for item in data["items"]]
    assert farmer_user.phone in phones
    assert tourist_user.phone not in phones


@pytest.mark.asyncio
async def test_admin_list_users_pagination(
    admin_client: AsyncClient,
    admin_user: User,
    farmer_user: User,
    tourist_user: User,
) -> None:
    resp = await admin_client.get("/api/v1/admin/users", params={"page": 1, "page_size": 2})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) <= 2
    assert data["page"] == 1
    assert data["page_size"] == 2


# ---------------------------------------------------------------------------
# 单个用户详情
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_admin_get_user_detail(admin_client: AsyncClient, farmer_user: User) -> None:
    resp = await admin_client.get(f"/api/v1/admin/users/{farmer_user.id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == farmer_user.id
    assert data["role"] == "farmer"
    assert "is_active" in data


@pytest.mark.asyncio
async def test_admin_get_user_not_found(admin_client: AsyncClient) -> None:
    resp = await admin_client.get("/api/v1/admin/users/99999")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# 修改角色
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_admin_change_role_tourist_to_farmer(
    admin_client: AsyncClient, tourist_user: User
) -> None:
    resp = await admin_client.put(
        f"/api/v1/admin/users/{tourist_user.id}/role",
        json={"role": "farmer"},
    )
    assert resp.status_code == 200
    assert resp.json()["role"] == "farmer"


@pytest.mark.asyncio
async def test_admin_change_role_farmer_to_tourist(
    admin_client: AsyncClient, farmer_user: User
) -> None:
    resp = await admin_client.put(
        f"/api/v1/admin/users/{farmer_user.id}/role",
        json={"role": "tourist"},
    )
    assert resp.status_code == 200
    assert resp.json()["role"] == "tourist"


@pytest.mark.asyncio
async def test_admin_change_role_invalid_value(
    admin_client: AsyncClient, tourist_user: User
) -> None:
    resp = await admin_client.put(
        f"/api/v1/admin/users/{tourist_user.id}/role",
        json={"role": "superuser"},
    )
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# 启用 / 禁用
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_admin_disable_user(admin_client: AsyncClient, tourist_user: User) -> None:
    resp = await admin_client.put(
        f"/api/v1/admin/users/{tourist_user.id}/status",
        json={"is_active": False},
    )
    assert resp.status_code == 200
    assert resp.json()["is_active"] is False


@pytest.mark.asyncio
async def test_admin_enable_user(admin_client: AsyncClient, tourist_user: User) -> None:
    await admin_client.put(
        f"/api/v1/admin/users/{tourist_user.id}/status",
        json={"is_active": False},
    )
    resp = await admin_client.put(
        f"/api/v1/admin/users/{tourist_user.id}/status",
        json={"is_active": True},
    )
    assert resp.status_code == 200
    assert resp.json()["is_active"] is True
