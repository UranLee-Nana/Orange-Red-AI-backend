# AI 历史记录接口使用说明

> 本文档描述 AI 模块中用于**获取历史信息**的三个接口：会话列表、会话详情、对话历史。
> 所有接口均需携带 `Authorization: Bearer {token}` 请求头。

---

## 接口总览

| 接口 | 方法 | 路径 | 说明 |
|------|------|------|------|
| 获取会话列表 | GET | `/api/v1/ai/sessions` | 分页获取当前用户的所有会话 |
| 获取会话详情 | GET | `/api/v1/ai/sessions/{session_id}` | 获取指定会话的元数据 + 完整对话历史 |
| 获取对话历史 | GET | `/api/v1/ai/sessions/{session_id}/history` | 仅获取消息列表，不含元数据 |

---

## 1. 获取会话列表

### 请求

```http
GET /api/v1/ai/sessions?page=1&page_size=20
Authorization: Bearer {token}
```

### Query 参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `page` | number | 否 | `1` | 页码，最小值 1 |
| `page_size` | number | 否 | `20` | 每页数量，范围 1~100 |
| `days` | number | 否 | 不传则全部 | 仅返回最近 N 天内有更新的会话，范围 1~365 |

### 响应

```json
{
  "total": 3,
  "page": 1,
  "page_size": 20,
  "items": [
    {
      "session_id": "550e8400-e29b-41d4-a716-446655440000",
      "title": "橘小智，我这批果裂得厉害",
      "created_at": 1742400000,
      "updated_at": 1742403600,
      "message_count": 4
    },
    {
      "session_id": "661f9511-f30c-52e5-b827-557766551111",
      "title": "叶子发黄是什么原因",
      "created_at": 1742300000,
      "updated_at": 1742300800,
      "message_count": 2
    }
  ]
}
```

### 响应字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `total` | number | 当前用户的会话总数 |
| `page` | number | 当前页码 |
| `page_size` | number | 每页数量 |
| `items` | array | 会话列表，按更新时间**倒序**排列 |
| `items[].session_id` | string | 会话 ID（UUID） |
| `items[].title` | string | 会话标题（取首条用户消息的前缀） |
| `items[].created_at` | number | 创建时间（Unix 时间戳，秒） |
| `items[].updated_at` | number | 最后更新时间（Unix 时间戳，秒） |
| `items[].message_count` | number | 该会话的消息总条数 |

### TypeScript 类型

```ts
type SessionItem = {
  session_id: string
  title: string
  created_at: number
  updated_at: number
  message_count: number
}

type SessionListResponse = {
  total: number
  page: number
  page_size: number
  items: SessionItem[]
}
```

### 前端调用示例

```ts
async function getSessions(page = 1, pageSize = 20): Promise<SessionListResponse> {
  const res = await fetch(
    `/api/v1/ai/sessions?page=${page}&page_size=${pageSize}`,
    {
      headers: { Authorization: `Bearer ${token}` },
    }
  )
  return res.json()
}
```

---

## 2. 获取会话详情

返回指定会话的**元数据 + 完整对话历史**，适合打开历史记录页面时使用。

### 请求

```http
GET /api/v1/ai/sessions/{session_id}
Authorization: Bearer {token}
```

### 路径参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `session_id` | string | 是 | 会话 ID（UUID） |

### 响应

```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "橘小智，我这批果裂得厉害",
  "created_at": 1742400000,
  "updated_at": 1742403600,
  "message_count": 4,
  "messages": [
    {
      "role": "user",
      "content": "橘小智，我这批果裂得厉害，还有些果没熟就掉了，是不是得病了？"
    },
    {
      "role": "assistant",
      "content": "检测到您的树木可能存在裂口问题。为了提供更精准的方案，请先完善以下关键信息：\n1. age：用户年龄\n2. ext：额外补充描述\n3. image：图片信息（可选）"
    },
    {
      "role": "user",
      "content": "age: 5\nimage: https://example.com/orange-tree-001.jpg\next: 最近昼夜温差比较大，这两周雨水也多，果树在山坡地，裂果比例接近三成"
    },
    {
      "role": "assistant",
      "content": "根据你补充的信息，裂果更可能与近期降雨波动、昼夜温差和树体抗性有关..."
    }
  ]
}
```

### 响应字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `session_id` | string | 会话 ID |
| `title` | string | 会话标题 |
| `created_at` | number | 创建时间（Unix 时间戳，秒） |
| `updated_at` | number | 最后更新时间（Unix 时间戳，秒） |
| `message_count` | number | 消息总条数 |
| `messages` | array | 完整对话历史，按时间**正序**排列 |
| `messages[].role` | string | 角色：`user` / `assistant` |
| `messages[].content` | string | 消息内容 |

### 错误响应

```http
404 Not Found
```

```json
{
  "detail": "会话不存在或无权访问"
}
```

> 会话不存在，或该会话不属于当前登录用户时，均返回 404。

### TypeScript 类型

```ts
type MsgType = "text" | "confirmation_request" | "confirmation_reply"

type MessageItem = {
  role: "user" | "assistant"
  content: string
  msg_type: MsgType
}

type SessionDetailResponse = {
  session_id: string
  title: string
  created_at: number
  updated_at: number
  message_count: number
  messages: MessageItem[]
}
```

### 前端调用示例

```ts
async function getSessionDetail(sessionId: string): Promise<SessionDetailResponse> {
  const res = await fetch(`/api/v1/ai/sessions/${sessionId}`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  if (res.status === 404) throw new Error("会话不存在")
  return res.json()
}
```

---

## 3. 获取对话历史

仅返回**消息列表**，不含会话元数据（标题、时间等）。适合只需要渲染聊天气泡的场景。

### 请求

```http
GET /api/v1/ai/sessions/{session_id}/history
Authorization: Bearer {token}
```

### 路径参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `session_id` | string | 是 | 会话 ID（UUID） |

### 响应

```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "messages": [
    {
      "role": "user",
      "content": "橘小智，我这批果裂得厉害，还有些果没熟就掉了，是不是得病了？",
      "msg_type": "text"
    },
    {
      "role": "assistant",
      "content": "检测到您的树木可能存在裂口问题...",
      "msg_type": "confirmation_request"
    },
    {
      "role": "user",
      "content": "age: 5\next: 最近昼夜温差比较大，这两周雨水也多",
      "msg_type": "confirmation_reply"
    },
    {
      "role": "assistant",
      "content": "根据你补充的信息，裂果更可能与近期降雨波动有关...",
      "msg_type": "text"
    }
  ]
}
```

### 响应字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `session_id` | string | 会话 ID |
| `messages` | array | 消息列表，按时间**正序**排列 |
| `messages[].role` | string | 角色：`user` / `assistant` |
| `messages[].content` | string | 消息内容 |
| `messages[].msg_type` | string | 消息类型，见下表 |

**`msg_type` 取值说明**

| 值 | 说明 |
|----|------|
| `text` | 普通对话消息 |
| `confirmation_request` | AI 请求补充信息（`assistant` 消息），历史中应渲染为**确认卡片入口** |
| `confirmation_reply` | 用户提交的补充信息（`user` 消息），历史中应渲染为**补充信息卡片** |

### 错误响应

```http
404 Not Found
```

```json
{
  "detail": "会话不存在或无权访问"
}
```

### TypeScript 类型

```ts
type HistoryResponse = {
  session_id: string
  messages: MessageItem[]
}
```

### 前端调用示例

```ts
async function getHistory(sessionId: string): Promise<HistoryResponse> {
  const res = await fetch(`/api/v1/ai/sessions/${sessionId}/history`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  if (res.status === 404) throw new Error("会话不存在")
  return res.json()
}
```

---

## 4. 接口选型建议

| 场景 | 推荐接口 |
|------|---------|
| 渲染历史会话列表（侧边栏/历史页） | `GET /sessions` |
| 点击某条历史，恢复完整聊天界面 | `GET /sessions/{session_id}` |
| 仅重新渲染聊天气泡（不需要标题等） | `GET /sessions/{session_id}/history` |

> **推荐：** 打开历史聊天页时优先使用「获取会话详情」接口，一次请求同时拿到元数据和消息列表，减少请求次数。

---

## 5. 进入 AI 页面自动加载近三天聊天记录

> 推荐在用户打开 AI 页面时，直接请求最近 3 天的会话列表并展示，无需用户手动翻阅历史记录。

### 请求

```http
GET /api/v1/ai/sessions?days=3&page=1&page_size=20
Authorization: Bearer {token}
```

### 前端调用示例

```ts
async function loadRecentSessions() {
  const res = await fetch(
    `/api/v1/ai/sessions?days=3&page=1&page_size=20`,
    { headers: { Authorization: `Bearer ${token}` } }
  )
  return res.json()
}
```

### 完整页面初始化示例

```ts
async function initAIPage() {
  const data = await loadRecentSessions()

  if (data.items.length === 0) {
    // 近三天没有会话，直接展示新建对话界面
    showNewChatView()
    return
  }

  // 渲染近三天的会话列表
  renderSessionList(data.items)

  // 自动打开最近一条会话
  const latest = data.items[0]
  const detail = await getSessionDetail(latest.session_id)
  openChatView(detail)
}
```

### 加载更多（用户手动翻历史）

如果用户需要查看三天前的记录，去掉 `days` 参数，改为普通分页加载：

```ts
let page = 1
let hasMore = true

async function loadMoreHistory() {
  if (!hasMore) return

  const data = await fetch(
    `/api/v1/ai/sessions?page=${page}&page_size=20`,
    { headers: { Authorization: `Bearer ${token}` } }
  ).then(r => r.json())

  renderSessionList(data.items)
  hasMore = page * data.page_size < data.total
  page++
}
```

## 6. 分页加载示例（会话列表）

```ts
const PAGE_SIZE = 20

let page = 1
let hasMore = true

async function loadMore() {
  if (!hasMore) return

  const data = await getSessions(page, PAGE_SIZE)
  renderList(data.items)

  hasMore = page * PAGE_SIZE < data.total
  page++
}
```

---

## 6. 渲染聊天气泡示例

根据 `msg_type` 渲染不同 UI 组件，还原历史对话中的确认卡片：

```ts
async function openHistoryChat(sessionId: string) {
  const detail = await getSessionDetail(sessionId)

  // 渲染标题
  setTitle(detail.title)

  // 渲染消息列表
  for (const msg of detail.messages) {
    switch (msg.msg_type) {
      case "text":
        if (msg.role === "user") {
          renderUserBubble(msg.content)
        } else {
          renderAIBubble(msg.content)
        }
        break

      case "confirmation_request":
        // AI 请求补充信息时的气泡（历史回放，只读展示）
        renderAIConfirmationCard(msg.content)
        break

      case "confirmation_reply":
        // 用户当时提交的补充信息卡片（历史回放，只读展示）
        renderUserConfirmationReplyCard(msg.content)
        break
    }
  }
}
```

**`msg_type` 与 UI 组件对应关系**

| `msg_type` | `role` | UI 组件 |
|---|---|---|
| `text` | `user` | 普通用户气泡 |
| `text` | `assistant` | 普通 AI 气泡 |
| `confirmation_request` | `assistant` | AI 确认请求卡片（历史只读） |
| `confirmation_reply` | `user` | 用户补充信息卡片（历史只读，可展示 age/ext/image） |

---

## 7. 时间戳格式化

后端返回的 `created_at` / `updated_at` 均为 **Unix 时间戳（秒）**，前端需乘以 1000 转为毫秒：

```ts
function formatTime(timestamp: number): string {
  return new Date(timestamp * 1000).toLocaleString("zh-CN")
}
```
