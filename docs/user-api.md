# 用户信息接口文档

> 基础路径：`/api/v1/users`  
> 认证方式：Bearer Token（Header `Authorization: Bearer <token>`）

---

## 1. 获取当前用户信息

**GET** `/api/v1/users/me`

### 认证
必须登录

### 请求参数
无

### 请求示例

```
GET /api/v1/users/me
Authorization: Bearer <token>
```

### 响应示例 (200)

```json
{
  "id": 1,
  "phone": "13800138000",
  "nickname": "小跃",
  "avatar_url": "https://example.com/avatar.png",
  "role": "tourist"
}
```

### 响应字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | int | 用户ID |
| `phone` | string | 手机号 |
| `nickname` | string \| null | 昵称，未设置时为 null |
| `avatar_url` | string \| null | 头像URL，未设置时为 null |
| `role` | string | 用户角色，见下方枚举 |

### 用户角色枚举 (`role`)

| 值 | 说明 |
|----|------|
| `tourist` | 游客（默认） |
| `farmer` | 果农 |
| `admin` | 管理员 |

### 错误响应

| 状态码 | 说明 |
|--------|------|
| 401 | 未登录或 Token 无效/过期 |

---

## 2. 更新个人信息（昵称 / 头像）

**PUT** `/api/v1/users/me`

### 认证
必须登录

### 请求体 (JSON)

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `nickname` | string | 否 | 昵称，最长 64 字符 |
| `avatar_url` | string | 否 | 头像 URL，最长 512 字符 |

> 只传需要修改的字段即可，未传的字段不会被覆盖。

### 请求示例

```json
{
  "nickname": "小跃",
  "avatar_url": "https://your-oss-bucket.com/avatars/abc123.jpg"
}
```

### 响应示例 (200)

```json
{
  "id": 1,
  "phone": "13800138000",
  "nickname": "小跃",
  "avatar_url": "https://your-oss-bucket.com/avatars/abc123.jpg",
  "role": "tourist"
}
```

### 错误响应

| 状态码 | 说明 |
|--------|------|
| 401 | 未登录或 Token 无效/过期 |

### 前端配合说明（微信小程序获取头像）

微信小程序已废弃 `wx.getUserProfile` 自动获取头像，现在需要用组件方式：

```html
<!-- 1. 用户选择头像 -->
<button open-type="chooseAvatar" bind:chooseavatar="onChooseAvatar">
  选择头像
</button>

<!-- 2. 用户填写昵称 -->
<input type="nickname" placeholder="请输入昵称" bind:change="onNicknameChange" />
```

```javascript
// 3. 将临时头像上传到 OSS
onChooseAvatar(e) {
  const tempPath = e.detail.avatarUrl  // 本地临时路径
  // 调用后端 OSS 上传接口获取永久 URL
  wx.uploadFile({
    url: 'https://your-api.com/api/v1/oss/upload',
    filePath: tempPath,
    name: 'file',
    success(res) {
      const ossUrl = JSON.parse(res.data).url
      // 4. 调用 PUT /api/v1/users/me 保存到数据库
    }
  })
}
```

---

## 数据结构参考

### UserOut

```json
{
  "id": 1,
  "phone": "13800138000",
  "nickname": "小跃",
  "avatar_url": "https://example.com/avatar.png",
  "role": "tourist"
}
```

> **备注**：`nickname` 和 `avatar_url` 为 null 时不会出现在响应中（已启用 `response_model_exclude_none`）。
