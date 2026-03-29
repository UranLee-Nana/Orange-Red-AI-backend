import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_current_user_returns_role(auth_client: AsyncClient) -> None:
    resp = await auth_client.get("/api/v1/users/me")

    assert resp.status_code == 200
    data = resp.json()
    assert data["phone"] == "13800138000"
    assert data["role"] == "tourist"


@pytest.mark.asyncio
async def test_update_profile_nickname(auth_client: AsyncClient) -> None:
    """测试更新昵称"""
    resp = await auth_client.put("/api/v1/users/me", json={"nickname": "小跃"})

    assert resp.status_code == 200
    data = resp.json()
    assert data["nickname"] == "小跃"

    # 验证 GET /me 也能拿到更新后的值
    me = (await auth_client.get("/api/v1/users/me")).json()
    assert me["nickname"] == "小跃"


@pytest.mark.asyncio
async def test_update_profile_avatar(auth_client: AsyncClient) -> None:
    """测试更新头像"""
    avatar = "https://oss.example.com/avatars/test.jpg"
    resp = await auth_client.put("/api/v1/users/me", json={"avatar_url": avatar})

    assert resp.status_code == 200
    assert resp.json()["avatar_url"] == avatar


@pytest.mark.asyncio
async def test_update_profile_partial(auth_client: AsyncClient) -> None:
    """测试只传部分字段，不会覆盖其他字段"""
    # 先设置昵称和头像
    await auth_client.put("/api/v1/users/me", json={
        "nickname": "小跃",
        "avatar_url": "https://oss.example.com/a.jpg"
    })

    # 只更新昵称
    resp = await auth_client.put("/api/v1/users/me", json={"nickname": "新昵称"})
    data = resp.json()
    assert data["nickname"] == "新昵称"
    assert data["avatar_url"] == "https://oss.example.com/a.jpg"
