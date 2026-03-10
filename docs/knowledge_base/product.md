# 产品介绍

## 什么是 Orange Red Bot？

Orange Red Bot 是一个基于 FastAPI 的现代化 Web 应用，提供用户管理、微信登录和 AI 智能对话等功能。

## 核心功能

### 1. 用户系统
- 用户注册与登录
- JWT Token 认证
- 微信登录集成
- 用户权限管理

### 2. AI 智能对话
- 基于 Kimi AI 的智能问答
- 支持多轮对话上下文
- 自动检索知识库文档
- 精准回答用户问题

### 3. 技术特性
- 异步架构（FastAPI + AsyncIO）
- MySQL 数据库（SQLAlchemy 2.0）
- Redis 缓存
- 结构化日志（structlog）
- RESTful API 设计

## 技术栈

| 组件 | 技术 |
|------|------|
| Web 框架 | FastAPI |
| 数据库 | MySQL + aiomysql |
| 缓存 | Redis |
| ORM | SQLAlchemy 2.0 |
| 认证 | JWT + bcrypt |
| AI | Kimi API |

## 快速开始

### 环境要求
- Python 3.12+
- MySQL 8.0+
- Redis 6.0+

### 安装步骤

1. 克隆项目
```bash
git clone <repository-url>
cd orange-red-bot
```

2. 创建虚拟环境
```bash
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate     # Windows
```

3. 安装依赖
```bash
pip install -e .
```

4. 配置环境变量
```bash
cp .env.example .env
# 编辑 .env 文件，配置数据库、Redis、Kimi API Key
```

5. 运行数据库迁移
```bash
alembic upgrade head
```

6. 启动服务
```bash
uvicorn app.main:app --reload
```

7. 访问 API 文档
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API 使用示例

### 创建 AI 对话会话
```bash
curl -X POST http://localhost:8000/api/v1/ai/sessions
```

响应：
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

### 发送消息
```bash
curl -X POST http://localhost:8000/api/v1/ai/sessions/{session_id}/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Orange Red Bot 有哪些功能？"}'
```

响应：
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_message": "Orange Red Bot 有哪些功能？",
  "ai_response": "根据知识库，Orange Red Bot 提供以下核心功能：\n1. 用户系统：支持注册登录、JWT认证、微信登录\n2. AI智能对话：基于Kimi AI的问答系统\n3. 技术特性：异步架构、MySQL数据库、Redis缓存等"
}
```

## 联系我们

如有问题，请联系开发团队。
