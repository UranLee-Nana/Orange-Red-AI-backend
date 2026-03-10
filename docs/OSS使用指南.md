# 阿里云 OSS 使用指南

## 配置说明

### 1. 安装依赖

```bash
pip install -e .
```

### 2. 配置环境变量

在 `.env` 文件中添加以下配置：

```env
# 阿里云 OSS 配置
OSS_ACCESS_KEY_ID=your-oss-access-key-id
OSS_ACCESS_KEY_SECRET=your-oss-access-key-secret
OSS_ENDPOINT=oss-cn-hangzhou.aliyuncs.com
OSS_BUCKET_NAME=your-bucket-name
OSS_URL_EXPIRE_SECONDS=3600
```

**配置说明：**
- `OSS_ACCESS_KEY_ID`: 阿里云 AccessKey ID
- `OSS_ACCESS_KEY_SECRET`: 阿里云 AccessKey Secret
- `OSS_ENDPOINT`: OSS 地域节点（如 `oss-cn-hangzhou.aliyuncs.com`）
- `OSS_BUCKET_NAME`: OSS Bucket 名称
- `OSS_URL_EXPIRE_SECONDS`: 预签名 URL 过期时间（秒）

### 3. 获取阿里云 AccessKey

1. 登录阿里云控制台
2. 进入 AccessKey 管理页面
3. 创建 AccessKey（建议使用 RAM 子账号，仅授予 OSS 权限）

### 4. 创建 OSS Bucket

1. 登录阿里云 OSS 控制台
2. 创建 Bucket
3. 选择地域和存储类型
4. 设置读写权限（建议私有，通过预签名 URL 访问）

## API 接口

所有接口都需要登录认证（Bearer Token）。

### 1. 上传文件

**接口：** `POST /api/v1/oss/upload`

**请求参数：**
- `file`: 文件（multipart/form-data）
- `folder`: 存储文件夹（可选，默认 `uploads`）

**支持的文件类型：**
- 图片：jpg, jpeg, png, gif, bmp, webp
- 文档：pdf, doc, docx, xls, xlsx, ppt, pptx, txt
- 压缩包：zip, rar
- 音视频：mp4, mp3

**文件大小限制：** 100MB

**响应示例：**
```json
{
  "object_name": "uploads/20260310/abc123def456.jpg",
  "url": "https://your-bucket.oss-cn-hangzhou.aliyuncs.com/uploads/20260310/abc123def456.jpg",
  "size": 1024000
}
```

**cURL 示例：**
```bash
curl -X POST "http://localhost:8000/api/v1/oss/upload?folder=images" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@/path/to/image.jpg"
```

### 2. 获取预签名 URL

**接口：** `GET /api/v1/oss/presigned-url`

**请求参数：**
- `object_name`: OSS 对象名称（必填）
- `expires`: 过期时间（秒，可选，范围 60-86400）

**响应示例：**
```json
{
  "object_name": "uploads/20260310/abc123def456.jpg",
  "url": "https://your-bucket.oss-cn-hangzhou.aliyuncs.com/uploads/20260310/abc123def456.jpg?Expires=1234567890&OSSAccessKeyId=xxx&Signature=xxx",
  "expires_in": 3600
}
```

**cURL 示例：**
```bash
curl -X GET "http://localhost:8000/api/v1/oss/presigned-url?object_name=uploads/20260310/abc123def456.jpg&expires=7200" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 3. 下载文件

**接口：** `GET /api/v1/oss/download`

**请求参数：**
- `object_name`: OSS 对象名称（必填）

**响应：** 文件流（application/octet-stream）

**cURL 示例：**
```bash
curl -X GET "http://localhost:8000/api/v1/oss/download?object_name=uploads/20260310/abc123def456.jpg" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -o downloaded_file.jpg
```

### 4. 删除文件

**接口：** `DELETE /api/v1/oss/delete`

**请求参数：**
- `object_name`: OSS 对象名称（必填）

**响应示例：**
```json
{
  "object_name": "uploads/20260310/abc123def456.jpg",
  "success": true
}
```

**cURL 示例：**
```bash
curl -X DELETE "http://localhost:8000/api/v1/oss/delete?object_name=uploads/20260310/abc123def456.jpg" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## 使用场景

### 场景 1：用户头像上传

```python
# 前端上传头像
const formData = new FormData();
formData.append('file', avatarFile);

const response = await fetch('/api/v1/oss/upload?folder=avatars', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${token}`
  },
  body: formData
});

const result = await response.json();
// result.url 即为头像 URL
```

### 场景 2：私有文件访问

```python
# 获取临时访问链接（1小时有效）
const response = await fetch(
  `/api/v1/oss/presigned-url?object_name=${objectName}&expires=3600`,
  {
    headers: {
      'Authorization': `Bearer ${token}`
    }
  }
);

const result = await response.json();
// result.url 即为临时访问链接
```

### 场景 3：文件下载

```python
# 直接下载文件
window.location.href = `/api/v1/oss/download?object_name=${objectName}`;
```

## 文件存储结构

上传的文件按日期自动分类存储：

```
bucket/
  uploads/          # 默认文件夹
    20260310/       # 按日期分类
      abc123.jpg
      def456.pdf
  avatars/          # 头像文件夹
    20260310/
      xyz789.png
  documents/        # 文档文件夹
    20260310/
      report.docx
```

## 安全建议

1. **使用 RAM 子账号**：不要使用主账号 AccessKey，创建 RAM 子账号并仅授予 OSS 权限
2. **Bucket 权限**：建议设置为私有，通过预签名 URL 访问
3. **HTTPS 访问**：生产环境强制使用 HTTPS
4. **防盗链**：在 OSS 控制台配置 Referer 白名单
5. **跨域配置**：如需前端直传，配置 CORS 规则
6. **AccessKey 轮换**：定期更换 AccessKey

## 常见问题

### Q1: 上传失败，提示 "InvalidAccessKeyId"

**A:** 检查 `.env` 文件中的 `OSS_ACCESS_KEY_ID` 和 `OSS_ACCESS_KEY_SECRET` 是否正确。

### Q2: 上传成功但无法访问文件

**A:**
- 如果 Bucket 是私有的，需要使用预签名 URL 访问
- 检查 Bucket 的读写权限设置

### Q3: 文件大小超过限制

**A:** 默认限制 100MB，可在 `app/services/oss_service.py` 中修改 `MAX_FILE_SIZE`。

### Q4: 不支持的文件类型

**A:** 在 `app/services/oss_service.py` 中的 `ALLOWED_EXTENSIONS` 添加需要的扩展名。

### Q5: 如何实现前端直传？

**A:** 需要额外实现 STS 临时凭证接口，让前端直接上传到 OSS，避免流量经过服务器。

## 性能优化

1. **CDN 加速**：为 OSS Bucket 绑定 CDN 域名，加速文件访问
2. **图片处理**：使用 OSS 图片处理服务（缩略图、水印等）
3. **分片上传**：大文件使用分片上传（需额外实现）
4. **并发控制**：限制同时上传的文件数量

## 监控与日志

- OSS 控制台可查看访问日志、流量统计
- 建议开启 OSS 访问日志功能
- 应用日志会记录上传/下载操作（包含 request_id）

## 扩展功能

可根据需求扩展以下功能：

1. **图片处理**：缩略图、裁剪、水印
2. **视频处理**：转码、截图
3. **文件管理**：列表、搜索、批量操作
4. **权限控制**：基于角色的文件访问控制
5. **分片上传**：支持大文件断点续传
6. **前端直传**：STS 临时凭证
