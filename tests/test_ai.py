"""AI 对话接口测试"""

import pytest
from httpx import AsyncClient
from unittest.mock import AsyncMock, patch

from app.models.user import User


@pytest.fixture
def mock_kimi_response():
    """Mock Kimi API 响应"""
    return "这是 AI 的回复内容"


@pytest.mark.asyncio
async def test_create_session_success(auth_client: AsyncClient, test_user: User):
    """测试创建会话 - 成功"""
    resp = await auth_client.post("/api/v1/ai/sessions")

    assert resp.status_code == 200
    data = resp.json()

    assert "session_id" in data
    assert len(data["session_id"]) == 36  # UUID 格式


@pytest.mark.asyncio
async def test_create_session_unauthorized(client: AsyncClient):
    """测试创建会话 - 未认证"""
    resp = await client.post("/api/v1/ai/sessions")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_get_sessions_empty(auth_client: AsyncClient):
    """测试获取会话列表 - 空列表"""
    resp = await auth_client.get("/api/v1/ai/sessions")

    assert resp.status_code == 200
    data = resp.json()

    assert data["total"] == 0
    assert data["page"] == 1
    assert data["page_size"] == 20
    assert len(data["items"]) == 0


@pytest.mark.asyncio
async def test_get_sessions_with_data(auth_client: AsyncClient):
    """测试获取会话列表 - 有数据"""
    # 创建两个会话
    resp1 = await auth_client.post("/api/v1/ai/sessions")
    assert resp1.status_code == 200

    resp2 = await auth_client.post("/api/v1/ai/sessions")
    assert resp2.status_code == 200

    # 获取会话列表
    resp = await auth_client.get("/api/v1/ai/sessions")
    assert resp.status_code == 200
    data = resp.json()

    assert data["total"] == 2
    assert len(data["items"]) == 2

    # 验证字段
    first_item = data["items"][0]
    assert "session_id" in first_item
    assert "title" in first_item
    assert "created_at" in first_item
    assert "updated_at" in first_item
    assert "message_count" in first_item
    assert first_item["message_count"] == 0


@pytest.mark.asyncio
async def test_get_sessions_pagination(auth_client: AsyncClient):
    """测试获取会话列表 - 分页"""
    # 创建 3 个会话
    for _ in range(3):
        await auth_client.post("/api/v1/ai/sessions")

    # 第一页
    resp = await auth_client.get("/api/v1/ai/sessions?page=1&page_size=2")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 3
    assert len(data["items"]) == 2

    # 第二页
    resp = await auth_client.get("/api/v1/ai/sessions?page=2&page_size=2")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) == 1


@pytest.mark.asyncio
async def test_get_session_detail_success(auth_client: AsyncClient):
    """测试获取会话详情 - 成功"""
    # 创建会话
    resp = await auth_client.post("/api/v1/ai/sessions")
    session_id = resp.json()["session_id"]

    # 获取详情
    resp = await auth_client.get(f"/api/v1/ai/sessions/{session_id}")
    assert resp.status_code == 200
    data = resp.json()

    assert data["session_id"] == session_id
    assert data["title"] == "新对话"
    assert "created_at" in data
    assert "updated_at" in data
    assert data["message_count"] == 0
    assert data["messages"] == []


@pytest.mark.asyncio
async def test_get_session_detail_not_found(auth_client: AsyncClient):
    """测试获取会话详情 - 不存在"""
    resp = await auth_client.get("/api/v1/ai/sessions/non-existent-id")
    assert resp.status_code == 404


@pytest.mark.asyncio
@patch("app.utils.kimi_client.kimi_client.chat_completion")
async def test_chat_success(mock_chat: AsyncMock, auth_client: AsyncClient, mock_kimi_response: str):
    """测试发送消息 - 成功"""
    mock_chat.side_effect = ["检测到当前问题可能与智慧游园功能咨询有关。", mock_kimi_response]

    # 创建会话
    resp = await auth_client.post("/api/v1/ai/sessions")
    session_id = resp.json()["session_id"]

    # 发送消息
    resp = await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"message": "你好，请介绍一下智慧游园"}
    )

    assert resp.status_code == 200
    data = resp.json()

    assert data["session_id"] == session_id
    assert data["user_message"] == "你好，请介绍一下智慧游园"
    assert data["status"] == "needs_confirmation"
    assert data["required_fields"] == ["age", "ext"]
    assert data["optional_fields"] == ["image"]
    assert data["ai_response"].startswith("检测到当前问题可能与智慧游园功能咨询有关。")
    assert mock_chat.call_count == 1

    resp = await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"age": 8, "ext": "想了解亲子游园项目"}
    )

    assert resp.status_code == 200
    data = resp.json()

    assert data["session_id"] == session_id
    assert data["user_message"] == "age: 8\next: 想了解亲子游园项目"
    assert data["ai_response"] == mock_kimi_response
    assert data["status"] == "completed"
    assert data["required_fields"] == []
    assert data["optional_fields"] == []
    assert mock_chat.call_count == 2


@pytest.mark.asyncio
@patch("app.utils.kimi_client.kimi_client.chat_completion")
async def test_chat_social_message_does_not_need_confirmation(
    mock_chat: AsyncMock,
    auth_client: AsyncClient,
):
    """测试夸奖类消息不会触发补充信息"""
    mock_chat.return_value = "谢谢夸奖，有需要随时喊我。"

    resp = await auth_client.post("/api/v1/ai/sessions")
    session_id = resp.json()["session_id"]

    resp = await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"message": "可以可以 你很棒！"},
    )

    assert resp.status_code == 200
    data = resp.json()
    assert data["session_id"] == session_id
    assert data["user_message"] == "可以可以 你很棒！"
    assert data["ai_response"] == "谢谢夸奖，有需要随时喊我。"
    assert data["status"] == "completed"
    assert data["required_fields"] == []
    assert data["optional_fields"] == []
    assert mock_chat.call_count == 1


@pytest.mark.asyncio
@patch("app.utils.kimi_client.kimi_client.chat_completion")
async def test_chat_updates_title(mock_chat: AsyncMock, auth_client: AsyncClient, mock_kimi_response: str):
    """测试发送消息 - 自动更新标题"""
    mock_chat.return_value = "检测到这可能是标题相关的问题。"

    # 创建会话
    resp = await auth_client.post("/api/v1/ai/sessions")
    session_id = resp.json()["session_id"]

    # 发送第一条消息
    await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"message": "这是一条很长的消息用来测试标题截断功能"}
    )

    # 获取会话详情，验证标题已更新
    resp = await auth_client.get(f"/api/v1/ai/sessions/{session_id}")
    data = resp.json()

    # 标题应该是前 20 个字符 + "..."（如果超过 20 个字符）
    assert data["title"].startswith("这是一条很长的消息用来测试标题截")
    assert data["message_count"] == 2  # user + assistant


@pytest.mark.asyncio
@patch("app.utils.kimi_client.kimi_client.chat_completion")
async def test_chat_multi_turn(mock_chat: AsyncMock, auth_client: AsyncClient, mock_kimi_response: str):
    """测试多轮对话"""
    mock_chat.side_effect = [
        "检测到第一条消息可能需要进一步补充。",
        mock_kimi_response,
        "检测到第二条消息可能需要进一步补充。",
        mock_kimi_response,
    ]

    # 创建会话
    resp = await auth_client.post("/api/v1/ai/sessions")
    session_id = resp.json()["session_id"]

    # 第一轮对话
    await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"message": "第一条消息"}
    )
    await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"age": 8, "ext": "第一轮补充描述"}
    )

    # 第二轮对话
    await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"message": "第二条消息"}
    )
    await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"age": 10, "ext": "第二轮补充描述"}
    )

    # 获取会话详情
    resp = await auth_client.get(f"/api/v1/ai/sessions/{session_id}")
    data = resp.json()

    assert data["message_count"] == 8
    assert len(data["messages"]) == 8

    # 验证消息顺序
    assert data["messages"][0]["role"] == "user"
    assert data["messages"][0]["content"] == "第一条消息"
    assert data["messages"][1]["role"] == "assistant"
    assert data["messages"][1]["content"].startswith("检测到第一条消息可能需要进一步补充。")
    assert data["messages"][1]["msg_type"] == "confirmation_request"
    assert data["messages"][2]["role"] == "user"
    assert data["messages"][2]["content"] == "age: 8\next: 第一轮补充描述"
    assert data["messages"][3]["role"] == "assistant"
    assert data["messages"][3]["content"] == mock_kimi_response
    assert data["messages"][4]["role"] == "user"
    assert data["messages"][4]["content"] == "第二条消息"
    assert mock_chat.call_count == 4


@pytest.mark.asyncio
async def test_chat_session_not_found(auth_client: AsyncClient):
    """测试发送消息 - 会话不存在"""
    resp = await auth_client.post(
        "/api/v1/ai/sessions/non-existent-id/chat",
        json={"message": "测试消息"}
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_chat_empty_message(auth_client: AsyncClient):
    """测试发送消息 - 空消息"""
    # 创建会话
    resp = await auth_client.post("/api/v1/ai/sessions")
    session_id = resp.json()["session_id"]

    # 发送空消息
    resp = await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"message": ""}
    )
    assert resp.status_code == 422  # 验证失败


@pytest.mark.asyncio
async def test_chat_message_too_long(auth_client: AsyncClient):
    """测试发送消息 - 消息过长"""
    # 创建会话
    resp = await auth_client.post("/api/v1/ai/sessions")
    session_id = resp.json()["session_id"]

    # 发送超长消息（超过 2000 字符）
    long_message = "a" * 2001
    resp = await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"message": long_message}
    )
    assert resp.status_code == 422  # 验证失败


@pytest.mark.asyncio
async def test_get_history_success(auth_client: AsyncClient):
    """测试获取对话历史 - 成功"""
    # 创建会话
    resp = await auth_client.post("/api/v1/ai/sessions")
    session_id = resp.json()["session_id"]

    # 获取历史（空）
    resp = await auth_client.get(f"/api/v1/ai/sessions/{session_id}/history")
    assert resp.status_code == 200
    data = resp.json()

    assert data["session_id"] == session_id
    assert data["messages"] == []


@pytest.mark.asyncio
@patch("app.utils.kimi_client.kimi_client.chat_completion")
async def test_get_history_with_messages(mock_chat: AsyncMock, auth_client: AsyncClient, mock_kimi_response: str):
    """测试获取对话历史 - 有消息"""
    mock_chat.side_effect = ["检测到测试消息需要补充信息。", mock_kimi_response]

    # 创建会话并发送消息
    resp = await auth_client.post("/api/v1/ai/sessions")
    session_id = resp.json()["session_id"]

    await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"message": "测试消息"}
    )
    await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"age": 9, "ext": "测试补充"}
    )

    # 获取历史
    resp = await auth_client.get(f"/api/v1/ai/sessions/{session_id}/history")
    assert resp.status_code == 200
    data = resp.json()

    assert len(data["messages"]) == 4
    assert data["messages"][0]["role"] == "user"
    assert data["messages"][0]["content"] == "测试消息"
    assert data["messages"][1]["role"] == "assistant"
    assert data["messages"][1]["content"].startswith("检测到测试消息需要补充信息。")
    assert data["messages"][1]["msg_type"] == "confirmation_request"
    assert data["messages"][2]["role"] == "user"
    assert data["messages"][2]["content"] == "age: 9\next: 测试补充"
    assert data["messages"][3]["role"] == "assistant"
    assert data["messages"][3]["content"] == mock_kimi_response


@pytest.mark.asyncio
async def test_get_history_not_found(auth_client: AsyncClient):
    """测试获取对话历史 - 会话不存在"""
    resp = await auth_client.get("/api/v1/ai/sessions/non-existent-id/history")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_session_success(auth_client: AsyncClient):
    """测试删除会话 - 成功"""
    # 创建会话
    resp = await auth_client.post("/api/v1/ai/sessions")
    session_id = resp.json()["session_id"]

    # 删除会话
    resp = await auth_client.delete(f"/api/v1/ai/sessions/{session_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["message"] == "会话已删除"

    # 验证会话已删除
    resp = await auth_client.get(f"/api/v1/ai/sessions/{session_id}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_session_not_found(auth_client: AsyncClient):
    """测试删除会话 - 不存在"""
    resp = await auth_client.delete("/api/v1/ai/sessions/non-existent-id")
    assert resp.status_code == 404


@pytest.mark.asyncio
@patch("app.utils.kimi_client.kimi_client.chat_completion")
async def test_delete_session_with_messages(mock_chat: AsyncMock, auth_client: AsyncClient, mock_kimi_response: str):
    """测试删除会话 - 包含消息"""
    mock_chat.side_effect = ["检测到测试消息需要补充信息。", mock_kimi_response]

    # 创建会话并发送消息
    resp = await auth_client.post("/api/v1/ai/sessions")
    session_id = resp.json()["session_id"]

    await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"message": "测试消息"}
    )
    await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"age": 7, "ext": "删除前补充"}
    )

    # 删除会话
    resp = await auth_client.delete(f"/api/v1/ai/sessions/{session_id}")
    assert resp.status_code == 200

    # 验证会话和消息都已删除
    resp = await auth_client.get(f"/api/v1/ai/sessions/{session_id}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_session_isolation_between_users(auth_client: AsyncClient, test_user: User):
    """测试会话隔离 - 不同用户"""
    # 用户 A 创建会话
    resp = await auth_client.post("/api/v1/ai/sessions")
    session_id = resp.json()["session_id"]

    # 移除认证 header，模拟未认证用户
    original_auth = auth_client.headers.get("Authorization")
    del auth_client.headers["Authorization"]

    # 验证未认证用户无法访问
    resp = await auth_client.get(f"/api/v1/ai/sessions/{session_id}")
    assert resp.status_code == 401

    # 恢复认证 header
    if original_auth:
        auth_client.headers["Authorization"] = original_auth


@pytest.mark.asyncio
@patch("app.utils.kimi_client.kimi_client.chat_completion")
async def test_chat_with_knowledge_base(mock_chat: AsyncMock, auth_client: AsyncClient, mock_kimi_response: str):
    """测试对话 - 使用知识库"""
    mock_chat.side_effect = ["检测到这是关于智慧游园功能的问题。", mock_kimi_response]

    # 创建会话
    resp = await auth_client.post("/api/v1/ai/sessions")
    session_id = resp.json()["session_id"]

    # 发送与知识库相关的问题
    resp = await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"message": "智慧游园有哪些功能？"}
    )

    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "needs_confirmation"
    assert data["ai_response"].startswith("检测到这是关于智慧游园功能的问题。")

    resp = await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"age": 10, "ext": "想了解所有功能"}
    )

    assert resp.status_code == 200
    data = resp.json()
    assert data["ai_response"] == mock_kimi_response
    assert data["status"] == "completed"

    # 验证 Kimi API 被调用，且传入了 system prompt
    assert mock_chat.call_count == 2
    call_args = mock_chat.call_args_list[-1][0][0]

    # 验证包含 system prompt
    assert any(msg["role"] == "system" for msg in call_args)

    # 验证包含用户消息
    assert any(msg["role"] == "user" and "智慧游园有哪些功能？" in msg["content"] for msg in call_args)
    assert any(msg["role"] == "user" and "age: 10" in msg["content"] for msg in call_args)


@pytest.mark.asyncio
async def test_chat_additional_info_without_confirmation(auth_client: AsyncClient):
    resp = await auth_client.post("/api/v1/ai/sessions")
    session_id = resp.json()["session_id"]

    resp = await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"age": 8, "ext": "直接补充"}
    )

    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_chat_additional_info_missing_required_fields(auth_client: AsyncClient):
    resp = await auth_client.post("/api/v1/ai/sessions")
    session_id = resp.json()["session_id"]

    resp = await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"age": 8}
    )

    assert resp.status_code == 422


# ==================== 流式接口测试 ====================


def parse_sse_events(text: str) -> list[dict]:
    """解析 SSE 响应文本为事件列表"""
    import json as _json
    events = []
    current_event = {}
    for line in text.split("\n"):
        if line.startswith("event: "):
            current_event["event"] = line[7:]
        elif line.startswith("data: "):
            current_event["data"] = _json.loads(line[6:])
            events.append(current_event)
            current_event = {}
    return events


async def _mock_stream_generator(*chunks):
    """辅助：生成 mock 的异步迭代器"""
    for chunk in chunks:
        yield chunk


@pytest.mark.asyncio
@patch("app.utils.kimi_client.kimi_client.chat_completion_stream")
async def test_chat_stream_needs_confirmation(
    mock_stream: AsyncMock, auth_client: AsyncClient
):
    """测试流式发送消息 - needs_confirmation 流程"""
    mock_stream.return_value = _mock_stream_generator("检测到", "裂果问题。")

    resp = await auth_client.post("/api/v1/ai/sessions")
    session_id = resp.json()["session_id"]

    resp = await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat/stream",
        json={"message": "橘小智，果裂了怎么办？"}
    )

    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/event-stream")

    events = parse_sse_events(resp.text)

    # 验证事件顺序：metadata -> delta(s) -> done
    assert events[0]["event"] == "metadata"
    assert events[0]["data"]["status"] == "needs_confirmation"
    assert events[0]["data"]["session_id"] == session_id
    assert events[0]["data"]["required_fields"] == ["age", "ext"]

    delta_events = [e for e in events if e["event"] == "delta"]
    assert len(delta_events) == 2
    assert delta_events[0]["data"]["content"] == "检测到"
    assert delta_events[1]["data"]["content"] == "裂果问题。"

    suffix_events = [e for e in events if e["event"] == "suffix"]
    assert len(suffix_events) == 0

    done_events = [e for e in events if e["event"] == "done"]
    assert len(done_events) == 1
    assert done_events[0]["data"]["status"] == "needs_confirmation"


@pytest.mark.asyncio
@patch("app.utils.kimi_client.kimi_client.chat_completion_stream")
@patch("app.utils.kimi_client.kimi_client.chat_completion")
async def test_chat_stream_completed(
    mock_chat: AsyncMock,
    mock_stream: AsyncMock,
    auth_client: AsyncClient,
):
    """测试流式发送消息 - completed 流程（先非流式首轮，再流式二轮）"""
    mock_chat.return_value = "检测到初步问题。"
    mock_stream.return_value = _mock_stream_generator("根据", "补充信息，", "建议你...")

    resp = await auth_client.post("/api/v1/ai/sessions")
    session_id = resp.json()["session_id"]

    # 非流式首轮
    await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"message": "果裂了怎么办？"}
    )

    # 流式二轮
    resp = await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat/stream",
        json={"age": 5, "ext": "温差大，雨水多"}
    )

    assert resp.status_code == 200
    events = parse_sse_events(resp.text)

    assert events[0]["event"] == "metadata"
    assert events[0]["data"]["status"] == "completed"

    delta_events = [e for e in events if e["event"] == "delta"]
    assert len(delta_events) == 3
    full_text = "".join(e["data"]["content"] for e in delta_events)
    assert full_text == "根据补充信息，建议你..."

    done_events = [e for e in events if e["event"] == "done"]
    assert len(done_events) == 1
    assert done_events[0]["data"]["status"] == "completed"


@pytest.mark.asyncio
async def test_chat_stream_session_not_found(auth_client: AsyncClient):
    """测试流式发送消息 - 会话不存在"""
    resp = await auth_client.post(
        "/api/v1/ai/sessions/non-existent-id/chat/stream",
        json={"message": "测试"}
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
@patch("app.utils.kimi_client.kimi_client.chat_completion_stream")
async def test_chat_stream_persists_messages(
    mock_stream: AsyncMock, auth_client: AsyncClient
):
    """测试流式对话后消息被正确持久化"""
    mock_stream.return_value = _mock_stream_generator("流式", "回复内容")

    resp = await auth_client.post("/api/v1/ai/sessions")
    session_id = resp.json()["session_id"]

    await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat/stream",
        json={"message": "测试持久化"}
    )

    # 验证消息已持久化
    resp = await auth_client.get(f"/api/v1/ai/sessions/{session_id}/history")
    assert resp.status_code == 200
    data = resp.json()

    assert len(data["messages"]) == 2
    assert data["messages"][0]["role"] == "user"
    assert data["messages"][0]["content"] == "测试持久化"
    assert data["messages"][1]["role"] == "assistant"
    assert "流式回复内容" in data["messages"][1]["content"]
