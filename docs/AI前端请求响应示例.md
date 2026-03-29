# 前端请求/响应示例

我给你按**前端实际接入流程**整理一版，可直接给前端同学用。

## 接口流程

- **1. 创建会话**
- **2. 首轮发送用户问题**
- **3. 后端返回（两种情况）**
  - **`status: completed`**：纯知识查询，AI 直接给出完整回答，流程结束
  - **`status: needs_confirmation`**：需要个性化建议，AI 给出简短分析并要求补充信息
- **4. （仅 needs_confirmation）前端收集补充信息**
- **5. 再次调用同一个 `/chat` 接口**
- **6. 后端返回最终答案**

---

# 1. 创建会话

## 请求

```http
POST /api/v1/ai/sessions
Authorization: Bearer {token}
```

## 响应

```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

---

# 2. 首轮对话

## 请求

```http
POST /api/v1/ai/sessions/{session_id}/chat
Authorization: Bearer {token}
Content-Type: application/json
```

```json
{
  "message": "橘小智，我这批果裂得厉害，还有些果没熟就掉了，是不是得病了？"
}
```

## 响应

```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_message": "橘小智，我这批果裂得厉害，还有些果没熟就掉了，是不是得病了？",
  "ai_response": "检测到您的树木可能存在裂果问题，需要了解更多信息才能给出准确方案。",
  "status": "needs_confirmation",
  "required_fields": ["age", "ext"],
  "optional_fields": ["image"]
}
```

## 前端处理方式

- **如果 `status === "needs_confirmation"`**
  - 展示 `ai_response`
  - 根据 `required_fields` 渲染必填项
  - 根据 `optional_fields` 渲染可选项
  - 引导用户继续补充信息
- **如果 `status === "completed"`**
  - 直接展示 `ai_response`，无需补充表单，流程结束

---

# 2.1 首轮直接完成（知识查询场景）

当用户提问属于纯知识性查询时，AI 直接给出完整回答，**不需要补充信息**。

## 响应示例

```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_message": "告诉我化橘红的药用功效",
  "ai_response": "化橘红味苦、辛，性温，归肺、脾经。主要功效：\n1. 理气宽中：用于脘腹胀满、嗳气恶心\n2. 燥湿化痰：适合寒咳白痰、慢性支气管炎\n3. 消食解腻：食积酒积、饭后消化不良\n...",
  "status": "completed",
  "required_fields": [],
  "optional_fields": []
}
```

---

# 3. 二轮补充信息

## 请求

```http
POST /api/v1/ai/sessions/{session_id}/chat
Authorization: Bearer {token}
Content-Type: application/json
```

```json
{
  "age": 5,
  "ext": "最近昼夜温差比较大，这两周雨水也多，果树在山坡地，裂果比例接近三成",
  "image": "https://example.com/orange-tree-001.jpg"
}
```

## 响应

```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_message": "age: 5\nimage: https://example.com/orange-tree-001.jpg\next: 最近昼夜温差大，这两周雨水也多，果树在山坡地，裂果比例接近三成",
  "ai_response": "根据你补充的信息，裂果更可能与近期降雨波动、昼夜温差和树体抗性有关，不一定是单一病害导致。建议你优先检查水分管理、钙硼营养补充情况，并排查是否存在病斑、流胶或虫害伤口。如果你愿意，我还可以继续给你细化成“排查步骤 + 防治方案 + 用药建议”。",
  "status": "completed",
  "required_fields": [],
  "optional_fields": []
}
```

## 前端处理方式

- **如果 `status === "completed"`**
  - 直接展示最终答案
  - 不再显示补充表单

---

# 4. 前端推荐判断逻辑

```ts
if (data.status === "needs_confirmation") {
  // 展示 AI 初步回复
  // 展示补充表单
}

if (data.status === "completed") {
  // 展示最终答案
}
```

---

# 5. TypeScript 类型示例

## 创建会话响应

```ts
type CreateSessionResponse = {
  session_id: string
}
```

## 聊天请求

```ts
type ChatRequest = {
  message?: string
  age?: number | string
  image?: string
  ext?: string
}
```

## 聊天响应

```ts
type ChatResponse = {
  session_id: string
  user_message: string
  ai_response: string
  status: "needs_confirmation" | "completed"
  required_fields: string[]
  optional_fields: string[]
}
```

---

# 6. 前端调用示例

## 创建会话

```ts
const sessionRes = await fetch("/api/v1/ai/sessions", {
  method: "POST",
  headers: {
    Authorization: `Bearer ${token}`
  }
})

const { session_id } = await sessionRes.json()
```

## 首轮提问

```ts
const firstRes = await fetch(`/api/v1/ai/sessions/${session_id}/chat`, {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
    Authorization: `Bearer ${token}`
  },
  body: JSON.stringify({
    message: "橘小智，我这批果裂得厉害，还有些果没熟就掉了，是不是得病了？"
  })
})

const firstData = await firstRes.json()
```

## 二轮补充信息

```ts
const secondRes = await fetch(`/api/v1/ai/sessions/${session_id}/chat`, {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
    Authorization: `Bearer ${token}`
  },
  body: JSON.stringify({
    age: 5,
    ext: "最近昼夜温差比较大，这两周雨水也多，果树在山坡地，裂果比例接近三成",
    image: "https://example.com/orange-tree-001.jpg"
  })
})

const secondData = await secondRes.json()
```

---

# 7. 异常情况

## 未创建确认流程，直接传补充信息

### 请求

```json
{
  "age": 5,
  "ext": "直接补充"
}
```

### 响应

```json
{
  "detail": "当前会话没有待补充的确认请求"
}
```

状态码：

```http
400
```

## 补充信息缺少必填字段

### 请求

```json
{
  "age": 5
}
```

### 响应

```http
422 Unprocessable Entity
```

---

# 8. 流式接口（SSE）

> 推荐使用流式接口，用户体验更好，AI 回复会逐字显示。

## 接口地址

```http
POST /api/v1/ai/sessions/{session_id}/chat/stream
Authorization: Bearer {token}
Content-Type: application/json
```

请求体与非流式 `/chat` 接口完全一致。

## SSE 事件类型

| 事件名 | 说明 | data 格式 |
|--------|------|----------|
| `metadata` | 元数据，流开始时发送 | `{"session_id", "user_message", "status", "required_fields", "optional_fields"}` |
| `delta` | AI 回复内容片段 | `{"content": "片段文本"}` |
| `suffix` | 确认提示后缀（仅 needs_confirmation 时） | `{"content": "确认提示文本"}` |
| `done` | 流结束 | `{"status": "needs_confirmation" \| "completed"}` |
| `error` | 错误 | `{"error": "错误信息"}` |

## 首轮对话（流式）响应示例 — needs_confirmation

```text
event: metadata
data: {"session_id":"550e8400-...","user_message":"橘小智，我这批果裂得厉害","status":"needs_confirmation","required_fields":["age","ext"],"optional_fields":["image"]}

event: delta
data: {"content":"检测到您的树木可能存在裂果问题，需要了解更多信息才能给出准确方案。"}

event: suffix
data: {"content":"\n为了提供更精准的方案，请先完善以下关键信息：\n1. age：用户年龄\n2. ext：额外补充描述\n3. image：图片信息（可选）\n请按 JSON 形式继续提交"}

event: done
data: {"status":"needs_confirmation"}
```

## 首轮对话（流式）响应示例 — completed（知识查询直接完成）

```text
event: metadata
data: {"session_id":"550e8400-...","user_message":"告诉我化橘红的药用功效","status":"completed","required_fields":[],"optional_fields":[]}

event: delta
data: {"content":"化橘红味苦、辛，性温，归肺、脾经。主要功效：\n1. 理气宽中\n2. 燥湿化痰\n3. 消食解腻..."}

event: done
data: {"status":"completed"}
```

> **注意**：首轮 `delta` 为一次性整块推送（非逐字流式），因为后端需要完整生成后才能判断是否需要补充信息。仅二轮（completed 流程）才有逐字流式效果。

## 二轮补充信息（流式）响应示例

```text
event: metadata
data: {"session_id":"550e8400-...","user_message":"age: 5\next: 最近昼夜温差大","status":"completed","required_fields":[],"optional_fields":[]}

event: delta
data: {"content":"根据你"}

event: delta
data: {"content":"补充的信息，"}

event: delta
data: {"content":"裂果更可能与近期降雨波动有关..."}

event: done
data: {"status":"completed"}
```

## 前端接入示例（fetch + ReadableStream）

```ts
async function chatStream(sessionId: string, body: ChatRequest) {
  const response = await fetch(`/api/v1/ai/sessions/${sessionId}/chat/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(body),
  })

  const reader = response.body!.getReader()
  const decoder = new TextDecoder()
  let buffer = ""

  while (true) {
    const { done, value } = await reader.read()
    if (done) break

    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split("\n")
    buffer = lines.pop() || ""

    let eventName = ""
    for (const line of lines) {
      if (line.startsWith("event: ")) {
        eventName = line.slice(7)
      } else if (line.startsWith("data: ")) {
        const data = JSON.parse(line.slice(6))
        switch (eventName) {
          case "metadata":
            // 初始化元数据：data.status, data.required_fields 等
            break
          case "delta":
            // 追加显示 AI 回复片段：data.content
            appendToDisplay(data.content)
            break
          case "suffix":
            // 追加确认提示文本：data.content
            appendToDisplay(data.content)
            break
          case "done":
            // 流结束，data.status 为最终状态
            if (data.status === "needs_confirmation") {
              showConfirmationForm()
            }
            break
          case "error":
            // 错误处理：data.error
            showError(data.error)
            break
        }
      }
    }
  }
}
```

---

# 9. 给前端的接入建议

- **首轮只传 `message`**
- **当返回 `needs_confirmation` 时，再弹出补充表单**
- **补充表单提交时不要再传 `message`**
- **直接传**
  - `age`
  - `ext`
  - `image` 可选

---

# 10. 一个你可能还想顺手优化的点

现在后端字段名还是：

- `age`
- `image`
- `ext`

如果你这个场景已经偏农业诊断，前端展示时建议做一层中文映射：

- **`age` -> 树龄 / 果树年龄**
- **`image` -> 病害图片**
- **`ext` -> 补充描述**

如果你愿意，我下一步可以直接帮你再整理一版：

- **给前端的接口文档版**
- 或 **UniApp / Vue / React 的实际页面交互示例**  

# 总结

前端现在按**创建会话 -> 首轮 `message` -> 收到 `needs_confirmation` -> 补充 `age/ext/image` -> 收到 `completed`** 这套流程接就可以。