# 常见问题（FAQ）

## 账号相关

### Q: 如何注册账号？
A: 目前支持两种注册方式：
1. 使用手机号 + 密码注册
2. 使用微信登录（自动创建账号）

### Q: 忘记密码怎么办？
A: 请联系管理员重置密码，或使用微信登录方式。

### Q: 微信登录如何使用？
A: 调用 `/api/v1/auth/wechat/login` 接口，传入微信授权 code，系统会自动创建或绑定账号。

## AI 对话相关

### Q: AI 对话支持哪些功能？
A:
- 基于知识库的智能问答
- 多轮对话上下文记忆（最近 5 轮）
- 自动检索相关文档
- 支持中英文混合对话

### Q: 对话会话会保存多久？
A: 会话默认保存 1 小时（3600 秒），超时后自动清除。可以手动调用清除接口立即删除。

### Q: AI 回答不准确怎么办？
A:
1. 检查知识库文档是否完整
2. 尝试换一种提问方式
3. 提供更多上下文信息
4. 联系管理员更新知识库

### Q: 如何添加新的知识库文档？
A:
1. 在 `docs/knowledge_base/` 目录下创建 Markdown 文件
2. 重启服务，系统会自动加载新文档
3. 文档格式建议：使用 `# 标题` 作为文档标题，内容清晰分段

### Q: 支持哪些文档格式？
A: 目前仅支持 Markdown (.md) 格式，建议使用标准 Markdown 语法。

## 技术问题

### Q: API 返回 401 错误？
A:
- 检查 Token 是否过期（默认 30 分钟）
- 确认 Authorization 头格式：`Bearer <token>`
- 重新登录获取新 Token

### Q: API 返回 500 错误？
A:
- 检查数据库和 Redis 连接是否正常
- 查看服务日志获取详细错误信息
- 确认 Kimi API Key 是否配置正确

### Q: 如何查看 API 文档？
A:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- 注意：生产环境默认关闭文档访问

### Q: 如何配置 Kimi API？
A: 在 `.env` 文件中配置：
```
KIMI_API_KEY=your_api_key_here
KIMI_API_BASE=https://api.moonshot.cn/v1
KIMI_MODEL=moonshot-v1-8k
```

## 性能相关

### Q: 文档数量有限制吗？
A:
- 建议单个文档不超过 5000 字
- 总文档数量建议不超过 100 个
- 超过限制建议升级到向量数据库方案

### Q: AI 回复速度慢怎么办？
A:
- 检查网络连接到 Kimi API 的延迟
- 减少单次检索的文档数量（默认 Top-3）
- 优化文档内容，去除冗余信息

### Q: Redis 内存占用过高？
A:
- 检查会话 TTL 设置是否合理
- 定期清理过期会话
- 考虑调整 `AI_CONVERSATION_HISTORY_LIMIT` 参数

## 开发相关

### Q: 如何运行测试？
A:
```bash
pytest --cov=app tests/
```

### Q: 如何进行代码格式化？
A:
```bash
ruff format .
ruff check . --fix
```

### Q: 如何创建数据库迁移？
A:
```bash
alembic revision --autogenerate -m "描述"
alembic upgrade head
```

### Q: 如何添加新的 API 接口？
A:
1. 在 `app/schemas/` 创建请求/响应模型
2. 在 `app/services/` 实现业务逻辑
3. 在 `app/api/v1/endpoints/` 创建路由
4. 在 `app/api/v1/router.py` 注册路由

## 部署相关

### Q: 生产环境如何部署？
A:
```bash
gunicorn -k uvicorn.workers.UvicornWorker app.main:app \
  --workers 4 \
  --bind 0.0.0.0:8000
```

### Q: 如何配置 HTTPS？
A: 建议使用 Nginx 反向代理，配置 SSL 证书。

### Q: 如何监控服务状态？
A:
- 健康检查：`GET /healthz`
- 就绪检查：`GET /readyz`
- 查看结构化日志（JSON 格式）

## 更多问题

如有其他问题，请查看项目文档或联系技术支持。
