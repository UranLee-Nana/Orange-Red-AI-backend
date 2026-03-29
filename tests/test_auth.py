import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole
import app.services.auth as auth_service_module


@pytest.mark.asyncio
async def test_wx_login_returns_tourist_role_for_new_user(
    client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_code2session(_self: auth_service_module.AuthService, code: str) -> dict[str, str]:
        return {"openid": "wx_openid_new_role", "session_key": "wx_session_key_new_role"}

    def fake_decrypt_wx_data(session_key: str, encrypted_data: str, iv: str) -> dict[str, str]:
        return {"purePhoneNumber": "13900000001"}

    monkeypatch.setattr(auth_service_module.AuthService, "_code2session", fake_code2session)
    monkeypatch.setattr(auth_service_module, "decrypt_wx_data", fake_decrypt_wx_data)

    resp = await client.post(
        "/api/v1/auth/login",
        json={
            "code": "mock-code",
            "encrypted_data": "mock-encrypted-data",
            "iv": "mock-iv",
            "nickname": "新旅客",
            "avatar_url": "https://example.com/new-tourist.jpg",
        },
    )

    assert resp.status_code == 200
    data = resp.json()
    assert data["is_new_user"] is True
    assert data["role"] == "tourist"
    assert data["token_type"] == "bearer"
    assert data["access_token"]

    result = await db_session.execute(select(User).where(User.phone == "13900000001"))
    user = result.scalar_one()
    assert user.role == UserRole.TOURIST


@pytest.mark.asyncio
async def test_wx_login_preserves_existing_user_role(
    client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = User(
        phone="13900000002",
        wx_openid="wx_openid_existing_role",
        nickname="农户测试",
        avatar_url="https://example.com/farmer.jpg",
        role=UserRole.FARMER,
        is_active=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    async def fake_code2session(_self: auth_service_module.AuthService, code: str) -> dict[str, str]:
        return {"openid": "wx_openid_updated_role", "session_key": "wx_session_key_updated_role"}

    def fake_decrypt_wx_data(session_key: str, encrypted_data: str, iv: str) -> dict[str, str]:
        return {"purePhoneNumber": "13900000002"}

    monkeypatch.setattr(auth_service_module.AuthService, "_code2session", fake_code2session)
    monkeypatch.setattr(auth_service_module, "decrypt_wx_data", fake_decrypt_wx_data)

    resp = await client.post(
        "/api/v1/auth/login",
        json={
            "code": "mock-code-existing",
            "encrypted_data": "mock-encrypted-data-existing",
            "iv": "mock-iv-existing",
        },
    )

    assert resp.status_code == 200
    data = resp.json()
    assert data["is_new_user"] is False
    assert data["role"] == "farmer"

    await db_session.refresh(user)
    assert user.wx_openid == "wx_openid_updated_role"
