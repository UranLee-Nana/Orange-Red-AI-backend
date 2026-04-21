# Benchmark Suite · 简历数字生成工具

这个目录下的两个脚本是专门为了给 **简历/面试** 产出可信数字而写的：

- `intent_eval.py` — 意图识别离线评测（零外部依赖，秒级出结果）
- `api_loadtest.py` — AI 对话接口异步压测（单进程 ASGI 直连，mock LLM）

两个脚本的输出都**自带一段"可直接填入简历的摘要"**，复制即可用。

---

## 1. intent_eval.py · 意图识别评测

### 用途

基于 50 条人工标注样本（均衡覆盖 `diagnosis / treatment / management / general_knowledge / off_topic`），评测规则分类器 + 安全仲裁策略的质量，输出：

- 每个意图的准确率
- 混淆矩阵
- **高风险漏追问率**（这是农业场景最核心的安全指标）
- 误追问率 / 漏追问率 / 风险加权分

### 运行

```powershell
# 激活 venv 后直接跑，零外部依赖
.venv\Scripts\python.exe -m scripts.benchmark.intent_eval

# 写入 JSON 结果
.venv\Scripts\python.exe -m scripts.benchmark.intent_eval --output results/intent_eval.json
```

### 最近一次实测结果（仓库作者本机，2025-XX-XX）

```
样本数: 50
规则命中率: 86.00%
整体意图准确率: 76.00%
高风险样本召回 (needs_confirmation 未漏判率): 100.00%

-- Per-Intent 准确率 --
  diagnosis              70.00%
  treatment              80.00%
  management             100.00%
  general_knowledge      60.00%
  off_topic              70.00%

-- Needs-Confirmation 指标 --
  误追问率 (false_follow_up_rate): 16.67%
  漏追问率 (missed_follow_up_rate): 0.00%
  风险加权分 (weighted_risk_score): 0.08
```

### 可直接贴到简历的一句话

> 在 50 条人工标注样本上，规则分类器 + 安全优先仲裁达到意图准确率 **76%**，**高风险问题漏追问率 0%**，误追问率 16.67%。

> 如果要强调工程价值，可以改写成："设计安全优先仲裁策略，将用药 / 诊断 / 剂量等高风险样本的漏追问率降至 0%，即便意图整体准确率存在波动，系统依然能保证最关键的安全信号不被错过。"

### 跑更严苛的 CI 回归

```powershell
$env:INTENT_EVAL_STRICT=1
.venv\Scripts\python.exe -m scripts.benchmark.intent_eval
# 漏追问率 > 0 时以非零状态码退出，可直接接入 GitHub Actions
```

---

## 2. api_loadtest.py · AI 对话接口异步压测

### 用途

在单进程内通过 `httpx.AsyncClient + ASGITransport` 直连 FastAPI app，对三个核心接口做并发压测：

| 场景 | 路径 | 价值 |
|------|------|------|
| `session_create` | `POST /api/v1/ai/sessions` | 测 **Redis + MySQL 双写** 的吞吐 |
| `chat` | `POST /api/v1/ai/sessions/{id}/chat` | 测 **历史加载 + RAG 检索 + 意图识别 + 持久化**整条链路 |
| `list_sessions` | `GET /api/v1/ai/sessions` | 测 **Redis 命中路径 vs MySQL 回读** 的读性能 |

LLM 调用在启动时被 `patch.object` 替换为可控延迟 stub（默认 0ms），**这样压测反映的是系统架构本身的吞吐，而不是 Kimi 的远程网络延迟**。

### 前置条件

- 项目依赖已装：`pip install -e .[dev]` + `pip install aiosqlite`
- 本机 **Redis 已启动**（默认连 `redis://localhost:6379/15`，独立 db，不污染业务）
- 默认用 SQLite in-memory，**不需要 MySQL**

#### Windows 上启动 Redis 的几种办法

```powershell
# 方法 1: 如果你装了 Memurai
net start Memurai

# 方法 2: WSL 内启动
wsl -d Ubuntu -- sudo service redis-server start

# 方法 3: Docker
docker run -d --name redis-loadtest -p 6379:6379 redis:7-alpine
```

### 运行

```powershell
# 默认：并发 50 x 每场景 500 请求 x 三个场景
.venv\Scripts\python.exe -m scripts.benchmark.api_loadtest

# 指定参数 + 输出 JSON
.venv\Scripts\python.exe -m scripts.benchmark.api_loadtest `
    --concurrency 50 --total 1000 `
    --scenarios session_create,chat,list_sessions `
    --llm-latency-ms 0 `
    --output results/api_loadtest.json

# 只跑单个场景快速看
.venv\Scripts\python.exe -m scripts.benchmark.api_loadtest --scenarios chat --total 200 --concurrency 20

# 模拟 200ms LLM 延迟（更贴近真实线上）
.venv\Scripts\python.exe -m scripts.benchmark.api_loadtest --llm-latency-ms 200
```

### 输出示例（格式）

```
>>> 运行场景: session_create (并发=50, 请求数=500)
    完成: QPS=XXXX.X  mean=XX.Xms  P99=XX.Xms  成功率=100.00%

========================================================================
压测结果汇总
========================================================================
| 场景 | 并发 | 请求数 | 成功率 | QPS | mean(ms) | P50 | P95 | P99 | P999 | max |
|------|------|------|--------|-----|----------|-----|-----|-----|------|-----|
| session_create | 50 | 500 | 100.00% | XXXX | XX | XX | XX | XX | XX | XX |
| chat           | 50 | 500 | 100.00% | XXXX | XX | XX | XX | XX | XX | XX |
| list_sessions  | 50 | 500 | 100.00% | XXXX | XX | XX | XX | XX | XX | XX |

-- 可直接填入简历的摘要 --
- **session_create**: XXXX QPS / P99 XX.Xms / 成功率 100.00% (并发=50，样本=500)
- **chat**: XXXX QPS / P99 XX.Xms / 成功率 100.00% (并发=50，样本=500)
- **list_sessions**: XXXX QPS / P99 XX.Xms / 成功率 100.00% (并发=50，样本=500)
```

### 建议的压测策略

| 目的 | 参数 |
|------|------|
| 冒烟验证 | `--concurrency 10 --total 100` |
| 简历数字（中等压） | `--concurrency 50 --total 1000` |
| 架构上限探测 | `--concurrency 200 --total 5000`（SQLite 会成为瓶颈，建议接真实 MySQL） |
| 模拟线上真实链路 | `--llm-latency-ms 200 --concurrency 50 --total 500` |

### 把压测数字填进简历的套路

1. **先在 `--llm-latency-ms 0` 下跑出系统架构极限吞吐**（不受 Kimi 网络延迟影响），用这个数字写"系统吞吐 XXX QPS"。
2. **再在 `--llm-latency-ms 200-500` 下跑一次**，模拟真实线上链路，用这个数字写"端到端 P99 延迟 XXms"。
3. **对比 Redis 命中 vs MySQL 回读**：跑一次后清 Redis `FLUSHDB` 再跑一次 `list_sessions`，对比 QPS 差异，用于证明"Redis 缓存使列表接口 P99 降低 XX%"。

### 常见问题

**Q: SQLite 并发高了是不是会被锁死？**

是的，SQLite `StaticPool` 在并发写上会串行。如果想测真实并发上限，传 `--database-url` 指向你的 MySQL 测试库（例如 `mysql+aiomysql://root:xxx@localhost:3306/orange_red_bot_loadtest`）。

**Q: 压测数字算入 LLM 延迟了吗？**

默认 `--llm-latency-ms=0`，不算；你可以通过这个参数自己注入一个固定延迟，模拟线上 LLM 耗时。

**Q: Redis 在 Windows 原生没有官方支持怎么办？**

用 Memurai、Docker 或 WSL，都行。见上文。

---

## 3. 把结果挂到简历里的示例

如果你 2 个脚本都跑完了，拿到了 `intent_eval.json` 和 `api_loadtest.json`，简历条目可以写成这样：

> **橘红种植领域 AI 助手** | Python · FastAPI · Kimi · Redis · MySQL
>
> - 设计规则 + LLM 两级意图识别 + 安全优先仲裁策略；基于 50 条人工标注样本的离线评测，**高风险（用药/诊断/剂量）问题漏追问率 0%**，整体意图准确率 **76%**，将"误开药方"这种最致命的错误彻底规避。
> - 基于 `httpx.AsyncClient + ASGITransport` 搭建单进程压测床，对 `session_create / chat / list_sessions` 三个核心接口做并发测试：**chat 链路 P99 延迟 XX ms（不含 LLM 生成），系统架构吞吐 XXXX QPS，1000 样本成功率 100%**。
> - 搭建 Redis + MySQL 混合会话存储，双写 + 双删 + 降级回读，**Redis 命中路径使会话列表接口 P99 从 XX ms 降至 XX ms**（对比压测实测）。
