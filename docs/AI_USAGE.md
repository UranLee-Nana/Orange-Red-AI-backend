# AI 功能使用说明

## 功能概述

本项目集成了 Kimi AI，提供基于本地知识库的智能问答功能。支持多轮对话、自动文档检索、上下文记忆等特性。

## 架构设计

```
用户提问
  ↓
检索相关文档（TF-IDF）
  ↓
加载历史对话（Redis）
  ↓
拼接 Prompt（系统提示 + 文档 + 历史 + 问题）
  ↓
调用 Kimi API
  ↓
保存对话历史
  ↓
返回 AI 回复
```

## 核心特性

### 1. 文档检索
- **算法**：TF-IDF（词频-逆文档频率）
- **检索数量**：Top-3 相关文档
- **支持格式**：Markdown (.md)
- **加载时机**：服务启动时自动加载

### 2. 多轮对话
- **上下文保留**：最近 5 轮对话
- **存储方式**：Redis（session_id → 对话历史）
- **过期时间**：1 小时（3600 秒）
- **会话管理**：支持创建、查询、清除

### 3. Prompt 构建
```
系统提示（角色定义 + 规则）
  +
知识库文档（检索到的相关内容）
  +
历史对话（最近 5 轮）
  +
当前用户问题
```

## API 接口

### 1. 创建会话
```http
POST /api/v1/ai/sessions
```

**响应**：
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

### 2. 发送消息
```http
POST /api/v1/ai/sessions/{session_id}/chat
Content-Type: application/json

{
  "message": "你的问题"
}
```

**响应**：
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_message": "你的问题",
  "ai_response": "AI 的回复"
}
```

### 3. 查询历史
```http
GET /api/v1/ai/sessions/{session_id}/history
```

**响应**：
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "messages": [
    {"role": "user", "content": "第一个问题"},
    {"role": "assistant", "content": "第一个回答"},
    {"role": "user", "content": "第二个问题"},
    {"role": "assistant", "content": "第二个回答"}
  ]
}
```

### 4. 清除会话
```http
DELETE /api/v1/ai/sessions/{session_id}
```

**响应**：
```json
{
  "message": "会话已清除"
}
```

## 使用示例

### Python 示例
```python
import httpx

BASE_URL = "http://localhost:8000/api/v1"

async def chat_example():
    async with httpx.AsyncClient() as client:
        # 1. 创建会话
        resp = await client.post(f"{BASE_URL}/ai/sessions")
        session_id = resp.json()["session_id"]

        # 2. 发送消息
        resp = await client.post(
            f"{BASE_URL}/ai/sessions/{session_id}/chat",
            json={"message": "Orange Red Bot 有哪些功能？"}
        )
        print(resp.json()["ai_response"])

        # 3. 继续对话（带上下文）
        resp = await client.post(
            f"{BASE_URL}/ai/sessions/{session_id}/chat",
            json={"message": "如何使用微信登录？"}
        )
        print(resp.json()["ai_response"])

        # 4. 查询历史
        resp = await client.get(f"{BASE_URL}/ai/sessions/{session_id}/history")
        print(resp.json()["messages"])
```

### cURL 示例
```bash
# 1. 创建会话
SESSION_ID=$(curl -s -X POST http://localhost:8000/api/v1/ai/sessions | jq -r '.session_id')

# 2. 发送消息
curl -X POST "http://localhost:8000/api/v1/ai/sessions/$SESSION_ID/chat" \
  -H "Content-Type: application/json" \
  -d '{"message": "介绍一下这个项目"}'

# 3. 查询历史
curl "http://localhost:8000/api/v1/ai/sessions/$SESSION_ID/history"

# 4. 清除会话
curl -X DELETE "http://localhost:8000/api/v1/ai/sessions/$SESSION_ID"
```

## 配置说明

### 环境变量
在 `.env` 文件中配置：

```env
# Kimi AI 配置
KIMI_API_KEY=your-kimi-api-key-here          # 必填：Kimi API 密钥
KIMI_API_BASE=https://api.moonshot.cn/v1    # API 地址
KIMI_MODEL=moonshot-v1-8k                    # 模型名称
KIMI_MAX_TOKENS=2000                         # 最大生成 token 数
KIMI_TEMPERATURE=0.7                         # 温度参数（0-1）

# AI 文档配置
DOCS_DIR=docs/knowledge_base                 # 文档目录
AI_CONVERSATION_HISTORY_LIMIT=5              # 保留对话轮数
AI_CONVERSATION_TTL=3600                     # 会话过期时间（秒）
```

### 获取 Kimi API Key
1. 访问 [Kimi 开放平台](https://platform.moonshot.cn/)
2. 注册并登录账号
3. 创建 API Key
4. 复制到 `.env` 文件

## 知识库管理

### 添加文档
1. 在 `docs/knowledge_base/` 目录下创建 `.md` 文件
2. 使用标准 Markdown 格式编写
3. 建议添加 `# 标题` 作为文档标题
4. 重启服务自动加载

### 文档格式建议
```markdown
# 文档标题

## 章节 1
内容...

## 章节 2
内容...

### 子章节
详细内容...
```

### 文档规范
- 单个文档不超过 5000 字
- 内容清晰、结构化
- 避免冗余信息
- 使用标准 Markdown 语法
- 代码块使用 ``` 包裹

## 性能优化

### 文档检索优化
- 文档总数 < 50：当前方案足够
- 文档总数 50-200：考虑增加缓存
- 文档总数 > 200：升级到向量数据库（Milvus/Qdrant）

### Token 优化
- 每个文档截取前 1000 字
- 只检索 Top-3 相关文档
- 历史对话限制 5 轮
- 总 Prompt 控制在 4000 tokens 以内

### Redis 优化
- 会话自动过期（1 小时）
- 定期清理无效会话
- 考虑使用 Redis 集群

## 故障排查

### 问题 1：文档未加载
**现象**：AI 回答不包含知识库内容

**排查**：
1. 检查 `DOCS_DIR` 配置是否正确
2. 确认文档目录存在且有 `.md` 文件
3. 查看启动日志是否有加载错误
4. 检查文件编码是否为 UTF-8

### 问题 2：Kimi API 调用失败
**现象**：返回 500 错误

**排查**：
1. 检查 `KIMI_API_KEY` 是否配置
2. 测试网络连接到 `api.moonshot.cn`
3. 查看详细错误日志
4. 确认 API Key 是否有效且有余额

### 问题 3：会话丢失
**现象**：查询历史返回空

**排查**：
1. 检查 Redis 连接是否正常
2. 确认会话是否超过 TTL（1 小时）
3. 检查 session_id 是否正确
4. 查看 Redis 中的 key：`ai:session:{session_id}`

### 问题 4：回答不准确
**优化方向**：
1. 完善知识库文档内容
2. 调整检索算法参数
3. 优化 Prompt 模板
4. 增加文档数量和质量

## 扩展方向

### 1. 升级到 RAG（向量检索）
```python
# 使用 Embedding + 向量数据库
from sentence_transformers import SentenceTransformer
import qdrant_client

# 文档向量化
model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
embeddings = model.encode(documents)

# 存储到 Qdrant
client = qdrant_client.QdrantClient("localhost", port=6333)
client.upsert(collection_name="docs", points=embeddings)

# 检索
query_vector = model.encode(user_query)
results = client.search(collection_name="docs", query_vector=query_vector, limit=3)
```

### 2. 流式响应
```python
# 支持 SSE（Server-Sent Events）
async def chat_stream(session_id: str, message: str):
    async for chunk in kimi_client.chat_stream(messages):
        yield f"data: {chunk}\n\n"
```

### 3. 多模态支持
- 支持图片问答
- 支持 PDF 文档解析
- 支持表格数据查询

### 4. 用户个性化
- 基于用户历史偏好调整回答风格
- 支持自定义 Prompt 模板
- 记录用户反馈优化检索

## 最佳实践

1. **文档组织**：按主题分类，避免单个文档过大
2. **会话管理**：及时清理无用会话，节省 Redis 内存
3. **错误处理**：捕获 API 异常，提供友好错误提示
4. **日志记录**：记录每次对话的检索结果和耗时
5. **监控告警**：监控 API 调用成功率和响应时间

## 参考资料

- [Kimi API 文档](https://platform.moonshot.cn/docs)
- [FastAPI 官方文档](https://fastapi.tiangolo.com/)
- [Redis 异步客户端](https://redis.readthedocs.io/en/stable/examples/asyncio_examples.html)
