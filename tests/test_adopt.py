from datetime import date, datetime

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.adopt import AdoptGridSnapshot, AdoptMessage, AdoptOrder, AdoptTimelineEvent, AdoptTree
from app.services.adopt import AdoptService


@pytest.fixture
async def adopt_trees(db_session: AsyncSession) -> list[AdoptTree]:
    trees = [
        AdoptTree(
            name="A3-112号",
            display_name="化橘红",
            age_label="20年",
            estimated_yield_label="30KG",
            yield_score=65,
            status_text="监控，结果中",
            weather_tag="优质水源",
            image_url="https://example.com/tree-a3.jpg",
            tags="成年树,核心保护区",
            blockchain_hash="a1b2c3d4e5f6",
            farmer_name="王大伯",
            farmer_avatar="https://example.com/farmer-a.jpg",
            weather_location="化州",
            weather_wind="微风",
            weather_temperature=26,
            growth_stage="挂果期",
            growth_progress=75,
            power_value=0,
            grid_id=1,
            is_active=True,
            is_available=True,
            sort_order=100,
        ),
        AdoptTree(
            name="B2-045号",
            display_name="化橘红",
            age_label="8年",
            estimated_yield_label="20KG",
            yield_score=20,
            status_text="长势稳定",
            weather_tag="旅游区",
            image_url="https://example.com/tree-b2.jpg",
            tags="树苗,旅游区",
            blockchain_hash="b1b2c3d4e5f6",
            farmer_name="李大叔",
            farmer_avatar="https://example.com/farmer-b.jpg",
            weather_location="化州",
            weather_wind="东风",
            weather_temperature=24,
            growth_stage="盛花期",
            growth_progress=45,
            power_value=2,
            grid_id=2,
            is_active=True,
            is_available=True,
            sort_order=90,
        ),
        AdoptTree(
            name="C1-088号",
            display_name="化橘红",
            age_label="28年",
            estimated_yield_label="80KG",
            yield_score=85,
            status_text="丰产期",
            weather_tag="核心保护区",
            image_url="https://example.com/tree-c1.jpg",
            tags="老龄树,核心保护区",
            blockchain_hash="c1b2c3d4e5f6",
            farmer_name="陈伯",
            farmer_avatar="https://example.com/farmer-c.jpg",
            weather_location="化州",
            weather_wind="南风",
            weather_temperature=27,
            growth_stage="成熟期",
            growth_progress=95,
            power_value=8,
            grid_id=3,
            is_active=True,
            is_available=True,
            sort_order=80,
        ),
    ]
    for tree in trees:
        db_session.add(tree)
    await db_session.commit()
    for tree in trees:
        await db_session.refresh(tree)
    return trees


@pytest.fixture
async def my_adopt_order(db_session: AsyncSession, test_user, adopt_trees: list[AdoptTree]) -> AdoptOrder:
    tree = adopt_trees[0]
    tree.is_available = False
    order = AdoptOrder(
        order_no="ORD20260412001",
        user_id=test_user.id,
        tree_id=tree.id,
        package_id=2,
        package_name="进阶版",
        package_price=1680,
        status="pending_payment",
    )
    db_session.add(order)
    await db_session.commit()
    await db_session.refresh(order)
    await db_session.refresh(tree)
    return order


@pytest.fixture
async def adopt_timeline_events(db_session: AsyncSession, my_adopt_order: AdoptOrder) -> list[AdoptTimelineEvent]:
    events = [
        AdoptTimelineEvent(
            tree_id=my_adopt_order.tree_id,
            event_type="人工上传",
            tag_type="red",
            event_date=date(2024, 1, 15),
            description="王大伯进行了春季剪枝",
            image_url="https://example.com/timeline-1.jpg",
            alert_info=None,
            sort_order=10,
        ),
        AdoptTimelineEvent(
            tree_id=my_adopt_order.tree_id,
            event_type="AI 智能监测",
            tag_type="blue",
            event_date=date(2024, 1, 12),
            description="系统检测到低温预警并自动启动保温措施",
            image_url=None,
            alert_info="温度下降预测：-2℃",
            sort_order=5,
        ),
    ]
    for event in events:
        db_session.add(event)
    await db_session.commit()
    for event in events:
        await db_session.refresh(event)
    return events


@pytest.fixture
async def adopt_messages(db_session: AsyncSession, test_user, my_adopt_order: AdoptOrder) -> list[AdoptMessage]:
    messages = [
        AdoptMessage(
            user_id=test_user.id,
            tree_id=my_adopt_order.tree_id,
            tag="养护提醒",
            tag_type="orange",
            title="专属橘红树今日补水已完成",
            content="管护员已完成A3-112号认养橘红树的滴灌补水，当前土壤湿度回升至适宜区间。",
            is_read=False,
            created_at=datetime(2026, 4, 12, 9, 15, 0),
            updated_at=datetime(2026, 4, 12, 9, 15, 0),
        ),
        AdoptMessage(
            user_id=test_user.id,
            tree_id=my_adopt_order.tree_id,
            tag="生长播报",
            tag_type="green",
            title="专属橘红树进入挂果期",
            content="你的专属橘红树当前已进入挂果阶段，建议持续关注后续长势播报。",
            is_read=False,
            created_at=datetime(2026, 4, 11, 8, 0, 0),
            updated_at=datetime(2026, 4, 11, 8, 0, 0),
        ),
        AdoptMessage(
            user_id=test_user.id,
            tree_id=my_adopt_order.tree_id,
            tag="服务通知",
            tag_type="orange",
            title="认养服务档案已更新",
            content="你的专属橘红树服务档案已完成同步，可进入详情页查看。",
            is_read=True,
            created_at=datetime(2026, 4, 10, 12, 0, 0),
            updated_at=datetime(2026, 4, 10, 12, 0, 0),
        ),
    ]
    for message in messages:
        db_session.add(message)
    await db_session.commit()
    for message in messages:
        await db_session.refresh(message)
    return messages


@pytest.fixture
async def adopt_grid_snapshot(db_session: AsyncSession) -> AdoptGridSnapshot:
    snapshot = AdoptGridSnapshot(
        grid_id=1,
        soil_moisture=45,
        temperature=26,
        ai_health_score=98,
        panorama_url="https://example.com/panorama.jpg",
        is_active=True,
    )
    db_session.add(snapshot)
    await db_session.commit()
    await db_session.refresh(snapshot)
    return snapshot


@pytest.mark.asyncio
async def test_get_adopt_trees_success(auth_client: AsyncClient, adopt_trees: list[AdoptTree]) -> None:
    resp = await auth_client.get("/api/v1/adopt/trees")

    assert resp.status_code == 200
    payload = resp.json()
    assert payload["code"] == 0
    assert payload["message"] == "ok"
    assert payload["data"]["total"] == 3
    assert payload["data"]["list"][0]["name"] == "A3-112号"
    assert payload["data"]["list"][0]["estimatedYield"] == "30KG"
    assert payload["data"]["list"][0]["weatherTag"] == "优质水源"
    assert payload["data"]["list"][0]["imageUrl"] == "https://example.com/tree-a3.jpg"


@pytest.mark.asyncio
async def test_get_adopt_trees_with_filters(auth_client: AsyncClient, adopt_trees: list[AdoptTree]) -> None:
    resp = await auth_client.get("/api/v1/adopt/trees?keyword=B2-045&yieldLevel=low&tags=旅游区&page=1&pageSize=10")

    assert resp.status_code == 200
    payload = resp.json()
    assert payload["data"]["total"] == 1
    assert payload["data"]["list"][0]["name"] == "B2-045号"


@pytest.mark.asyncio
async def test_get_adopt_packages(auth_client: AsyncClient) -> None:
    resp = await auth_client.get("/api/v1/adopt/packages")

    assert resp.status_code == 200
    payload = resp.json()
    assert payload["code"] == 0
    assert len(payload["data"]["list"]) == 3
    assert payload["data"]["list"][1]["name"] == "进阶版"
    assert payload["data"]["list"][1]["tag"] == "特惠价"


@pytest.mark.asyncio
async def test_create_adopt_order_success(
    auth_client: AsyncClient,
    db_session: AsyncSession,
    adopt_trees: list[AdoptTree],
) -> None:
    tree = adopt_trees[1]

    resp = await auth_client.post(
        "/api/v1/adopt/orders",
        json={"treeId": tree.id, "packageId": 2},
    )

    assert resp.status_code == 200
    payload = resp.json()
    assert payload["code"] == 0
    assert payload["data"]["status"] == "pending_payment"
    assert payload["data"]["orderId"].startswith("ORD")
    assert set(payload["data"]["paymentInfo"].keys()) == {"timeStamp", "nonceStr", "package", "signType", "paySign"}

    await db_session.refresh(tree)
    assert tree.is_available is False

    order_result = await db_session.execute(select(AdoptOrder).where(AdoptOrder.tree_id == tree.id))
    order = order_result.scalar_one()
    assert order.package_name == "进阶版"


@pytest.mark.asyncio
async def test_create_adopt_order_tree_unavailable(auth_client: AsyncClient, my_adopt_order: AdoptOrder) -> None:
    resp = await auth_client.post(
        "/api/v1/adopt/orders",
        json={"treeId": my_adopt_order.tree_id, "packageId": 2},
    )

    assert resp.status_code == 409
    payload = resp.json()
    assert payload["error"]["code"] == "TREE_UNAVAILABLE"


@pytest.mark.asyncio
async def test_get_adopt_order_detail_and_my(
    auth_client: AsyncClient,
    my_adopt_order: AdoptOrder,
) -> None:
    resp = await auth_client.get(f"/api/v1/adopt/orders/{my_adopt_order.order_no}")

    assert resp.status_code == 200
    payload = resp.json()
    assert payload["code"] == 0
    assert payload["data"]["orderId"] == "ORD20260412001"
    assert payload["data"]["package"]["name"] == "进阶版"
    assert payload["data"]["tree"]["displayName"] == "化橘红"
    assert payload["data"]["tree"]["blockchainHash"] == "a1b2c3d4e5f6"
    assert payload["data"]["tree"]["weatherInfo"]["temperature"] == 26
    assert payload["data"]["tree"]["powerValue"] == 0

    my_resp = await auth_client.get("/api/v1/adopt/my")
    assert my_resp.status_code == 200
    assert my_resp.json()["data"]["orderId"] == "ORD20260412001"


@pytest.mark.asyncio
async def test_get_adopt_order_qrcode(
    auth_client: AsyncClient,
    my_adopt_order: AdoptOrder,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(AdoptService, "_generate_qr_code_data_url", staticmethod(lambda content: f"data:image/svg+xml;base64,stub::{content}"))

    resp = await auth_client.get(f"/api/v1/adopt/orders/{my_adopt_order.order_no}/qrcode")

    assert resp.status_code == 200
    payload = resp.json()
    assert payload["code"] == 0
    assert payload["data"]["orderId"] == my_adopt_order.order_no
    assert payload["data"]["treeId"] == my_adopt_order.tree_id
    assert payload["data"]["blockchainHash"] == "a1b2c3d4e5f6"
    assert payload["data"]["shareToken"]
    assert payload["data"]["shareUrl"].startswith("http://127.0.0.1:8000/api/v1/adopt/share/")
    assert payload["data"]["qrCodeDataUrl"].startswith("data:image/svg+xml;base64,stub::http://127.0.0.1:8000/api/v1/adopt/share/")


@pytest.mark.asyncio
async def test_get_shared_adopt_tree(
    client: AsyncClient,
    my_adopt_order: AdoptOrder,
) -> None:
    share_token = AdoptService._create_share_token(
        my_adopt_order.order_no,
        my_adopt_order.tree_id,
        "a1b2c3d4e5f6",
    )

    resp = await client.get(f"/api/v1/adopt/share/{share_token}")

    assert resp.status_code == 200
    payload = resp.json()
    assert payload["code"] == 0
    assert payload["data"]["orderId"] == my_adopt_order.order_no
    assert payload["data"]["tree"]["name"] == "A3-112号"
    assert payload["data"]["tree"]["displayName"] == "化橘红"
    assert payload["data"]["tree"]["blockchainHash"] == "a1b2c3d4e5f6"


@pytest.mark.asyncio
async def test_get_shared_adopt_tree_invalid_token(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/adopt/share/invalid-token")

    assert resp.status_code == 400
    payload = resp.json()
    assert payload["error"]["code"] == "INVALID_SHARE_TOKEN"


@pytest.mark.asyncio
async def test_get_adopt_timeline(
    auth_client: AsyncClient,
    client: AsyncClient,
    my_adopt_order: AdoptOrder,
    adopt_timeline_events: list[AdoptTimelineEvent],
) -> None:
    resp = await auth_client.get(f"/api/v1/adopt/orders/{my_adopt_order.order_no}/timeline")

    assert resp.status_code == 200
    payload = resp.json()
    assert payload["code"] == 0
    assert len(payload["data"]["list"]) == 2
    assert payload["data"]["list"][0]["type"] == "人工上传"
    assert payload["data"]["list"][1]["alertInfo"] == "温度下降预测：-2℃"
    assert payload["data"]["list"][1]["imageUrl"] is None

    tree_resp = await client.get(f"/api/v1/adopt/trees/{my_adopt_order.tree_id}/timeline")
    assert tree_resp.status_code == 200
    assert tree_resp.json()["data"]["list"][0]["date"] == "2024-01-15"


@pytest.mark.asyncio
async def test_get_adopt_order_timeline_requires_auth(
    client: AsyncClient,
    my_adopt_order: AdoptOrder,
) -> None:
    resp = await client.get(f"/api/v1/adopt/orders/{my_adopt_order.order_no}/timeline")

    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_tree_action_updates_power_and_creates_message(
    auth_client: AsyncClient,
    my_adopt_order: AdoptOrder,
) -> None:
    resp = await auth_client.post(
        f"/api/v1/adopt/trees/{my_adopt_order.tree_id}/actions",
        json={"action": "water"},
    )

    assert resp.status_code == 200
    payload = resp.json()
    assert payload["code"] == 0
    assert payload["data"]["message"] == "浇水指令已发送"
    assert payload["data"]["powerValue"] == 5

    messages_resp = await auth_client.get(f"/api/v1/adopt/messages?treeId={my_adopt_order.tree_id}")
    assert messages_resp.status_code == 200
    messages_payload = messages_resp.json()
    assert messages_payload["data"]["total"] == 1
    assert messages_payload["data"]["unreadCount"] == 1
    assert messages_payload["data"]["list"][0]["title"] == "专属橘红树远程浇水已执行"


@pytest.mark.asyncio
async def test_get_messages_and_mark_read(
    auth_client: AsyncClient,
    my_adopt_order: AdoptOrder,
    adopt_messages: list[AdoptMessage],
) -> None:
    resp = await auth_client.get(f"/api/v1/adopt/messages?treeId={my_adopt_order.tree_id}&page=1&pageSize=20")

    assert resp.status_code == 200
    payload = resp.json()
    assert payload["code"] == 0
    assert payload["data"]["total"] == 3
    assert payload["data"]["unreadCount"] == 2
    assert payload["data"]["list"][0]["treeName"] == "A3-112号橘红树"
    assert payload["data"]["list"][0]["time"] == "2026-04-12 09:15:00"
    assert payload["data"]["list"][0]["read"] is False

    read_resp = await auth_client.put(f"/api/v1/adopt/messages/{adopt_messages[0].id}/read")
    assert read_resp.status_code == 200
    assert read_resp.json() == {"code": 0, "message": "ok", "data": None}

    after_read = await auth_client.get(f"/api/v1/adopt/messages?treeId={my_adopt_order.tree_id}")
    assert after_read.json()["data"]["unreadCount"] == 1

    read_all_resp = await auth_client.put("/api/v1/adopt/messages/read-all")
    assert read_all_resp.status_code == 200
    assert read_all_resp.json() == {"code": 0, "message": "ok", "data": None}

    final_resp = await auth_client.get(f"/api/v1/adopt/messages?treeId={my_adopt_order.tree_id}")
    assert final_resp.json()["data"]["unreadCount"] == 0


@pytest.mark.asyncio
async def test_get_grid_snapshot(auth_client: AsyncClient, adopt_grid_snapshot: AdoptGridSnapshot) -> None:
    resp = await auth_client.get("/api/v1/grid/1/snapshot")

    assert resp.status_code == 200
    payload = resp.json()
    assert payload == {
        "code": 0,
        "message": "ok",
        "data": {
            "soilMoisture": 45,
            "temperature": 26,
            "aiHealthScore": 98,
            "panoramaUrl": "https://example.com/panorama.jpg",
        },
    }
