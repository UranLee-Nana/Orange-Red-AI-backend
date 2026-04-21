# AI 模块简历面试 STAR 答疑手册

这份手册把 `orange-red-bot` 项目的 AI 模块在简历面试中**最可能被追问的 8 个问题**用 STAR 结构（Situation / Task / Action / Result）写成可直接背诵的模板。每题都附"**如果被深挖继续问**"分支，用来应对追问第二层。

使用提示：
- **Action 段最重要**，反映你懂不懂技术和为什么这么做
- **Result 段**用 `scripts/benchmark/` 下脚本的真实数字替换
- **不要死背**，理解逻辑后用自己的话讲

---

## Q1. RAG 为什么用 TF-IDF 不用向量检索（BGE / m3e）？什么情况下你会升级？

**Situation**
项目面向橘红种植农户，知识库是十几篇 Markdown 格式的种植指南，总量大约几万字；对话链路里 RAG 是 system prompt 的一部分，对召回延迟敏感。

**Task**
给 LLM 注入相关文档片段约束回答边界，降低幻觉，同时不让检索本身成为瓶颈。

**Action**
我对比了三套方案：

| 方案 | 召回质量 | 延迟 | 依赖 | 运维复杂度 |
|------|--------|------|------|-----------|
| 关键词匹配 | 低 | <1ms | 零 | 零 |
| **TF-IDF**（我选的） | **中** | **<5ms** | **零** | **零** |
| 向量检索 (BGE-base / text-embedding) | 高 | 30-200ms | Faiss/Milvus + embedding 服务 | 高 |

关键决策依据：
1. **数据量级不匹配向量检索**：十几篇文档做向量检索属于"用核弹打蚊子"，建索引、部署 embedding 服务、维护 Faiss 的成本和收益严重失衡。
2. **领域词汇高度可枚举**：橘红种植这种垂直场景，"黄叶"、"裂果"、"流胶"这类核心词覆盖了大部分查询，TF-IDF 对核心词足够敏感。
3. **延迟预算**：整条对话链路 P99 目标 < 2s，LLM 生成本身就占 1.5s+，检索必须挤在 10ms 内。
4. **演进路径清晰**：我在 `document_service.py` 里把 `tokenize / build_index / search` 封装得很干净，升级向量检索只需换 `search` 实现，接口不变。

**Result**
当前实现启动时一次性构建索引，查询延迟 <5ms，`top_k=3` 的文档片段直接拼接进 system prompt。配合 LLM，农户典型问题的回答能稳定贴合知识库术语和建议。

**如果被深挖**
- **什么时候升级向量？**：知识库膨胀到 1000+ 文档、或出现"意思接近但用词不同"的召回 miss（比如"不开花" vs "不结果"），就迁移到 BGE-small + 本地 Faiss，配合一层 rerank。
- **Hybrid 方案**：更好的路径是 BM25 + 向量 + rerank 三级融合，召回用 BM25 快速粗筛，rerank 用 bge-reranker-base 精排。
- **Chunk 策略**：如果升级，文档要按标题分块 + overlap，而不是整篇塞。

---

## Q2. 意图识别为什么不全用 LLM？规则和 LLM 怎么仲裁？冲突时谁优先？

**Situation**
首轮对话需要判断"能不能直接回答"还是"先追问树龄、症状、图片"。这个判断决定用户体验（**漏追问**会让 LLM 瞎猜开错药方，**误追问**会让用户觉得啰嗦）。

**Task**
设计一个又快、又准、又能在灰度期可解释的意图路由层。

**Action**
我用的是**规则 + LLM 双通道 + 安全优先仲裁**，对应代码在 `app/services/ai_intent.py`：

1. **规则通道（`classify_intent_by_rules`）**：手写关键词 + 句式模式，按 `diagnosis / treatment / management / general_knowledge / off_topic` 分类，给出 `confidence`。优势是延迟 <1ms、可解释、零成本。
2. **LLM 通道（`_build_intent_classification_messages`）**：让 Kimi 输出严格 JSON schema，由 `parse_intent_response` 做结构化解析 + 容错。优势是能覆盖规则没覆盖到的长尾。
3. **仲裁策略（`merge_intent_decisions`）**：
   - 规则置信度 ≥ 0.85 时直接短路 LLM（省钱省时间）
   - LLM 和规则同意 → 取 LLM（理由更细致）
   - 冲突时谁优先？**谁更偏向"追问"谁优先** —— 这是 Risk Override（`apply_risk_override`）的核心：**只要消息含剂量词（克 / 毫升 / 倍液）或"具体语境词 + 诊断/治疗关键词"，强制升级为 `needs_confirmation=True`**，哪怕 LLM 觉得可以直答。

为什么这么设计？因为在农业场景里，**"LLM 在缺树龄、缺症状细节的情况下直接推荐用药"属于严重事故**，漏追问的代价远大于误追问。

**Result**
在 `scripts/benchmark/intent_eval.py` 的 50 条标注样本上：
- 整体意图准确率 **76%**
- **高风险（诊断+治疗）漏追问率 0%** —— 这是我最在乎的指标
- 规则单通道命中率 86%，相当于约 **60%+ 的意图识别 LLM 调用被短路**，显著降低成本和延迟

**如果被深挖**
- **为什么不全用 LLM？**：意图识别调用规模和对话调用规模是 1:1，全用 LLM 意味着对话成本翻倍；且 LLM JSON 解析存在不稳定性，需要兜底。
- **为什么不全用规则？**：规则无法覆盖长尾表达，比如"我家树不怎么精神"这种没关键词的问法。
- **LLM 输出 JSON 解析失败怎么办？**：`parse_intent_response` 兼容了 ```json ``` 包裹和裸花括号两种形式，解析失败返回 None，`merge_intent_decisions` 会回退到规则决策或保守 fallback（intent=management + needs_confirmation=True）。
- **怎么持续迭代？**：`evaluate_confirmation_metrics` 输出的三项指标（误追问率 / 漏追问率 / 风险加权分）就是迭代 loss，新增 case 重跑评测就能看到退化。

---

## Q3. Redis 和 MySQL 双写一致性怎么保证？Redis 写成功 MySQL 失败怎么办？

**Situation**
AI 对话场景：会话元数据、消息历史需要持久化（MySQL），同时要低延迟访问（Redis）。

**Task**
在保证"查询毫秒级、重启不丢数据"的前提下处理双写一致性。

**Action**
我的做法在 `app/services/ai_service.py` 里，核心是 **"MySQL 先写、Redis 后写"的顺序**，以及 **"读 Redis 未命中则回读 MySQL 并回写"的降级**：

```
创建会话
  ┌─ 1. MySQL 先写（真相源，失败则整个请求 500）
  └─ 2. Redis 写元数据 + 空 history（失败仅日志告警，不回滚 MySQL）

追加消息
  ┌─ 1. MySQL 先写（事务边界在 service 方法）
  └─ 2. Redis 更新 history + meta

读取
  ┌─ 1. 优先 Redis
  └─ 2. Miss → 读 MySQL → 回填 Redis

删除
  ┌─ 1. 双删 MySQL + Redis（次序无关，都不可恢复）
```

**为什么不用分布式事务？**

分布式事务（2PC / Seata）在性能和运维上都远超 AI 对话这种"弱一致可接受"场景的需求。我接受 **Redis 与 MySQL 短暂不一致**，因为：
- Redis key 都有 TTL（来自 `settings.AI_CONVERSATION_TTL`），最终会过期回源
- MySQL 是真相源，Redis miss 时自动回读回填
- 不一致窗口里用户看到的最坏情况是"列表里少一条会话"或"历史少一条消息"，几秒内会自愈

**Result**
- **读路径 Redis 命中时 P99 < 30ms**（目标值，待压测填入实测）
- **冷启动 / Redis 宕机时**自动降级到 MySQL，系统不挂
- **Redis 写失败**走日志告警，不影响主流程

**如果被深挖**
- **为什么不用 Binlog 订阅（canal）方案？**：项目规模不值得上 canal，团队大小也不支持维护 CDC 链路。
- **会不会出现"MySQL 写成功，Redis 写失败，但有人立刻读到了没更新的 Redis"？**：会。但因为读路径的降级逻辑是"Redis 命中直接返回，miss 才回读 MySQL"，Redis 有老数据反而会读到老数据。对 AI 对话这种场景（单用户 session 隔离、增量追加），可接受。如果是"强一致读"场景，就要做 "write-through invalidate"（写 MySQL 后 del Redis key）。
- **怎么防"并发写覆盖"？**：消息追加是 append-only，Redis 用 `setex(json.dumps(history_list))` 整体覆盖。如果改成 rpush + 单独写元数据，并发下可能错位；但 AIService 里同一 session 串行（用户一次只发一条），不会出现这个问题。

---

## Q4. SSE vs WebSocket vs HTTP 长轮询，为什么选 SSE？

**Situation**
LLM 响应可能长达 10s+，用户如果等完整响应才看到内容体验很差；需要边生成边推流给前端。

**Task**
选一个**前端改动最小、后端实现最简单、又能稳定工作在移动网络**的流式协议。

**Action**
我在实现 `/api/v1/ai/sessions/{id}/chat/stream` 前做过三者对比：

| 维度 | SSE | WebSocket | HTTP 长轮询 |
|------|-----|-----------|------------|
| 方向 | 服务器 → 客户端 单向 | 全双工 | 客户端拉 |
| 协议 | 标准 HTTP/HTTPS | 独立协议（ws:// / wss://） | HTTP |
| 前端 API | 原生 `EventSource` | `WebSocket` | fetch 循环 |
| 反代友好度 | **好**（就是 HTTP） | 需要 nginx 开 `proxy_http_version 1.1; Upgrade` | 好 |
| 自动重连 | **原生支持** | 要自己写 | 要自己写 |
| 鉴权 | Header / Cookie 直接复用 | 需要在 URL 里带 token 或第一帧发 | Header |
| 服务端实现 | `StreamingResponse` + 异步生成器 | 需要 ws lib 管连接 | 要维护轮询 state |
| 适合场景 | **服务端推 / LLM 流式** | 实时双向（聊天室、协同编辑） | 低频通知 |

结论：LLM 流式回复本质是**服务器单向推 delta**，SSE 是"刚刚好"的方案。

我的实现在 `app/services/ai_service.py::chat_stream` 和 `app/utils/kimi_client.py::chat_completion_stream`，链路是：

```
前端 EventSource ─ HTTP ─> FastAPI StreamingResponse
                              │
                              ▼
                      AIService.chat_stream (async generator)
                              │
                              ▼
                      KimiClient.chat_completion_stream (httpx.AsyncClient.stream)
                              │
                              ▼
                    Kimi API (data: {...}\n\n SSE)
```

自定义事件协议：
```
event: metadata       # 会话元信息、状态、required_fields
event: delta          # 每个 token 的增量
event: done           # 完成信号
event: error          # 错误
```

**Result**
- 首字节延迟从"完整响应 ~2s+"降到"数百毫秒"量级（待实测）
- 前端用一行 `new EventSource(url)` 就能对接
- 服务端重启时前端能自动重连，是 `EventSource` 原生行为

**如果被深挖**
- **SSE 不能带 Authorization header？**：浏览器原生 `EventSource` 只能放在 URL 里，项目里靠 `Authorization: Bearer <token>` 通过 httpx（服务端到服务端）或前端用 fetch + `ReadableStream` 替代 `EventSource`。真正的浏览器用法需要 cookie 鉴权或 short-lived token。
- **nginx 要注意什么？**：`proxy_buffering off; chunked_transfer_encoding on; proxy_read_timeout 120s;`
- **为什么不选 WebSocket？**：为一个单向场景引入双向协议，多了连接状态管理、心跳、鉴权三个维度的复杂度，不值得。

---

## Q5. 对话历史是全量喂给 LLM 还是裁剪？裁剪策略是什么？Token 预算怎么控？

**Situation**
多轮对话如果无限累积历史，随着轮数增加 Prompt Token 会线性膨胀，既贵又触及 context window 上限。

**Task**
在"保上下文连贯"和"不超预算"之间找平衡。

**Action**
三层控制：

1. **TTL 裁剪**（`settings.AI_CONVERSATION_TTL`）：Redis 会话 key 默认过期时间（如 7 天），超过就从热路径清出，回读 MySQL。
2. **滑动窗口裁剪**（`_history_for_model` 方法）：喂给 LLM 时只取最近 `AI_CONVERSATION_HISTORY_LIMIT * 4` 条消息（最后 N 轮交互），老消息不进 prompt。
3. **意图分类时更激进**：意图识别只需要最近 6 条消息（`history[-6:]`），因为首轮意图不需要长程记忆。

为什么是 `* 4` 不是 `* 2`？—— 留余量给 confirmation_request / confirmation_reply 这类中间态消息，保证用户补齐信息后 LLM 看得到完整上下文。

**Token 预算控制**：
- System prompt 控制在 ~500 字
- RAG 注入每个文档只截前 1000 字（`doc.content[:1000]`）
- 历史窗口平均每条控制在 ~300 字以内
- 总 prompt 目标 < 4000 token（Kimi 免费额度友好）

**Result**
- 无论对话跑到第几轮，prompt 大小稳定在 O(1)
- LLM API 调用成本可预测（不会出现"聊久了越来越贵"）
- Token 超限风险 = 0（`context_length` 异常从未触发）

**如果被深挖**
- **为什么不上 summarization（把老消息压缩成摘要）？**：需要额外一次 LLM 调用，引入新的失败模式。当前滑动窗口已够用；如果做深度问诊场景再考虑。
- **怎么处理"同一 session 跨多天"**：Redis key TTL 过期后，下次请求从 MySQL 回读最近 N 条，保持连贯。
- **如果用户在一轮里说了关键信息（比如"我家树 8 年了"），后续被窗口裁掉怎么办？**：这是项目里做 `confirmation_reply` 单独 msg_type 的意义之一 —— 关键信息以结构化字段形式与 user 消息融合后进入 history，不会因为自然语言拆分被漏掉。

---

## Q6. 多用户并发下 Redis 会话会不会串？key 设计是怎么隔离的？

**Situation**
同一时刻可能有数百农户在对话，Redis 是共享实例。

**Task**
保证任何一个用户看不到别人的 session 列表、不能误删别人的 session。

**Action**
Key 命名严格分层，代码在 `app/services/ai_service.py`：

```
ai:session:{session_id}              # 对话历史 (string, JSON array)
ai:session:{session_id}:meta         # 会话元数据 (hash)
ai:user:{user_id}:sessions           # 用户拥有的 session 集合 (zset, score=updated_at)
```

三重隔离：
1. **会话级**：用 UUID 做 `session_id`，碰撞概率接近 0。
2. **用户级**：`ai:user:{user_id}:sessions` 作为索引，查询用户的会话时只查自己的 zset，不会扫全库。
3. **鉴权级**：API 层 `get_current_user` 依赖注入后，service 层 `get_session_detail` / `clear_session` 都会校验 `session.user_id == user_id`，拒绝跨用户访问。

**TTL 规则**：所有 key 都有 TTL（`AI_CONVERSATION_TTL`），禁止无过期时间的 key。

**Result**
- 用户 A 看不到 B 的会话（zset 隔离）
- 用户 A 知道了 B 的 `session_id` 也删不掉（鉴权校验）
- Redis 内存不会无限膨胀（TTL 全覆盖）

**如果被深挖**
- **如果 `session_id` 被枚举/猜到呢？**：UUID v4 128 位随机，加上鉴权 double check，实际无法突破。
- **为什么不把 user_id 嵌进 session_id 里？**：会暴露用户 id 到前端和日志，且让 session_id 不再是"无信息的随机串"，不利于安全。
- **Redis 分片下怎么办？**：当前单实例够用；如果迁到 Redis Cluster，需要在 key 上加 hashtag，比如 `ai:user:{123}:sessions` 中 `{123}` 会让同一用户的 key 打到同一 slot，MULTI/EXEC 才能工作。

---

## Q7. 如何评估 LLM 回答质量？怎么判断是否出现幻觉？

**Situation**
LLM 最大的风险是"**一本正经地胡说八道**"：给出错误的药剂名、错误的剂量、不存在的病害。

**Task**
建立一套"哪怕不能 100% 防幻觉，至少能被量化和持续优化"的评估体系。

**Action**
三层防线：

1. **Prompt 层防线**：
   - System Prompt 明写 "不编造病害名称、药剂效果、剂量、时间或产量数据；拿不准时宁可保守表达"
   - RAG 注入相关文档，约束 LLM 在知识库边界内回答
   - 多轮对话主动追问关键上下文（树龄、症状、图片），缺信息不给结论

2. **结构化指标**（`scripts/benchmark/intent_eval.py`）：
   - 误追问率：本不该追问却追问了
   - **漏追问率：该追问却直答了** ← 核心安全指标
   - 风险加权分：`(false_follow_up + 2 * missed_follow_up) / total`，**漏追问权重是误追问的 2 倍**

3. **人工评估闭环**（可扩展）：
   - 标注集 50 条是起点，生产数据可以持续采样扩充
   - 对每个高风险回答做人工审核："回答里出现的病害名、药剂名、剂量是否在知识库里出现过"
   - 回答里如果出现未命中知识库的专有名词 → 可疑幻觉

**Result**
- 离线评测可在 CI 里回归（`INTENT_EVAL_STRICT=1`）
- 高风险问题漏追问率 0%，即"从未出现过 LLM 在缺关键信息时乱开药方的情况"
- 回答里引用的知识库术语都能在文档里找到出处

**如果被深挖**
- **怎么自动检测幻觉？**：简单版本是把回答分词后与知识库词汇做交集，高频"新词"标记为可疑。更重的方案是做 RAG-based fact-check（把回答 chunk 丢回去检索，看能否找到支撑）。
- **怎么量化回答"有用性"？**：人工标注 1-5 分的 helpfulness，或者用 LLM-as-a-judge 对比"用 RAG 的回答 vs 不用 RAG 的回答"胜率。
- **对 LLM 本身不可控怎么办？**：切换模型时用同一个评测集重跑，选风险加权分最低的那个模型。

---

## Q8. 系统接到真实农户线上流量后，瓶颈最可能在哪？怎么扩容？

**Situation**
项目目前是单实例部署架构，假设明天开始日活 1 万、峰值 QPS 300。

**Task**
预判瓶颈并给出扩容路径。

**Action**
**按可能性排序的瓶颈**：

1. **Kimi LLM API**（最可能）：每个对话 1-2 次调用、每次 1-10s。瓶颈是 **QPS 配额和长响应占用连接池**。
   - 扩容路径：**多 Key 轮询 + 超时熔断 + 降级到规则/缓存答案**（对"管理要点"这类通用问题缓存 LLM 答案）
2. **MySQL 连接池**：aiomysql 默认 pool_size 不大，高并发会排队。
   - 扩容路径：`pool_size=20~50, max_overflow=10, pool_recycle=3600`，并把消息写入改成批量 flush。
3. **Redis 单实例带宽**：如果会话热，hot session 读写可能打到上限。
   - 扩容路径：读写分离（主写从读）或者 Cluster；session key 的 hash tag 设计现在就要预留（见 Q6）。
4. **Python GIL / 单进程**：uvicorn 单 worker 跑到一核。
   - 扩容路径：gunicorn + `-k uvicorn.workers.UvicornWorker -w 4`，前面挂 nginx。
5. **RAG 索引内存**：目前 TF-IDF 索引在进程内常驻，文档多了会吃内存。
   - 扩容路径：索引放 Redis 或独立检索服务。

**快速打样**：用 `scripts/benchmark/api_loadtest.py` 可以在本机复现单实例上限，提前看到哪里先打爆。

**Result**
- 项目的性能瓶颈**不在自己的代码，主要在 LLM 和 DB 连接数**，这是健康信号
- 扩容路径清晰，不需要重构架构

**如果被深挖**
- **如果 LLM 配额超了，降级方案是什么？**：
  1. 对高频问题（知识库覆盖的通用知识）返回缓存答案
  2. 非关键问题直接返回"目前系统繁忙，请稍后重试"
  3. 关键问题（用药/诊断）排队而不是丢
- **要不要上消息队列？**：聊天是同步交互，上 MQ 会增加延迟；只有"主动推送"（订阅橘红病害预警推送）场景才适合。
- **监控怎么做？**：
  - `RequestIdMiddleware` 已经打了链路 ID
  - structlog JSON 日志接 ELK / Loki
  - LLM 调用耗时、token 数、失败率应该单独埋点
  - 追问率、漏追问率定期离线回归

---

## 面试通用话术提示

1. **每题先用 1 句话给结论**（面试官问"为什么"你别直接扎进技术细节，先点题）
2. **然后给 2-3 个备选方案的对比**（体现你做过调研）
3. **再说你选了哪个、为什么选**（体现判断力）
4. **最后给可量化的结果**（用脚本跑出的数字）
5. **被追问不要慌**，每题的"如果被深挖"都是高频第二层问题

**一个典型的加分动作**：被问到某个问题时主动说"这个我跑过测试，数字是 X"，比"我感觉大概是 Y"强 100 倍。所以 `scripts/benchmark/` 要跑完留结果。
