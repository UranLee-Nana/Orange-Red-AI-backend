"""智慧游园接口测试"""

import pytest
from datetime import time
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.smart_park import SmartPark
from app.models.park_favorite import ParkFavorite
from app.models.user import User


@pytest.fixture
async def test_parks(db_session: AsyncSession):
    """创建测试游园数据"""
    parks = [
        SmartPark(
            name="紫竹院公园",
            region="海淀区",
            address="北京市海淀区中关村南大街35号",
            cover_image="parks/zizhu/cover.jpg",
            open_time_start=time(6, 0, 0),
            open_time_end=time(21, 0, 0),
            description="紫竹院公园是一座以竹景为主的自然式山水园林，环境优美，适合休闲游玩。",
            route_map="parks/zizhu/route.jpg",
            is_active=True,
            sort_order=100,
        ),
        SmartPark(
            name="玉渊潭公园",
            region="海淀区",
            address="北京市海淀区西三环中路10号",
            cover_image="parks/yuyuantan/cover.jpg",
            open_time_start=time(6, 0, 0),
            open_time_end=time(20, 30, 0),
            description="玉渊潭公园以樱花闻名，每年春季吸引大量游客前来赏花。",
            route_map="parks/yuyuantan/route.jpg",
            is_active=True,
            sort_order=90,
        ),
        SmartPark(
            name="颐和园",
            region="海淀区",
            address="北京市海淀区新建宫门路19号",
            cover_image="parks/yiheyuan/cover.jpg",
            open_time_start=time(6, 30, 0),
            open_time_end=time(18, 0, 0),
            description="颐和园是中国现存规模最大、保存最完整的皇家园林，世界文化遗产。",
            route_map="parks/yiheyuan/route.jpg",
            is_active=True,
            sort_order=80,
        ),
        SmartPark(
            name="朝阳公园",
            region="朝阳区",
            address="北京市朝阳区农展南路1号",
            cover_image="parks/chaoyang/cover.jpg",
            open_time_start=time(6, 0, 0),
            open_time_end=time(22, 0, 0),
            description="朝阳公园是北京市四环以内最大的城市公园，设施完善。",
            route_map="parks/chaoyang/route.jpg",
            is_active=True,
            sort_order=70,
        ),
        SmartPark(
            name="测试禁用公园",
            region="测试区",
            address="测试地址",
            cover_image="test.jpg",
            open_time_start=time(0, 0, 0),
            open_time_end=time(23, 59, 59),
            description="这是一个禁用的测试公园",
            route_map="test_route.jpg",
            is_active=False,
            sort_order=0,
        ),
    ]

    for park in parks:
        db_session.add(park)

    await db_session.commit()

    # 刷新以获取 ID
    for park in parks:
        await db_session.refresh(park)

    return parks


@pytest.mark.asyncio
async def test_get_park_list_success(auth_client: AsyncClient, test_parks: list[SmartPark]):
    """测试获取游园列表 - 成功"""
    resp = await auth_client.get("/api/v1/smart-parks")

    assert resp.status_code == 200
    data = resp.json()

    assert data["total"] == 4  # 只返回启用的公园
    assert data["page"] == 1
    assert data["page_size"] == 20
    assert len(data["items"]) == 4

    # 验证排序（按 sort_order 降序）
    assert data["items"][0]["name"] == "紫竹院公园"
    assert data["items"][1]["name"] == "玉渊潭公园"

    # 验证字段
    first_item = data["items"][0]
    assert "id" in first_item
    assert "name" in first_item
    assert "region" in first_item
    assert "address" in first_item
    assert "cover_image" in first_item
    assert first_item["is_favorited"] is False


@pytest.mark.asyncio
async def test_get_park_list_with_pagination(auth_client: AsyncClient, test_parks: list[SmartPark]):
    """测试获取游园列表 - 分页"""
    resp = await auth_client.get("/api/v1/smart-parks?page=1&page_size=2")

    assert resp.status_code == 200
    data = resp.json()

    assert data["total"] == 4
    assert data["page"] == 1
    assert data["page_size"] == 2
    assert len(data["items"]) == 2

    # 第二页
    resp = await auth_client.get("/api/v1/smart-parks?page=2&page_size=2")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) == 2


@pytest.mark.asyncio
async def test_get_park_list_with_keyword(auth_client: AsyncClient, test_parks: list[SmartPark]):
    """测试获取游园列表 - 关键词搜索"""
    # 搜索名称
    resp = await auth_client.get("/api/v1/smart-parks?keyword=紫竹")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["name"] == "紫竹院公园"

    # 搜索地区
    resp = await auth_client.get("/api/v1/smart-parks?keyword=朝阳")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["name"] == "朝阳公园"

    # 搜索地址
    resp = await auth_client.get("/api/v1/smart-parks?keyword=中关村")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1

    # 搜索不存在的关键词
    resp = await auth_client.get("/api/v1/smart-parks?keyword=不存在的公园")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 0
    assert len(data["items"]) == 0


@pytest.mark.asyncio
async def test_get_park_list_unauthorized(client: AsyncClient, test_parks: list[SmartPark]):
    """测试获取游园列表 - 未认证"""
    resp = await client.get("/api/v1/smart-parks")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_get_park_detail_success(auth_client: AsyncClient, test_parks: list[SmartPark]):
    """测试获取游园详情 - 成功"""
    park_id = test_parks[0].id
    resp = await auth_client.get(f"/api/v1/smart-parks/{park_id}")

    assert resp.status_code == 200
    data = resp.json()

    assert data["id"] == park_id
    assert data["name"] == "紫竹院公园"
    assert data["region"] == "海淀区"
    assert data["address"] == "北京市海淀区中关村南大街35号"
    assert data["open_time"] == "06:00:00 - 21:00:00"
    assert "description" in data
    assert "route_map" in data
    assert data["is_favorited"] is False
    assert "created_at" in data
    assert "updated_at" in data


@pytest.mark.asyncio
async def test_get_park_detail_not_found(auth_client: AsyncClient):
    """测试获取游园详情 - 不存在"""
    resp = await auth_client.get("/api/v1/smart-parks/99999")
    assert resp.status_code == 404
    data = resp.json()
    assert data["error"]["code"] == "PARK_NOT_FOUND"


@pytest.mark.asyncio
async def test_get_park_detail_inactive(auth_client: AsyncClient, test_parks: list[SmartPark]):
    """测试获取游园详情 - 已禁用"""
    inactive_park = test_parks[4]  # 禁用的公园
    resp = await auth_client.get(f"/api/v1/smart-parks/{inactive_park.id}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_toggle_favorite_add(auth_client: AsyncClient, test_parks: list[SmartPark], test_user: User):
    """测试收藏游园 - 添加收藏"""
    park_id = test_parks[0].id
    resp = await auth_client.post(f"/api/v1/smart-parks/{park_id}/favorite")

    assert resp.status_code == 200
    data = resp.json()

    assert data["success"] is True
    assert data["is_favorited"] is True
    assert data["message"] == "收藏成功"


@pytest.mark.asyncio
async def test_toggle_favorite_remove(
    auth_client: AsyncClient,
    test_parks: list[SmartPark],
    test_user: User,
    db_session: AsyncSession,
):
    """测试收藏游园 - 取消收藏"""
    park_id = test_parks[0].id

    # 先添加收藏
    favorite = ParkFavorite(user_id=test_user.id, park_id=park_id)
    db_session.add(favorite)
    await db_session.commit()

    # 取消收藏
    resp = await auth_client.post(f"/api/v1/smart-parks/{park_id}/favorite")

    assert resp.status_code == 200
    data = resp.json()

    assert data["success"] is True
    assert data["is_favorited"] is False
    assert data["message"] == "取消收藏成功"


@pytest.mark.asyncio
async def test_toggle_favorite_park_not_found(auth_client: AsyncClient):
    """测试收藏游园 - 游园不存在"""
    resp = await auth_client.post("/api/v1/smart-parks/99999/favorite")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_get_my_favorites_empty(auth_client: AsyncClient, test_parks: list[SmartPark]):
    """测试获取我的收藏 - 空列表"""
    resp = await auth_client.get("/api/v1/smart-parks/favorites")

    assert resp.status_code == 200
    data = resp.json()

    assert data["total"] == 0
    assert data["page"] == 1
    assert data["page_size"] == 20
    assert len(data["items"]) == 0


@pytest.mark.asyncio
async def test_get_my_favorites_with_data(
    auth_client: AsyncClient,
    test_parks: list[SmartPark],
    test_user: User,
    db_session: AsyncSession,
):
    """测试获取我的收藏 - 有数据"""
    # 添加收藏
    favorites = [
        ParkFavorite(user_id=test_user.id, park_id=test_parks[0].id),
        ParkFavorite(user_id=test_user.id, park_id=test_parks[2].id),
    ]
    for fav in favorites:
        db_session.add(fav)
    await db_session.commit()

    resp = await auth_client.get("/api/v1/smart-parks/favorites")

    assert resp.status_code == 200
    data = resp.json()

    assert data["total"] == 2
    assert len(data["items"]) == 2

    # 验证所有收藏的游园都标记为已收藏
    for item in data["items"]:
        assert item["is_favorited"] is True

    # 验证返回的是正确的游园
    park_names = {item["name"] for item in data["items"]}
    assert "紫竹院公园" in park_names
    assert "颐和园" in park_names


@pytest.mark.asyncio
async def test_get_my_favorites_pagination(
    auth_client: AsyncClient,
    test_parks: list[SmartPark],
    test_user: User,
    db_session: AsyncSession,
):
    """测试获取我的收藏 - 分页"""
    # 添加 3 个收藏
    for i in range(3):
        fav = ParkFavorite(user_id=test_user.id, park_id=test_parks[i].id)
        db_session.add(fav)
    await db_session.commit()

    # 第一页
    resp = await auth_client.get("/api/v1/smart-parks/favorites?page=1&page_size=2")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 3
    assert len(data["items"]) == 2

    # 第二页
    resp = await auth_client.get("/api/v1/smart-parks/favorites?page=2&page_size=2")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) == 1


@pytest.mark.asyncio
async def test_park_list_shows_favorite_status(
    auth_client: AsyncClient,
    test_parks: list[SmartPark],
    test_user: User,
    db_session: AsyncSession,
):
    """测试游园列表显示收藏状态"""
    # 收藏第一个游园
    favorite = ParkFavorite(user_id=test_user.id, park_id=test_parks[0].id)
    db_session.add(favorite)
    await db_session.commit()

    resp = await auth_client.get("/api/v1/smart-parks")
    assert resp.status_code == 200
    data = resp.json()

    # 第一个游园应该显示已收藏
    assert data["items"][0]["is_favorited"] is True

    # 其他游园应该显示未收藏
    for item in data["items"][1:]:
        assert item["is_favorited"] is False
