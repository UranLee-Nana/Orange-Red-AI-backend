"""片区管理接口测试"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.zone import Zone, ZoneTodo


@pytest.fixture
async def test_zones(db_session: AsyncSession):
    """创建测试片区数据"""
    zones = [
        Zone(
            code="zone-a1",
            name="A1 片区",
            address="果园基地东区 A1",
            temperature=26.5,
            humidity=65.0,
            planting_density=120.0,
            description="A1 片区位于果园东侧，主要种植脐橙。",
            is_active=True,
            sort_order=100,
        ),
        Zone(
            code="zone-b2",
            name="B2 片区",
            address="果园基地西区 B2",
            temperature=24.0,
            humidity=70.0,
            planting_density=100.0,
            description="B2 片区位于果园西侧，主要种植蜜桔。",
            is_active=True,
            sort_order=90,
        ),
        Zone(
            code="zone-c3",
            name="C3 片区",
            address="果园基地南区 C3",
            temperature=28.0,
            humidity=60.0,
            planting_density=110.0,
            description="C3 片区位于果园南侧，主要种植柚子。",
            is_active=True,
            sort_order=80,
        ),
        Zone(
            code="zone-disabled",
            name="已禁用片区",
            address="测试地址",
            temperature=0.0,
            humidity=0.0,
            planting_density=0.0,
            description="这是一个禁用的测试片区",
            is_active=False,
            sort_order=0,
        ),
    ]

    for zone in zones:
        db_session.add(zone)

    await db_session.commit()

    for zone in zones:
        await db_session.refresh(zone)

    return zones


@pytest.fixture
async def test_todos(db_session: AsyncSession, test_zones: list[Zone]):
    """创建测试待办事项数据"""
    zone_a = test_zones[0]
    zone_b = test_zones[1]

    todos = [
        ZoneTodo(zone_id=zone_a.id, title="今日浇水", is_completed=True, sort_order=10),
        ZoneTodo(zone_id=zone_a.id, title="施肥", is_completed=False, sort_order=5),
        ZoneTodo(zone_id=zone_a.id, title="除草", is_completed=False, sort_order=0),
        ZoneTodo(zone_id=zone_b.id, title="修剪枝叶", is_completed=False, sort_order=10),
        ZoneTodo(zone_id=zone_b.id, title="喷洒农药", is_completed=True, sort_order=5),
    ]

    for todo in todos:
        db_session.add(todo)

    await db_session.commit()

    for todo in todos:
        await db_session.refresh(todo)

    return todos


# ── 片区列表测试 ──


@pytest.mark.asyncio
async def test_get_zone_list_success(auth_client: AsyncClient, test_zones: list[Zone]):
    """测试获取片区列表 - 成功"""
    resp = await auth_client.get("/api/v1/zones")

    assert resp.status_code == 200
    data = resp.json()

    assert data["total"] == 3  # 只返回启用的片区
    assert data["page"] == 1
    assert data["page_size"] == 20
    assert len(data["items"]) == 3

    # 验证排序（按 sort_order 降序）
    assert data["items"][0]["name"] == "A1 片区"
    assert data["items"][1]["name"] == "B2 片区"
    assert data["items"][2]["name"] == "C3 片区"

    # 验证字段
    first_item = data["items"][0]
    assert "id" in first_item
    assert "code" in first_item
    assert "name" in first_item
    assert "address" in first_item
    assert "temperature" in first_item
    assert "humidity" in first_item
    assert "planting_density" in first_item


@pytest.mark.asyncio
async def test_get_zone_list_with_pagination(auth_client: AsyncClient, test_zones: list[Zone]):
    """测试获取片区列表 - 分页"""
    resp = await auth_client.get("/api/v1/zones?page=1&page_size=2")

    assert resp.status_code == 200
    data = resp.json()

    assert data["total"] == 3
    assert data["page"] == 1
    assert data["page_size"] == 2
    assert len(data["items"]) == 2

    # 第二页
    resp = await auth_client.get("/api/v1/zones?page=2&page_size=2")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) == 1


@pytest.mark.asyncio
async def test_get_zone_list_with_keyword(auth_client: AsyncClient, test_zones: list[Zone]):
    """测试获取片区列表 - 关键词搜索"""
    # 搜索名称
    resp = await auth_client.get("/api/v1/zones?keyword=A1")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["name"] == "A1 片区"

    # 搜索地址
    resp = await auth_client.get("/api/v1/zones?keyword=西区")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["name"] == "B2 片区"

    # 搜索不存在的关键词
    resp = await auth_client.get("/api/v1/zones?keyword=不存在的片区")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 0
    assert len(data["items"]) == 0


@pytest.mark.asyncio
async def test_get_zone_list_unauthorized(client: AsyncClient, test_zones: list[Zone]):
    """测试获取片区列表 - 未认证"""
    resp = await client.get("/api/v1/zones")
    assert resp.status_code == 401


# ── 片区详情测试 ──


@pytest.mark.asyncio
async def test_get_zone_detail_by_id(auth_client: AsyncClient, test_zones: list[Zone], test_todos: list[ZoneTodo]):
    """测试获取片区详情（通过 ID） - 成功，含待办事项"""
    zone_id = test_zones[0].id
    resp = await auth_client.get(f"/api/v1/zones/{zone_id}")

    assert resp.status_code == 200
    data = resp.json()

    assert data["id"] == zone_id
    assert data["code"] == "zone-a1"
    assert data["name"] == "A1 片区"
    assert data["address"] == "果园基地东区 A1"
    assert data["temperature"] == 26.5
    assert data["humidity"] == 65.0
    assert data["planting_density"] == 120.0
    assert "description" in data
    assert "created_at" in data
    assert "updated_at" in data

    # 验证待办事项
    assert len(data["todos"]) == 3
    # 按 sort_order 降序排列（selectin 加载，排序由 relationship 决定）
    todo_titles = [t["title"] for t in data["todos"]]
    assert "今日浇水" in todo_titles
    assert "施肥" in todo_titles
    assert "除草" in todo_titles


@pytest.mark.asyncio
async def test_get_zone_detail_by_code(auth_client: AsyncClient, test_zones: list[Zone], test_todos: list[ZoneTodo]):
    """测试根据唯一标识获取片区详情"""
    resp = await auth_client.get("/api/v1/zones/code/zone-a1")

    assert resp.status_code == 200
    data = resp.json()

    assert data["code"] == "zone-a1"
    assert data["name"] == "A1 片区"
    assert len(data["todos"]) == 3


@pytest.mark.asyncio
async def test_get_zone_detail_not_found(auth_client: AsyncClient):
    """测试获取片区详情 - 不存在"""
    resp = await auth_client.get("/api/v1/zones/99999")
    assert resp.status_code == 404
    data = resp.json()
    assert data["error"]["code"] == "ZONE_NOT_FOUND"


@pytest.mark.asyncio
async def test_get_zone_detail_by_code_not_found(auth_client: AsyncClient):
    """测试根据唯一标识获取片区详情 - 不存在"""
    resp = await auth_client.get("/api/v1/zones/code/nonexistent")
    assert resp.status_code == 404
    data = resp.json()
    assert data["error"]["code"] == "ZONE_NOT_FOUND"


@pytest.mark.asyncio
async def test_get_zone_detail_inactive(auth_client: AsyncClient, test_zones: list[Zone]):
    """测试获取片区详情 - 已禁用"""
    inactive_zone = test_zones[3]
    resp = await auth_client.get(f"/api/v1/zones/{inactive_zone.id}")
    assert resp.status_code == 404


# ── 创建片区测试 ──


@pytest.mark.asyncio
async def test_create_zone_success(auth_client: AsyncClient):
    """测试创建片区 - 成功"""
    payload = {
        "code": "zone-new",
        "name": "新片区",
        "address": "果园基地北区",
        "temperature": 25.0,
        "humidity": 68.0,
        "planting_density": 115.0,
        "description": "新开辟的果园片区",
    }

    resp = await auth_client.post("/api/v1/zones", json=payload)

    assert resp.status_code == 201
    data = resp.json()

    assert data["code"] == "zone-new"
    assert data["name"] == "新片区"
    assert data["address"] == "果园基地北区"
    assert data["temperature"] == 25.0
    assert data["humidity"] == 68.0
    assert data["planting_density"] == 115.0
    assert data["todos"] == []


@pytest.mark.asyncio
async def test_create_zone_duplicate_code(auth_client: AsyncClient, test_zones: list[Zone]):
    """测试创建片区 - 标识重复"""
    payload = {
        "code": "zone-a1",  # 已存在
        "name": "重复片区",
        "address": "测试地址",
    }

    resp = await auth_client.post("/api/v1/zones", json=payload)

    assert resp.status_code == 409
    data = resp.json()
    assert data["error"]["code"] == "ZONE_CODE_EXISTS"


# ── 更新片区测试 ──


@pytest.mark.asyncio
async def test_update_zone_success(auth_client: AsyncClient, test_zones: list[Zone]):
    """测试更新片区 - 成功"""
    zone_id = test_zones[0].id
    payload = {
        "temperature": 30.0,
        "humidity": 75.0,
        "name": "A1 片区（已更新）",
    }

    resp = await auth_client.patch(f"/api/v1/zones/{zone_id}", json=payload)

    assert resp.status_code == 200
    data = resp.json()

    assert data["temperature"] == 30.0
    assert data["humidity"] == 75.0
    assert data["name"] == "A1 片区（已更新）"
    # 未更新的字段应保持不变
    assert data["address"] == "果园基地东区 A1"


@pytest.mark.asyncio
async def test_update_zone_not_found(auth_client: AsyncClient):
    """测试更新片区 - 不存在"""
    payload = {"name": "不存在"}
    resp = await auth_client.patch("/api/v1/zones/99999", json=payload)
    assert resp.status_code == 404


# ── 待办事项 CRUD 测试 ──


@pytest.mark.asyncio
async def test_create_todo_success(auth_client: AsyncClient, test_zones: list[Zone]):
    """测试创建待办事项 - 成功"""
    zone_id = test_zones[0].id
    payload = {"title": "检查灌溉系统", "sort_order": 20}

    resp = await auth_client.post(f"/api/v1/zones/{zone_id}/todos", json=payload)

    assert resp.status_code == 201
    data = resp.json()

    assert data["zone_id"] == zone_id
    assert data["title"] == "检查灌溉系统"
    assert data["is_completed"] is False
    assert data["sort_order"] == 20


@pytest.mark.asyncio
async def test_create_todo_zone_not_found(auth_client: AsyncClient):
    """测试创建待办事项 - 片区不存在"""
    payload = {"title": "测试"}
    resp = await auth_client.post("/api/v1/zones/99999/todos", json=payload)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_update_todo_success(auth_client: AsyncClient, test_zones: list[Zone], test_todos: list[ZoneTodo]):
    """测试更新待办事项 - 成功"""
    zone_id = test_zones[0].id
    todo_id = test_todos[1].id  # "施肥" 待办事项
    payload = {"title": "施有机肥", "is_completed": True}

    resp = await auth_client.patch(f"/api/v1/zones/{zone_id}/todos/{todo_id}", json=payload)

    assert resp.status_code == 200
    data = resp.json()

    assert data["title"] == "施有机肥"
    assert data["is_completed"] is True


@pytest.mark.asyncio
async def test_update_todo_not_found(auth_client: AsyncClient, test_zones: list[Zone]):
    """测试更新待办事项 - 不存在"""
    zone_id = test_zones[0].id
    payload = {"title": "不存在"}
    resp = await auth_client.patch(f"/api/v1/zones/{zone_id}/todos/99999", json=payload)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_update_todo_wrong_zone(auth_client: AsyncClient, test_zones: list[Zone], test_todos: list[ZoneTodo]):
    """测试更新待办事项 - 待办不属于该片区"""
    zone_b_id = test_zones[1].id
    todo_a_id = test_todos[0].id  # 属于 zone_a 的待办
    payload = {"title": "跨片区操作"}

    resp = await auth_client.patch(f"/api/v1/zones/{zone_b_id}/todos/{todo_a_id}", json=payload)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_toggle_todo_success(auth_client: AsyncClient, test_zones: list[Zone], test_todos: list[ZoneTodo]):
    """测试切换待办事项状态 - 成功"""
    zone_id = test_zones[0].id
    todo_id = test_todos[1].id  # "施肥"，is_completed=False

    # 切换为完成
    resp = await auth_client.post(f"/api/v1/zones/{zone_id}/todos/{todo_id}/toggle")
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_completed"] is True

    # 再次切换为未完成
    resp = await auth_client.post(f"/api/v1/zones/{zone_id}/todos/{todo_id}/toggle")
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_completed"] is False


@pytest.mark.asyncio
async def test_toggle_todo_not_found(auth_client: AsyncClient, test_zones: list[Zone]):
    """测试切换待办事项状态 - 不存在"""
    zone_id = test_zones[0].id
    resp = await auth_client.post(f"/api/v1/zones/{zone_id}/todos/99999/toggle")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_todo_success(auth_client: AsyncClient, test_zones: list[Zone], test_todos: list[ZoneTodo]):
    """测试删除待办事项 - 成功"""
    zone_id = test_zones[0].id
    todo_id = test_todos[2].id  # "除草"

    resp = await auth_client.delete(f"/api/v1/zones/{zone_id}/todos/{todo_id}")
    assert resp.status_code == 204

    # 验证片区详情中不再包含该待办
    resp = await auth_client.get(f"/api/v1/zones/{zone_id}")
    data = resp.json()
    todo_ids = [t["id"] for t in data["todos"]]
    assert todo_id not in todo_ids


@pytest.mark.asyncio
async def test_delete_todo_not_found(auth_client: AsyncClient, test_zones: list[Zone]):
    """测试删除待办事项 - 不存在"""
    zone_id = test_zones[0].id
    resp = await auth_client.delete(f"/api/v1/zones/{zone_id}/todos/99999")
    assert resp.status_code == 404


# ── 片区独立待办事项测试 ──


@pytest.mark.asyncio
async def test_zones_have_independent_todos(
    auth_client: AsyncClient, test_zones: list[Zone], test_todos: list[ZoneTodo]
):
    """测试不同片区的待办事项相互独立"""
    zone_a_id = test_zones[0].id
    zone_b_id = test_zones[1].id

    # 获取 A1 片区详情
    resp_a = await auth_client.get(f"/api/v1/zones/{zone_a_id}")
    data_a = resp_a.json()

    # 获取 B2 片区详情
    resp_b = await auth_client.get(f"/api/v1/zones/{zone_b_id}")
    data_b = resp_b.json()

    # A1 片区有 3 个待办
    assert len(data_a["todos"]) == 3
    a_titles = {t["title"] for t in data_a["todos"]}
    assert "今日浇水" in a_titles
    assert "施肥" in a_titles
    assert "除草" in a_titles

    # B2 片区有 2 个待办
    assert len(data_b["todos"]) == 2
    b_titles = {t["title"] for t in data_b["todos"]}
    assert "修剪枝叶" in b_titles
    assert "喷洒农药" in b_titles

    # 两个片区待办完全不同
    assert a_titles.isdisjoint(b_titles)
