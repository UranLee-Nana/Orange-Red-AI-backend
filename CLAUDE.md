# CLAUDE.md — orange-red-bot 项目规范

##

每次进行工作前都要称作我为小跃。

## 项目概览

FastAPI 异步 Web 应用，Python 3.12+，MySQL + Redis，遵循分层架构。

技术栈：

| 层面 | 选型 |
|------|------|
| Web 框架 | FastAPI |
| ORM | SQLAlchemy 2.0（AsyncSession） |
| DB 驱动 | aiomysql（MySQL） |
| 缓存 | redis.asyncio（Redis） |
| 配置 | pydantic-settings |
| 日志 | structlog（JSON） |
| 认证 | JWT（python-jose）+ bcrypt |
| 迁移 | Alembic |
| 测试 | pytest + httpx.AsyncClient |
| Lint | ruff（lint + format） |
| 类型检查 | mypy strict |

## 项目结构

```
app/
  main.py                 # 入口：创建 app、挂载 router、中间件
  core/
    config.py             # 配置（pydantic-settings，环境变量）
    logging.py            # structlog 结构化日志
    security.py           # JWT / 密码哈希（bcrypt）
    exceptions.py         # BusinessError + 全局 exception handler
  api/
    deps.py               # 全局依赖：get_db / get_current_user / require_admin
    v1/
      router.py           # v1 聚合路由
      endpoints/          # 各资源路由模块
  schemas/                # Pydantic 模型（请求/响应 DTO）
  models/                 # SQLAlchemy ORM 模型
  services/               # 业务逻辑层
  repositories/           # 数据访问层（CRUD / 查询封装）
  db/
    session.py            # AsyncSession / Engine（MySQL + aiomysql）
    redis.py              # Redis 异步客户端
    migrations/           # Alembic 迁移
  middleware/             # 自定义中间件（request_id, logging）
  utils/                  # 工具函数
tests/                    # pytest 测试
```

## 分层原则

```
Request → API(endpoints) → Service → Repository → DB
                                   → Redis
```

- **API 层（endpoints）**：只做协议层 — 参数校验、状态码、鉴权依赖、调用 service。禁止写业务逻辑。
- **Service 层**：领域/业务规则，事务边界以 service 方法为单位。可调用多个 repository。
- **Repository 层**：纯数据访问（单表 CRUD / 查询封装），不做跨表业务规则。
- **Schema 层**：请求/响应分离，不暴露内部字段。

## API 设计

- 统一前缀：`/api/v1`，版本通过路径管理，便于并行维护。
- 资源命名用复数：`/users`, `/orders`。
- HTTP 方法语义严格：
  - `GET` 查询 / `POST` 新建 / `PUT` 全量更新 / `PATCH` 部分更新 / `DELETE` 删除。
- 分页：`page` + `page_size`（或 `cursor` + `limit`）。
- 排序：`sort=created_at,-id`（`-` 前缀表示降序）。
- 过滤：`status=active&from=2024-01-01&to=2024-12-31`。

## Pydantic Schema 规范

命名约定：

| 用途 | 命名 | 示例 |
|------|------|------|
| 创建请求 | `XxxCreate` | `UserCreate` |
| 更新请求 | `XxxUpdate` | `UserUpdate` |
| 单条响应 | `XxxOut` | `UserOut` |
| 详情响应 | `XxxDetailOut` | `UserDetailOut` |
| 列表响应 | `ListOut[T]` | 含 `total / page / page_size / items` |

规则：
- 所有接口声明 `response_model=...`，开启 `response_model_exclude_none=True`。
- 字段命名 `snake_case`，对外兼容可用 `alias`。
- 禁止暴露 `password_hash`、内部状态等敏感字段。

## 路由规范

- 每个资源一个 router：`APIRouter(prefix="/xxx", tags=["Xxx"])`。
- 每个接口写 `summary`、`description`、`responses`（关键错误码）。
- 路由层不写复杂逻辑，只做输入/输出与调用 service。

## 依赖注入

- DB 会话、Redis、当前用户、权限校验都做成依赖，集中放在 `api/deps.py`。
- 命名统一：`get_db()` / `get_redis()` / `get_current_user()` / `require_admin()`。
- 禁止在路由函数里手写鉴权/建连逻辑。

## 异步规范

- 全栈异步：AsyncSQLAlchemy + aiomysql + redis.asyncio + `async def`。
- 禁止在 `async def` 中直接调用阻塞 IO（同步 requests、同步数据库等）。
- 若必须调用同步代码，使用 `asyncio.to_thread()`。

## 数据库与 Redis

### MySQL
- 事务边界：以 service 方法为单位。
- Repository 只做数据访问，不做跨表业务规则。
- 迁移统一用 Alembic，禁止手改线上库结构不留 migration。
- 避免 N+1：必要时用 `selectinload` / `joinedload`。

### Redis
- 客户端：`app/db/redis.py`，使用 `redis.asyncio`，开启 `decode_responses=True`。
- 用途：缓存、会话、分布式锁、限流计数等。
- Key 命名规范：`{业务}:{资源}:{id}`，如 `cache:user:123`、`session:{token}`。
- 所有 key 必须设置 TTL，禁止无过期时间的缓存。

## 错误处理

- 业务异常：`BusinessError(code, message, status_code)`。
- 标准 HTTP 异常：404/401/403/422 用 `HTTPException`。
- 统一错误响应格式：
  ```json
  {"error": {"code": "USER_NOT_FOUND", "message": "用户不存在"}}
  ```
- 禁止将内部堆栈返回客户端，详细堆栈进日志。

## 日志与可观测性

- 结构化 JSON 日志（structlog），包含 `request_id`、`path`、`method`、`status`、`latency`。
- `RequestIdMiddleware` 注入 `X-Request-ID`（上游没传则生成 UUID）。
- 对外部依赖（DB / Redis / HTTP）记录耗时与错误率。
- 生产建议接入 OpenTelemetry（trace / metrics / logs）。

## 安全规范

- 密码只存 hash（bcrypt），使用 `app/core/security.py`。
- JWT Token 有过期时间，通过 `SECRET_KEY` 签名，支持刷新策略。
- 权限模型通过依赖封装（`require_admin` 等），RBAC 明确。
- 输入校验依赖 Pydantic + 限制长度/正则/枚举。
- CORS 按环境配置，生产环境限制 origins。
- CSRF：若使用 Cookie 体系则启用。
- Rate limit：网关或中间件按场景启用。
- 禁止在日志中打印密码、token、身份证等敏感信息。

## 配置与环境

- 只通过环境变量 / `.env` 文件注入配置，禁止硬编码。
- 配置类：`app/core/config.py` → `Settings`（pydantic-settings）。
- 按环境分层：dev / staging / prod。
- 机密使用 Secret 管理（KMS / Vault）。
- `.env` 不入库，`.env.example` 作为模板。

## 测试规范

- 单元测试：service / repository 层为主（mock 外部依赖）。
- 接口测试：`httpx.AsyncClient` + `ASGITransport`。
- 测试数据：工厂 / fixture（固定可复现）。
- 覆盖率门槛 80%，CI 强制执行。
- 运行测试：`pytest --cov=app tests/`。

## 代码质量

- 强类型：补齐类型标注，使用 mypy strict 模式。
- 格式化：`ruff format`。
- Lint：`ruff check`（含 import sorting）。
- 命名风格：PEP 8（`snake_case` 函数/变量，`PascalCase` 类）。
- PR 必须包含：变更说明、测试说明、风险点。

## OpenAPI 文档

- 每个接口写 `summary`、请求/响应模型、`examples`。
- dev 环境开放 `/docs`（Swagger）和 `/redoc`。
- 生产环境关闭或加鉴权。

## 部署

- 生产：`gunicorn -k uvicorn.workers.UvicornWorker app.main:app`。
- 健康检查：
  - `/healthz` — 基础存活探针。
  - `/readyz` — 依赖就绪探针（DB / Redis 连通性）。
- 配置超时、最大连接、worker 数量、日志级别。

## 项目初始化

### 1. 环境准备

```bash
# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境（Windows）
.venv\Scripts\activate

# 激活虚拟环境（Linux/Mac）
source .venv/bin/activate

# 安装依赖
pip install -e .
```

### 2. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件，配置数据库和 Redis 连接
```

### 3. 创建数据库

```bash
# 连接 MySQL 创建数据库
mysql -u root -p

# 在 MySQL 中执行
CREATE DATABASE orange_red_bot CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 4. 运行数据库迁移

```bash
# 查看当前迁移状态
alembic current

# 执行迁移（创建表结构）
alembic upgrade head

# 回滚迁移
alembic downgrade -1

# 自动生成新迁移（检测模型变更）
alembic revision --autogenerate -m "描述"
```

### 5. 启动服务

```bash
# 开发模式（热重载）
uvicorn app.main:app --reload

# 访问 API 文档
# Swagger UI: http://localhost:8000/docs
# ReDoc: http://localhost:8000/redoc

# 健康检查
curl http://localhost:8000/healthz
curl http://localhost:8000/readyz
```

## 常用命令

```bash
# 开发
uvicorn app.main:app --reload

# 测试
pytest --cov=app tests/

# Lint & Format
ruff check . --fix
ruff format .

# 类型检查
mypy app/

# 数据库迁移
alembic current                              # 查看当前版本
alembic upgrade head                         # 升级到最新版本
alembic downgrade -1                         # 回滚一个版本
alembic revision --autogenerate -m "描述"    # 自动生成迁移
alembic history                              # 查看迁移历史
```

## 禁止事项速查

| 禁止 | 原因 |
|------|------|
| 路由层写业务逻辑 | 违反分层，难以测试 |
| `async def` 中调用阻塞 IO | 阻塞事件循环 |
| 手改线上库结构不留 migration | 无法回滚、无法追溯 |
| 暴露 `password_hash` 等内部字段 | 安全风险 |
| 返回内部堆栈给客户端 | 信息泄露 |
| 日志打印密码/token/敏感信息 | 安全风险 |
| 硬编码配置（密钥、连接串等） | 环境不可移植 |
| Redis key 不设 TTL | 内存泄漏 |
| 路由函数里手写鉴权/建连 | 应使用依赖注入 |
