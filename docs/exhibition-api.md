# 展厅动态模块接口文档

> 基础路径：`/api/v1/exhibitions`  
> 认证方式：Bearer Token（Header `Authorization: Bearer <token>`）

---

## 1. 创建展厅动态

**POST** `/api/v1/exhibitions`

### 认证
必须登录

### 请求体 (JSON)

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `title` | string | ✅ | 动态标题，1-200 字符 |
| `content` | string | ✅ | 动态正文，不能为空 |

### 请求示例

```json
{
  "title": "2024 化州橘红文化展正式开幕",
  "content": "今日，化州橘红文化展在化州市展览馆盛大开幕，现场吸引客商逾千人。"
}
```

### 响应示例 (200)

```json
{
  "id": 1,
  "title": "2024 化州橘红文化展正式开幕",
  "content": "今日，化州橘红文化展在化州市展览馆盛大开幕，现场吸引客商逾千人。",
  "author_id": 5,
  "author": {
    "id": 5,
    "nickname": "展厅小橘",
    "avatar_url": "https://example.com/avatar.png"
  },
  "like_count": 0,
  "favorite_count": 0,
  "comment_count": 0,
  "view_count": 0,
  "is_liked": false,
  "is_favorited": false,
  "created_at": "2025-03-25T07:00:00",
  "updated_at": "2025-03-25T07:00:00"
}
```

---

## 2. 获取展厅动态列表

**GET** `/api/v1/exhibitions`

### 认证
可选（登录后返回当前用户的点赞/收藏状态）

### Query 参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `page` | int | 否 | 1 | 页码，≥1 |
| `page_size` | int | 否 | 20 | 每页数量，1-100 |
| `author_id` | int | 否 | — | 按作者ID筛选 |

### 请求示例

```
GET /api/v1/exhibitions?page=1&page_size=10&author_id=5
```

### 响应示例 (200)

```json
{
  "total": 5,
  "page": 1,
  "page_size": 10,
  "items": [
    {
      "id": 1,
      "title": "2024 化州橘红文化展正式开幕",
      "content": "今日，化州橘红文化展在化州市展览馆盛大开幕，现场吸引客商逾千人。",
      "author_id": 5,
      "author": {
        "id": 5,
        "nickname": "展厅小橘",
        "avatar_url": "https://example.com/avatar.png"
      },
      "like_count": 12,
      "favorite_count": 3,
      "comment_count": 5,
      "view_count": 200,
      "is_liked": true,
      "is_favorited": false,
      "created_at": "2025-03-25T07:00:00",
      "updated_at": "2025-03-25T07:00:00"
    }
  ]
}
```

---

## 3. 获取展厅动态详情

**GET** `/api/v1/exhibitions/{exhibition_id}`

### 认证
可选（登录后返回当前用户的点赞/收藏状态）

### 路径参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `exhibition_id` | int | 展厅动态ID |

### 说明
- 每次请求自动增加浏览数 `view_count`

### 响应示例 (200)

```json
{
  "id": 1,
  "title": "2024 化州橘红文化展正式开幕",
  "content": "今日，化州橘红文化展在化州市展览馆盛大开幕，现场吸引客商逾千人。",
  "author_id": 5,
  "author": {
    "id": 5,
    "nickname": "展厅小橘",
    "avatar_url": "https://example.com/avatar.png"
  },
  "like_count": 12,
  "favorite_count": 3,
  "comment_count": 5,
  "view_count": 201,
  "is_liked": true,
  "is_favorited": false,
  "created_at": "2025-03-25T07:00:00",
  "updated_at": "2025-03-25T07:00:00"
}
```

### 错误响应

| 状态码 | code | 说明 |
|--------|------|------|
| 404 | `EXHIBITION_NOT_FOUND` | 展厅动态不存在 |

---

## 4. 更新展厅动态

**PUT** `/api/v1/exhibitions/{exhibition_id}`

### 认证
必须登录（仅作者可操作）

### 路径参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `exhibition_id` | int | 展厅动态ID |

### 请求体 (JSON)

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `title` | string | 否 | 新标题，1-200 字符 |
| `content` | string | 否 | 新正文，不能为空 |

### 请求示例

```json
{
  "title": "更新后的标题",
  "content": "更新后的正文内容"
}
```

### 响应示例 (200)

同 [创建展厅动态](#1-创建展厅动态) 的响应结构。

### 错误响应

| 状态码 | code | 说明 |
|--------|------|------|
| 404 | `EXHIBITION_NOT_FOUND` | 展厅动态不存在 |
| 403 | `PERMISSION_DENIED` | 无权修改此动态 |

---

## 5. 删除展厅动态

**DELETE** `/api/v1/exhibitions/{exhibition_id}`

### 认证
必须登录（仅作者可操作）

### 路径参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `exhibition_id` | int | 展厅动态ID |

### 响应示例 (200)

```json
{
  "success": true,
  "message": "展厅动态已删除"
}
```

### 错误响应

| 状态码 | code | 说明 |
|--------|------|------|
| 404 | `EXHIBITION_NOT_FOUND` | 展厅动态不存在 |
| 403 | `PERMISSION_DENIED` | 无权删除此动态 |

---

## 6. 点赞 / 取消点赞

**POST** `/api/v1/exhibitions/{exhibition_id}/like`

### 认证
必须登录

### 路径参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `exhibition_id` | int | 展厅动态ID |

### 说明
- Toggle 操作：未点赞则点赞，已点赞则取消

### 响应示例 (200)

```json
// 点赞
{ "success": true, "message": "点赞成功" }

// 取消点赞
{ "success": true, "message": "取消点赞" }
```

### 错误响应

| 状态码 | code | 说明 |
|--------|------|------|
| 404 | `EXHIBITION_NOT_FOUND` | 展厅动态不存在 |

---

## 7. 收藏 / 取消收藏

**POST** `/api/v1/exhibitions/{exhibition_id}/favorite`

### 认证
必须登录

### 路径参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `exhibition_id` | int | 展厅动态ID |

### 说明
- Toggle 操作：未收藏则收藏，已收藏则取消

### 响应示例 (200)

```json
// 收藏
{ "success": true, "message": "收藏成功" }

// 取消收藏
{ "success": true, "message": "取消收藏" }
```

### 错误响应

| 状态码 | code | 说明 |
|--------|------|------|
| 404 | `EXHIBITION_NOT_FOUND` | 展厅动态不存在 |

---

## 8. 创建评论

**POST** `/api/v1/exhibitions/{exhibition_id}/comments`

### 认证
必须登录

### 路径参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `exhibition_id` | int | 展厅动态ID |

### 请求体 (JSON)

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `content` | string | ✅ | 评论内容，1-1000 字符 |
| `parent_id` | int | 否 | 父评论ID（回复某条评论时填） |
| `reply_to_user_id` | int | 否 | 回复目标用户ID（子评论时填） |

### 请求示例 — 顶级评论

```json
{
  "content": "展厅真棒，下次还来！"
}
```

### 请求示例 — 子评论（回复）

```json
{
  "content": "谢谢你的支持~",
  "parent_id": 5,
  "reply_to_user_id": 20
}
```

### 响应示例 (200)

```json
{
  "id": 10,
  "exhibition_id": 1,
  "user_id": 5,
  "user": {
    "id": 5,
    "nickname": "展厅小橘",
    "avatar_url": "https://example.com/avatar.png"
  },
  "content": "展厅真棒，下次还来！",
  "parent_id": null,
  "reply_to_user_id": null,
  "reply_to_user": null,
  "created_at": "2025-03-25T07:05:00",
  "updated_at": "2025-03-25T07:05:00",
  "replies": []
}
```

### 错误响应

| 状态码 | code | 说明 |
|--------|------|------|
| 404 | `EXHIBITION_NOT_FOUND` | 展厅动态不存在 |
| 404 | `PARENT_NOT_FOUND` | 父评论不存在 |
| 400 | `INVALID_PARENT_COMMENT` | 父评论不属于该动态 |

---

## 9. 获取评论列表

**GET** `/api/v1/exhibitions/{exhibition_id}/comments`

### 认证
无需登录

### 路径参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `exhibition_id` | int | 展厅动态ID |

### Query 参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `page` | int | 否 | 1 | 页码，≥1 |
| `page_size` | int | 否 | 20 | 每页数量，1-100 |

### 说明
- 返回顶级评论，每条顶级评论内嵌 `replies` 子评论数组

### 响应示例 (200)

```json
{
  "total": 8,
  "page": 1,
  "page_size": 20,
  "items": [
    {
      "id": 10,
      "exhibition_id": 1,
      "user_id": 5,
      "user": {
        "id": 5,
        "nickname": "展厅小橘",
        "avatar_url": "https://example.com/avatar.png"
      },
      "content": "展厅真棒，下次还来！",
      "parent_id": null,
      "reply_to_user_id": null,
      "reply_to_user": null,
      "created_at": "2025-03-25T07:05:00",
      "updated_at": "2025-03-25T07:05:00",
      "replies": [
        {
          "id": 11,
          "exhibition_id": 1,
          "user_id": 20,
          "user": {
            "id": 20,
            "nickname": "橘子",
            "avatar_url": null
          },
          "content": "谢谢你的支持~",
          "parent_id": 10,
          "reply_to_user_id": 5,
          "reply_to_user": {
            "id": 5,
            "nickname": "展厅小橘",
            "avatar_url": "https://example.com/avatar.png"
          },
          "created_at": "2025-03-25T07:06:00",
          "updated_at": "2025-03-25T07:06:00",
          "replies": []
        }
      ]
    }
  ]
}
```

### 错误响应

| 状态码 | code | 说明 |
|--------|------|------|
| 404 | `EXHIBITION_NOT_FOUND` | 展厅动态不存在 |

---

## 10. 删除评论

**DELETE** `/api/v1/exhibitions/comments/{comment_id}`

### 认证
必须登录（仅评论作者可操作）

### 路径参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `comment_id` | int | 评论ID |

### 说明
- 删除评论时会同时删除所有子评论
- 自动更新动态的 `comment_count`

### 响应示例 (200)

```json
{
  "success": true,
  "message": "评论已删除"
}
```

### 错误响应

| 状态码 | code | 说明 |
|--------|------|------|
| 404 | `COMMENT_NOT_FOUND` | 评论不存在 |
| 403 | `PERMISSION_DENIED` | 无权删除此评论 |

---

## 通用数据结构

### ExhibitionAuthorOut / ExhibitionCommentUserOut

```json
{
  "id": 5,
  "nickname": "展厅小橘",
  "avatar_url": "https://example.com/avatar.png"
}
```

### ActionResult

```json
{
  "success": true,
  "message": "操作说明"
}
```

### 分页列表结构 (ListOut)

```json
{
  "total": 100,
  "page": 1,
  "page_size": 20,
  "items": []
}
```
