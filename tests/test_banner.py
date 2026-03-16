import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.banner import Banner


@pytest.fixture
async def test_banners(db_session: AsyncSession):
    banners = [
        Banner(
            title="首页轮播图 1",
            image_url="https://example.com/home-1.jpg",
            link="/pages/home/detail/1",
            position="home",
            is_active=True,
            sort_order=100,
        ),
        Banner(
            title="首页轮播图 2",
            image_url="https://example.com/home-2.jpg",
            link="/pages/home/detail/2",
            position="home",
            is_active=True,
            sort_order=90,
        ),
        Banner(
            title="首页轮播图 3",
            image_url="https://example.com/home-3.jpg",
            link="/pages/home/detail/3",
            position="home",
            is_active=False,
            sort_order=80,
        ),
        Banner(
            title="市场轮播图 1",
            image_url="https://example.com/market-1.jpg",
            link="/pages/market/detail/1",
            position="market",
            is_active=True,
            sort_order=95,
        ),
        Banner(
            title="市场轮播图 2",
            image_url="https://example.com/market-2.jpg",
            link=None,
            position="market",
            is_active=True,
            sort_order=85,
        ),
        Banner(
            title="市场轮播图 3",
            image_url="https://example.com/market-3.jpg",
            link="/pages/market/detail/3",
            position="market",
            is_active=False,
            sort_order=75,
        ),
    ]

    for banner in banners:
        db_session.add(banner)

    await db_session.commit()

    for banner in banners:
        await db_session.refresh(banner)

    return banners


@pytest.mark.asyncio
async def test_get_home_banners_success(client: AsyncClient, test_banners: list[Banner]):
    resp = await client.get("/api/v1/banners/home")

    assert resp.status_code == 200
    data = resp.json()

    assert len(data["items"]) == 2
    assert data["items"][0]["title"] == "首页轮播图 1"
    assert data["items"][1]["title"] == "首页轮播图 2"
    assert data["items"][0]["image_url"] == "https://example.com/home-1.jpg"
    assert data["items"][0]["link"] == "/pages/home/detail/1"


@pytest.mark.asyncio
async def test_get_market_banners_success(client: AsyncClient, test_banners: list[Banner]):
    resp = await client.get("/api/v1/banners/market")

    assert resp.status_code == 200
    data = resp.json()

    assert len(data["items"]) == 2
    assert data["items"][0]["title"] == "市场轮播图 1"
    assert data["items"][1]["title"] == "市场轮播图 2"
    assert data["items"][1]["link"] is None


@pytest.mark.asyncio
async def test_get_banners_without_auth(client: AsyncClient, test_banners: list[Banner]):
    home_resp = await client.get("/api/v1/banners/home")
    market_resp = await client.get("/api/v1/banners/market")

    assert home_resp.status_code == 200
    assert market_resp.status_code == 200


@pytest.mark.asyncio
async def test_get_banners_empty(client: AsyncClient):
    resp = await client.get("/api/v1/banners/home")

    assert resp.status_code == 200
    assert resp.json() == {"items": []}
