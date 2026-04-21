import json
import os
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.repositories.ai_session import AISessionRepository


@pytest.mark.asyncio
@patch("app.utils.kimi_client.kimi_client.chat_completion", new_callable=AsyncMock)
async def test_chat_roundtrip_persists_to_mysql_and_redis(
    mock_chat: AsyncMock,
    auth_client: AsyncClient,
    db_session: AsyncSession,
    redis_client: Redis,
):
    mock_chat.side_effect = [
        "这是首轮判断。",
        "这是最终答复。",
    ]

    create_resp = await auth_client.post("/api/v1/ai/sessions")
    assert create_resp.status_code == 200
    session_id = create_resp.json()["session_id"]

    first_chat_resp = await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"message": "智慧游园路线怎么安排"},
    )
    assert first_chat_resp.status_code == 200
    first_chat_data = first_chat_resp.json()
    assert first_chat_data["status"] == "needs_confirmation"
    assert first_chat_data["user_message"] == "智慧游园路线怎么安排"

    second_chat_resp = await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={
            "age": 8,
            "image": "https://example.com/demo.png",
            "ext": "想看亲子项目",
        },
    )
    assert second_chat_resp.status_code == 200
    second_chat_data = second_chat_resp.json()
    assert second_chat_data["status"] == "completed"
    assert second_chat_data["user_message"] == "age: 8\nimage: https://example.com/demo.png\next: 想看亲子项目"
    assert second_chat_data["ai_response"] == "这是最终答复。"

    repo = AISessionRepository(db_session)
    session = await repo.get_session_with_messages(session_id)
    assert session is not None
    assert session.title == "智慧游园路线怎么安排"

    messages = await repo.get_session_messages(session_id)
    assert len(messages) == 4
    assert [message.role for message in messages] == ["user", "assistant", "user", "assistant"]
    assert messages[0].content == "智慧游园路线怎么安排"
    assert messages[1].content.startswith("这是首轮判断。")
    assert messages[1].msg_type == "confirmation_request"
    assert messages[2].content == "age: 8\nimage: https://example.com/demo.png\next: 想看亲子项目"
    assert messages[3].content == "这是最终答复。"

    redis_history = await redis_client.get(f"ai:session:{session_id}")
    assert redis_history is not None
    history = json.loads(redis_history)
    assert len(history) == 4
    assert history[0] == {"role": "user", "content": "智慧游园路线怎么安排", "msg_type": "text"}
    assert history[1]["msg_type"] == "confirmation_request"
    assert history[2] == {
        "role": "user",
        "content": "age: 8\nimage: https://example.com/demo.png\next: 想看亲子项目",
        "msg_type": "confirmation_reply",
    }

    redis_meta = await redis_client.hgetall(f"ai:session:{session_id}:meta")
    assert redis_meta["session_id"] == session_id
    assert redis_meta["title"] == "智慧游园路线怎么安排"
    assert redis_meta["message_count"] == "4"
    assert mock_chat.await_count == 2


REAL_KIMI_ENABLED = os.getenv("RUN_REAL_KIMI_TESTS") == "1" and bool(settings.KIMI_API_KEY)


@pytest.mark.asyncio
@pytest.mark.real_kimi
@pytest.mark.skipif(
    not REAL_KIMI_ENABLED,
    reason="需要设置 RUN_REAL_KIMI_TESTS=1 且配置 KIMI_API_KEY",
)
async def test_chat_real_kimi_roundtrip(auth_client: AsyncClient):
    create_resp = await auth_client.post("/api/v1/ai/sessions")
    assert create_resp.status_code == 200
    session_id = create_resp.json()["session_id"]

    first_chat_resp = await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"message": "请介绍一下智慧游园功能"},
    )
    assert first_chat_resp.status_code == 200
    first_chat_data = first_chat_resp.json()
    assert first_chat_data["status"] == "needs_confirmation"
    assert first_chat_data["ai_response"].strip()

    second_chat_resp = await auth_client.post(
        f"/api/v1/ai/sessions/{session_id}/chat",
        json={"age": 8, "ext": "想了解适合亲子游玩的路线"},
    )
    assert second_chat_resp.status_code == 200
    second_chat_data = second_chat_resp.json()
    assert second_chat_data["status"] == "completed"
    assert second_chat_data["ai_response"].strip()

    detail_resp = await auth_client.get(f"/api/v1/ai/sessions/{session_id}")
    assert detail_resp.status_code == 200
    detail_data = detail_resp.json()
    assert detail_data["message_count"] == 4
