"""AI 对话接口"""

import json

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_redis, get_current_user, get_db
from app.models.user import User
from app.schemas.ai import (
    SessionCreateOut,
    ChatRequest,
    ChatResponse,
    HistoryResponse,
    MessageItem,
    SessionListResponse,
    SessionItem,
    SessionDetailResponse,
)
from app.services.ai_service import AIService

router = APIRouter(prefix="/ai", tags=["AI"])


@router.post(
    "/sessions",
    response_model=SessionCreateOut,
    summary="创建对话会话",
    description="创建一个新的 AI 对话会话，返回 session_id 用于后续对话",
)
async def create_session(
    redis: Redis = Depends(get_redis),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SessionCreateOut:
    """创建新的对话会话"""
    ai_service = AIService(redis, db)
    session_id = await ai_service.create_session(current_user.id)
    return SessionCreateOut(session_id=session_id)


@router.get(
    "/sessions",
    response_model=SessionListResponse,
    summary="获取会话列表",
    description="获取当前用户的所有对话会话列表，按更新时间倒序排列",
)
async def get_sessions(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    days: int | None = Query(None, ge=1, le=365, description="仅返回最近 N 天内有更新的会话，不传则返回全部"),
    redis: Redis = Depends(get_redis),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SessionListResponse:
    """获取会话列表"""
    ai_service = AIService(redis, db)
    sessions, total = await ai_service.get_user_sessions(
        current_user.id, page, page_size, days=days
    )

    items = [SessionItem(**session) for session in sessions]

    return SessionListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=items,
    )


@router.get(
    "/sessions/{session_id}",
    response_model=SessionDetailResponse,
    summary="获取会话详情",
    description="获取指定会话的详细信息，包含元数据和完整对话历史",
)
async def get_session_detail(
    session_id: str,
    redis: Redis = Depends(get_redis),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SessionDetailResponse:
    """获取会话详情"""
    ai_service = AIService(redis, db)
    detail = await ai_service.get_session_detail(session_id, current_user.id)

    if not detail:
        raise HTTPException(status_code=404, detail="会话不存在或无权访问")

    messages = [MessageItem(role=msg["role"], content=msg["content"], msg_type=msg.get("msg_type", "text")) for msg in detail["messages"]]

    return SessionDetailResponse(
        session_id=detail["session_id"],
        title=detail["title"],
        created_at=detail["created_at"],
        updated_at=detail["updated_at"],
        message_count=detail["message_count"],
        messages=messages,
    )


@router.post(
    "/sessions/{session_id}/chat",
    response_model=ChatResponse,
    summary="发送消息",
    description="向指定会话发送消息，AI 会基于知识库和历史对话回复",
)
async def chat(
    session_id: str,
    request: ChatRequest,
    redis: Redis = Depends(get_redis),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ChatResponse:
    """发送消息并获取 AI 回复"""
    ai_service = AIService(redis, db)

    # 检查会话是否存在且属于当前用户
    detail = await ai_service.get_session_detail(session_id, current_user.id)
    if not detail:
        raise HTTPException(status_code=404, detail="会话不存在或无权访问")

    try:
        result = await ai_service.chat(
            session_id=session_id,
            user_id=current_user.id,
            user_message=request.message,
            age=request.age,
            image=request.image,
            ext=request.ext,
        )
        return ChatResponse(
            session_id=session_id,
            user_message=result["user_message"],
            ai_response=result["ai_response"],
            status=result["status"],
            required_fields=result["required_fields"],
            optional_fields=result["optional_fields"],
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI 对话失败: {str(e)}")


@router.post(
    "/sessions/{session_id}/chat/stream",
    summary="发送消息（流式）",
    description="向指定会话发送消息，AI 通过 SSE 流式返回回复。"
    "事件类型：metadata（元数据）、delta（内容片段）、suffix（确认提示后缀）、done（完成）、error（错误）",
)
async def chat_stream(
    session_id: str,
    request: ChatRequest,
    redis: Redis = Depends(get_redis),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StreamingResponse:
    """发送消息并通过 SSE 流式获取 AI 回复"""
    ai_service = AIService(redis, db)

    detail = await ai_service.get_session_detail(session_id, current_user.id)
    if not detail:
        raise HTTPException(status_code=404, detail="会话不存在或无权访问")

    async def event_generator():
        try:
            async for event in ai_service.chat_stream(
                session_id=session_id,
                user_id=current_user.id,
                user_message=request.message,
                age=request.age,
                image=request.image,
                ext=request.ext,
            ):
                yield event
        except ValueError as e:
            error_data = json.dumps({"error": str(e)}, ensure_ascii=False)
            yield f"event: error\ndata: {error_data}\n\n"
        except Exception as e:
            error_data = json.dumps(
                {"error": f"AI 对话失败: {str(e)}"}, ensure_ascii=False
            )
            yield f"event: error\ndata: {error_data}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get(
    "/sessions/{session_id}/history",
    response_model=HistoryResponse,
    summary="获取对话历史",
    description="获取指定会话的对话历史记录（仅消息列表，不含元数据）",
)
async def get_history(
    session_id: str,
    redis: Redis = Depends(get_redis),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> HistoryResponse:
    """获取对话历史"""
    ai_service = AIService(redis, db)
    detail = await ai_service.get_session_detail(session_id, current_user.id)

    if not detail:
        raise HTTPException(status_code=404, detail="会话不存在或无权访问")

    messages = [MessageItem(role=msg["role"], content=msg["content"], msg_type=msg.get("msg_type", "text")) for msg in detail["messages"]]

    return HistoryResponse(session_id=session_id, messages=messages)


@router.delete(
    "/sessions/{session_id}",
    summary="删除会话",
    description="删除指定会话的所有数据（元数据和对话历史）",
)
async def delete_session(
    session_id: str,
    redis: Redis = Depends(get_redis),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    """删除会话"""
    ai_service = AIService(redis, db)

    # 检查会话是否存在且属于当前用户
    detail = await ai_service.get_session_detail(session_id, current_user.id)
    if not detail:
        raise HTTPException(status_code=404, detail="会话不存在或无权访问")

    await ai_service.clear_session(session_id, current_user.id)
    return {"message": "会话已删除"}
