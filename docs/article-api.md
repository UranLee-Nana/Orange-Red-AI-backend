# 文章模块接口文档

> 基础路径：`/api/v1/articles`  
> 认证方式：Bearer Token（Header `Authorization: Bearer <token>`）

---

## 1. 创建文章

**POST** `/api/v1/articles`

### 认证
必须登录

### 请求体 (JSON)

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `title` | string | ✅ | 文章标题，1-200 字符 |
| `content` | string | ✅ | 文章正文，不能为空 |

### 请求示例

```json
{
  "title": "我的第一篇橘红动态",
  "content": "这是一篇测试文章的内容。"
}
```

### 响应示例 (200)

```json
{
  "id": 1,
  "title": "我的第一篇橘红动态",
  "content": "这是一篇测试文章的内容。",
  "author_id": 10,
  "author": {
    "id": 10,
    "nickname": "小跃",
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

## 2. 获取文章列表

**GET** `/api/v1/articles`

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
GET /api/v1/articles?page=1&page_size=10&author_id=10
```

### 响应示例 (200)

```json
{
  "total": 25,
  "page": 1,
  "page_size": 10,
  "items": [
    {
      "id": 1,
      "title": "文章标题",
      "content": "文章正文...",
      "author_id": 10,
      "author": {
        "id": 10,
        "nickname": "小跃",
        "avatar_url": "https://example.com/avatar.png"
      },
      "like_count": 5,
      "favorite_count": 3,
      "comment_count": 2,
      "view_count": 100,
      "is_liked": true,
      "is_favorited": false,
      "created_at": "2025-03-25T07:00:00",
      "updated_at": "2025-03-25T07:00:00"
    }
  ]
}
```

---

## 3. 获取文章详情

**GET** `/api/v1/articles/{article_id}`

### 认证
可选（登录后返回当前用户的点赞/收藏状态）

### 路径参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `article_id` | int | 文章ID |

### 说明
- 每次请求自动增加浏览数 `view_count`

### 响应示例 (200)

```json
{
  "id": 1,
  "title": "文章标题",
  "content": "文章正文内容...",
  "author_id": 10,
  "author": {
    "id": 10,
    "nickname": "小跃",
    "avatar_url": "https://example.com/avatar.png"
  },
  "like_count": 5,
  "favorite_count": 3,
  "comment_count": 2,
  "view_count": 101,
  "is_liked": true,
  "is_favorited": false,
  "created_at": "2025-03-25T07:00:00",
  "updated_at": "2025-03-25T07:00:00"
}
```

### 错误响应

| 状态码 | code | 说明 |
|--------|------|------|
| 404 | `ARTICLE_NOT_FOUND` | 文章不存在 |

---

## 4. 更新文章

**PUT** `/api/v1/articles/{article_id}`

### 认证
必须登录（仅作者可操作）

### 路径参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `article_id` | int | 文章ID |

### 请求体 (JSON)

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `title` | string | 否 | 新标题，1-200 字符 |
| `content` | string | 否 | 新正文，不能为空 |

### 请求示例

```json
{
  "title": "更新后的标题",
  "content": "更新后的内容"
}
```

### 响应示例 (200)

同 [创建文章](#1-创建文章) 的响应结构。

### 错误响应

| 状态码 | code | 说明 |
|--------|------|------|
| 404 | `ARTICLE_NOT_FOUND` | 文章不存在 |
| 403 | `PERMISSION_DENIED` | 无权修改此文章 |

---

## 5. 删除文章

**DELETE** `/api/v1/articles/{article_id}`

### 认证
必须登录（仅作者可操作）

### 路径参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `article_id` | int | 文章ID |

### 响应示例 (200)

```json
{
  "success": true,
  "message": "文章已删除"
}
```

### 错误响应

| 状态码 | code | 说明 |
|--------|------|------|
| 404 | `ARTICLE_NOT_FOUND` | 文章不存在 |
| 403 | `PERMISSION_DENIED` | 无权删除此文章 |

---

## 6. 点赞 / 取消点赞

**POST** `/api/v1/articles/{article_id}/like`

### 认证
必须登录

### 路径参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `article_id` | int | 文章ID |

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
| 404 | `ARTICLE_NOT_FOUND` | 文章不存在 |

---

## 7. 收藏 / 取消收藏

**POST** `/api/v1/articles/{article_id}/favorite`

### 认证
必须登录

### 路径参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `article_id` | int | 文章ID |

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
| 404 | `ARTICLE_NOT_FOUND` | 文章不存在 |

---

## 8. 创建评论

**POST** `/api/v1/articles/{article_id}/comments`

### 认证
必须登录

### 路径参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `article_id` | int | 文章ID |

### 请求体 (JSON)

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `content` | string | ✅ | 评论内容，1-1000 字符 |
| `parent_id` | int | 否 | 父评论ID（回复某条评论时填） |
| `reply_to_user_id` | int | 否 | 回复目标用户ID（子评论时填） |

### 请求示例 — 顶级评论

```json
{
  "content": "写得真好！"
}
```

### 请求示例 — 子评论（回复）

```json
{
  "content": "谢谢你的评论~",
  "parent_id": 5,
  "reply_to_user_id": 20
}
```

### 响应示例 (200)

```json
{
  "id": 10,
  "article_id": 1,
  "user_id": 10,
  "user": {
    "id": 10,
    "nickname": "小跃",
    "avatar_url": "https://example.com/avatar.png"
  },
  "content": "写得真好！",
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
| 404 | `ARTICLE_NOT_FOUND` | 文章不存在 |
| 404 | `PARENT_NOT_FOUND` | 父评论不存在 |
| 400 | `INVALID_PARENT_COMMENT` | 父评论不属于该文章 |

---

## 9. 获取评论列表

**GET** `/api/v1/articles/{article_id}/comments`

### 认证
无需登录

### 路径参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `article_id` | int | 文章ID |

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
  "total": 15,
  "page": 1,
  "page_size": 20,
  "items": [
    {
      "id": 10,
      "article_id": 1,
      "user_id": 10,
      "user": {
        "id": 10,
        "nickname": "小跃",
        "avatar_url": "https://example.com/avatar.png"
      },
      "content": "写得真好！",
      "parent_id": null,
      "reply_to_user_id": null,
      "reply_to_user": null,
      "created_at": "2025-03-25T07:05:00",
      "updated_at": "2025-03-25T07:05:00",
      "replies": [
        {
          "id": 11,
          "article_id": 1,
          "user_id": 20,
          "user": {
            "id": 20,
            "nickname": "橘子",
            "avatar_url": null
          },
          "content": "谢谢~",
          "parent_id": 10,
          "reply_to_user_id": 10,
          "reply_to_user": {
            "id": 10,
            "nickname": "小跃",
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
| 404 | `ARTICLE_NOT_FOUND` | 文章不存在 |

---

## 10. 删除评论

**DELETE** `/api/v1/articles/comments/{comment_id}`

### 认证
必须登录（仅评论作者可操作）

### 路径参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `comment_id` | int | 评论ID |

### 说明
- 删除评论时会同时删除所有子评论
- 自动更新文章的 `comment_count`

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

### ArticleAuthorOut / CommentUserOut

```json
{
  "id": 10,
  "nickname": "小跃",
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
