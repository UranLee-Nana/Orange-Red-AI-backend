"""AI 对话接口异步压测脚本

用途：
    在单进程内通过 httpx.AsyncClient + ASGITransport 直连 FastAPI app，
    对 AI 对话核心接口做高并发压测，输出 QPS / 平均延迟 / P50 / P95 / P99 /
    P999 / 成功率，并生成 Markdown 表格方便贴到简历/README。

特性：
    - 完全不依赖真实 LLM：启动时 monkeypatch 掉 kimi_client，
      避免把 Kimi 的网络延迟算入系统架构性能。可通过 --llm-latency-ms 模拟 LLM 耗时。
    - 默认使用 SQLite in-memory 数据库 + 测试 Redis db=15，不污染业务数据。
    - 提供三个场景：session_create / chat / list_sessions
    - 输出 JSON 详细报告 + 屏幕 Markdown 摘要

运行方式：
    # 最小冒烟（50 并发 x 200 请求，每个场景独立跑）
    python -m scripts.benchmark.api_loadtest

    # 指定参数
    python -m scripts.benchmark.api_loadtest --concurrency 50 --total 500 \
        --scenarios session_create,chat,list_sessions \
        --llm-latency-ms 0 --output results/api_loadtest.json

前置条件：
    - 本机 Redis 可连 (默认 redis://localhost:6379/15)
    - 依赖已装：pip install -e .[dev]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import statistics
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, AsyncIterator, Callable
from unittest.mock import patch

# 让脚本直接 python 运行也能找到 app.*
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy.ext.asyncio import (  # noqa: E402
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool  # noqa: E402

# 默认测试数据库（SQLite 内存）与测试 Redis
DEFAULT_DATABASE_URL = "sqlite+aiosqlite:///:memory:"
DEFAULT_REDIS_URL = "redis://localhost:6379/15"
BASE_URL = "http://loadtest"


# =========================================================================
# Mock LLM: 同步/流式两种形态的 Kimi 客户端替代
# =========================================================================
def build_mock_chat_completion(latency_seconds: float) -> Callable[..., Any]:
    async def _stub(messages: list[dict[str, str]], **_: Any) -> str:
        if latency_seconds > 0:
            await asyncio.sleep(latency_seconds)
        return "这是一条用于压测的模拟回复。"
    return _stub


def build_mock_chat_completion_stream(latency_seconds: float) -> Callable[..., AsyncIterator[str]]:
    chunks = ["这是", "一条", "用于", "压测", "的", "模拟", "回复", "。"]

    async def _stub(messages: list[dict[str, str]], **_: Any) -> AsyncIterator[str]:
        per_chunk = latency_seconds / len(chunks) if latency_seconds > 0 else 0
        for chunk in chunks:
            if per_chunk > 0:
                await asyncio.sleep(per_chunk)
            yield chunk
    return _stub  # type: ignore[return-value]


# =========================================================================
# 环境准备：启动 app 并注入依赖
# =========================================================================
@dataclass
class LoadTestContext:
    client: AsyncClient
    user_id: int
    auth_token: str
    engine: Any
    session_factory: async_sessionmaker[AsyncSession]
    redis_client: Any


async def _setup_context(database_url: str, redis_url: str) -> LoadTestContext:
    from app.api.deps import get_db, get_redis
    from app.core.security import create_access_token
    from app.main import app
    from app.models import user as user_model_module  # noqa: F401 确保模型注册
    from app.models.base import Base
    from app.models.user import User, UserRole
    from redis.asyncio import Redis

    # ---- 数据库 ----
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    engine = create_async_engine(
        database_url,
        connect_args=connect_args,
        poolclass=StaticPool if database_url.startswith("sqlite") else None,
        echo=False,
    )
    # 确保所有模型都被 import（触发 Base.metadata 注册）
    from app import models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    # ---- Redis ----
    redis_client = Redis.from_url(redis_url, decode_responses=True, encoding="utf-8")
    try:
        await redis_client.ping()
    except Exception as e:
        raise SystemExit(
            f"\n[错误] 无法连接 Redis ({redis_url}): {e}\n"
            "请启动本机 Redis 或通过 --redis-url 指向可用实例。\n"
        )
    await redis_client.flushdb()

    # ---- 预置测试用户 ----
    async with session_factory() as session:
        user = User(
            phone="13800000000",
            wx_openid="loadtest_openid",
            nickname="压测用户",
            avatar_url="https://example.com/avatar.jpg",
            role=UserRole.TOURIST,
            is_active=True,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        user_id = user.id

    token = create_access_token(subject=str(user_id))

    # ---- 依赖覆盖：每次请求生成独立 DB 会话 ----
    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with session_factory() as s:
            yield s

    async def override_get_redis() -> AsyncIterator[Any]:
        yield redis_client

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_redis] = override_get_redis

    transport = ASGITransport(app=app)
    client = AsyncClient(transport=transport, base_url=BASE_URL, headers={
        "Authorization": f"Bearer {token}",
    })

    return LoadTestContext(
        client=client,
        user_id=user_id,
        auth_token=token,
        engine=engine,
        session_factory=session_factory,
        redis_client=redis_client,
    )


async def _teardown_context(ctx: LoadTestContext) -> None:
    from app.api.deps import get_db, get_redis
    from app.main import app
    from app.models.base import Base

    await ctx.client.aclose()
    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_redis, None)

    try:
        await ctx.redis_client.flushdb()
    finally:
        await ctx.redis_client.aclose()

    async with ctx.engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await ctx.engine.dispose()


# =========================================================================
# 压测统计
# =========================================================================
@dataclass
class ScenarioResult:
    scenario: str
    concurrency: int
    total: int
    success: int
    failure: int
    duration_s: float
    latencies_ms: list[float] = field(default_factory=list)

    @property
    def qps(self) -> float:
        return self.total / self.duration_s if self.duration_s > 0 else 0.0

    @property
    def success_rate(self) -> float:
        return self.success / self.total if self.total else 0.0

    def percentile(self, p: float) -> float:
        if not self.latencies_ms:
            return 0.0
        ordered = sorted(self.latencies_ms)
        k = max(0, min(len(ordered) - 1, int(round((p / 100) * len(ordered))) - 1))
        return ordered[k]

    def to_dict(self) -> dict[str, Any]:
        if self.latencies_ms:
            mean = statistics.fmean(self.latencies_ms)
        else:
            mean = 0.0
        return {
            "scenario": self.scenario,
            "concurrency": self.concurrency,
            "total": self.total,
            "success": self.success,
            "failure": self.failure,
            "duration_s": round(self.duration_s, 3),
            "qps": round(self.qps, 2),
            "success_rate": round(self.success_rate, 4),
            "latency_ms": {
                "mean": round(mean, 2),
                "p50": round(self.percentile(50), 2),
                "p95": round(self.percentile(95), 2),
                "p99": round(self.percentile(99), 2),
                "p999": round(self.percentile(99.9), 2),
                "max": round(max(self.latencies_ms), 2) if self.latencies_ms else 0.0,
                "min": round(min(self.latencies_ms), 2) if self.latencies_ms else 0.0,
            },
        }


async def _run_scenario(
    name: str,
    request_factory: Callable[[AsyncClient, int], Any],
    total: int,
    concurrency: int,
    client: AsyncClient,
) -> ScenarioResult:
    semaphore = asyncio.Semaphore(concurrency)
    latencies: list[float] = []
    success = 0
    failure = 0

    async def worker(idx: int) -> None:
        nonlocal success, failure
        async with semaphore:
            t0 = time.perf_counter()
            try:
                resp = await request_factory(client, idx)
                ok = 200 <= resp.status_code < 300
            except Exception:
                ok = False
            elapsed_ms = (time.perf_counter() - t0) * 1000
            latencies.append(elapsed_ms)
            if ok:
                success += 1
            else:
                failure += 1

    start = time.perf_counter()
    await asyncio.gather(*(worker(i) for i in range(total)))
    duration = time.perf_counter() - start

    return ScenarioResult(
        scenario=name,
        concurrency=concurrency,
        total=total,
        success=success,
        failure=failure,
        duration_s=duration,
        latencies_ms=latencies,
    )


# =========================================================================
# 三个预置场景
# =========================================================================
async def scenario_session_create(ctx: LoadTestContext, total: int, concurrency: int) -> ScenarioResult:
    async def factory(client: AsyncClient, _: int) -> Any:
        return await client.post("/api/v1/ai/sessions")

    return await _run_scenario("session_create", factory, total, concurrency, ctx.client)


async def scenario_chat(
    ctx: LoadTestContext, total: int, concurrency: int, pool_size: int = 16
) -> ScenarioResult:
    # 先建立一个 session 池，避免 chat 场景被 "先建 session" 污染
    session_ids: list[str] = []
    for _ in range(pool_size):
        resp = await ctx.client.post("/api/v1/ai/sessions")
        if resp.status_code == 200:
            session_ids.append(resp.json()["session_id"])
    if not session_ids:
        raise RuntimeError("压测准备阶段 session 创建失败")

    async def factory(client: AsyncClient, idx: int) -> Any:
        sid = session_ids[idx % len(session_ids)]
        return await client.post(
            f"/api/v1/ai/sessions/{sid}/chat",
            json={"message": "橘红树修剪的一般原则是什么"},
        )

    return await _run_scenario("chat", factory, total, concurrency, ctx.client)


async def scenario_list_sessions(
    ctx: LoadTestContext, total: int, concurrency: int, pool_size: int = 30
) -> ScenarioResult:
    # 先建几十个 session，保证列表接口真有数据
    for _ in range(pool_size):
        await ctx.client.post("/api/v1/ai/sessions")

    async def factory(client: AsyncClient, _: int) -> Any:
        return await client.get("/api/v1/ai/sessions?page=1&page_size=20")

    return await _run_scenario("list_sessions", factory, total, concurrency, ctx.client)


# =========================================================================
# 入口
# =========================================================================
SCENARIO_REGISTRY = {
    "session_create": scenario_session_create,
    "chat": scenario_chat,
    "list_sessions": scenario_list_sessions,
}


def render_markdown_table(results: list[ScenarioResult]) -> str:
    header = "| 场景 | 并发 | 请求数 | 成功率 | QPS | mean(ms) | P50 | P95 | P99 | P999 | max |\n"
    sep = "|------|------|------|--------|-----|----------|-----|-----|-----|------|-----|\n"
    rows: list[str] = []
    for r in results:
        d = r.to_dict()
        rows.append(
            "| {scenario} | {conc} | {total} | {success_rate:.2%} | {qps:.1f} | "
            "{mean} | {p50} | {p95} | {p99} | {p999} | {max} |".format(
                scenario=d["scenario"],
                conc=d["concurrency"],
                total=d["total"],
                success_rate=d["success_rate"],
                qps=d["qps"],
                mean=d["latency_ms"]["mean"],
                p50=d["latency_ms"]["p50"],
                p95=d["latency_ms"]["p95"],
                p99=d["latency_ms"]["p99"],
                p999=d["latency_ms"]["p999"],
                max=d["latency_ms"]["max"],
            )
        )
    return header + sep + "\n".join(rows)


def render_resume_summary(results: list[ScenarioResult]) -> str:
    parts: list[str] = []
    for r in results:
        d = r.to_dict()
        parts.append(
            f"- **{d['scenario']}**: {d['qps']:.0f} QPS / P99 {d['latency_ms']['p99']:.1f}ms "
            f"/ 成功率 {d['success_rate']:.2%} (并发={d['concurrency']}，样本={d['total']})"
        )
    return "\n".join(parts)


async def run_all(args: argparse.Namespace) -> dict[str, Any]:
    # ---- Patch Kimi ----
    # 先 import 子模块，拿到单例再在实例上打 patch，避免 patch 路径解析失败
    from app.utils import kimi_client as kimi_client_module

    llm_latency = max(args.llm_latency_ms, 0) / 1000.0
    mock_chat = build_mock_chat_completion(llm_latency)
    mock_stream = build_mock_chat_completion_stream(llm_latency)

    with (
        patch.object(
            kimi_client_module.kimi_client,
            "chat_completion",
            side_effect=mock_chat,
        ),
        patch.object(
            kimi_client_module.kimi_client,
            "chat_completion_stream",
            side_effect=mock_stream,
        ),
    ):
        ctx = await _setup_context(args.database_url, args.redis_url)
        try:
            scenarios = [s.strip() for s in args.scenarios.split(",") if s.strip()]
            unknown = [s for s in scenarios if s not in SCENARIO_REGISTRY]
            if unknown:
                raise SystemExit(f"[错误] 未知场景: {unknown}. 支持: {list(SCENARIO_REGISTRY)}")

            results: list[ScenarioResult] = []
            for name in scenarios:
                print(f"\n>>> 运行场景: {name} (并发={args.concurrency}, 请求数={args.total})")
                runner = SCENARIO_REGISTRY[name]
                res = await runner(ctx, total=args.total, concurrency=args.concurrency)
                print(
                    f"    完成: QPS={res.qps:.1f}  "
                    f"mean={statistics.fmean(res.latencies_ms):.1f}ms  "
                    f"P99={res.percentile(99):.1f}ms  "
                    f"成功率={res.success_rate:.2%}"
                )
                results.append(res)

            print("\n" + "=" * 72)
            print("压测结果汇总")
            print("=" * 72)
            print(render_markdown_table(results))

            print("\n-- 可直接填入简历的摘要 --")
            print(render_resume_summary(results))

            return {
                "meta": {
                    "concurrency": args.concurrency,
                    "total_per_scenario": args.total,
                    "database_url": args.database_url,
                    "redis_url": args.redis_url,
                    "llm_latency_ms": args.llm_latency_ms,
                },
                "scenarios": [r.to_dict() for r in results],
            }
        finally:
            await _teardown_context(ctx)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AI 对话接口异步压测")
    parser.add_argument("--concurrency", type=int, default=50, help="并发 worker 数")
    parser.add_argument("--total", type=int, default=500, help="每个场景的总请求数")
    parser.add_argument(
        "--scenarios",
        type=str,
        default="session_create,chat,list_sessions",
        help="逗号分隔场景列表：session_create,chat,list_sessions",
    )
    parser.add_argument(
        "--llm-latency-ms",
        type=int,
        default=0,
        help="模拟 LLM 响应延迟（毫秒），0 表示几乎不耗时（仅测试系统架构吞吐）",
    )
    parser.add_argument("--database-url", type=str, default=DEFAULT_DATABASE_URL)
    parser.add_argument("--redis-url", type=str, default=DEFAULT_REDIS_URL)
    parser.add_argument("--output", type=str, default=None, help="将完整 JSON 报告写到指定文件")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    # Windows 上 asyncio 默认策略有时对 httpx 有问题，显式切换
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    report = asyncio.run(run_all(args))

    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n[已写入] {output_path.resolve()}")

    # 任一场景成功率 < 99% 且严格模式开启 -> 退出码 1
    if os.getenv("LOADTEST_STRICT") == "1":
        for s in report["scenarios"]:
            if s["success_rate"] < 0.99:
                return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
