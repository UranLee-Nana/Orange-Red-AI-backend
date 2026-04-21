# 阿里云 NLS 语音识别前端接入说明

## 1. 方案说明

当前项目的语音识别接入方式是：

- 前端先调用后端接口 `GET /api/v1/speech/recognition-config`
- 后端返回阿里云 NLS 所需的临时 `token`、`app_key`、`url` 和识别参数
- 前端再直接连接阿里云 NLS 的 WebSocket 服务进行实时语音转文字
- 识别结果由阿里云 WebSocket 事件实时返回给前端

也就是说：

- 后端负责安全鉴权，不把阿里云 `AccessKey Secret` 暴露给前端
- 前端负责录音、建立 WebSocket、发送音频流、接收转写结果

## 2. 前端接入流程

完整流程如下：

1. 用户登录，前端拿到业务系统的 Bearer Token
2. 前端调用后端接口 `/api/v1/speech/recognition-config`
3. 后端返回 NLS 临时配置
4. 前端用返回的 `token` 拼接阿里云 WebSocket 地址
5. WebSocket 建立成功后，先发送 `StartTranscription` 指令
6. 收到 `TranscriptionStarted` 事件后，再开始发送音频二进制流
7. 持续接收 `TranscriptionResultChanged` 和 `SentenceEnd` 事件，实时展示转写文本
8. 录音结束时发送 `StopTranscription` 指令
9. 收到 `TranscriptionCompleted` 后关闭连接

## 3. 后端接口说明

### 3.1 获取识别配置

**接口地址**

```http
GET /api/v1/speech/recognition-config
Authorization: Bearer {token}
```

**响应示例**

```json
{
  "token": "your-nls-token",
  "app_key": "37qMJiQqFkaV95Oz",
  "url": "wss://nls-gateway-cn-shanghai.aliyuncs.com/ws/v1",
  "expire_time": 1893456000,
  "expires_in": 3600,
  "format": "pcm",
  "sample_rate": 16000,
  "enable_intermediate_result": true,
  "enable_punctuation_prediction": true,
  "enable_inverse_text_normalization": true
}
```

**字段说明**

- `token`：阿里云 NLS 临时 Token
- `app_key`：阿里云 NLS 项目 AppKey
- `url`：阿里云 WebSocket 服务地址
- `expire_time`：Token 过期时间戳
- `expires_in`：Token 剩余有效时长（秒）
- `format`：音频格式，当前后端默认返回 `pcm`
- `sample_rate`：采样率，当前后端默认返回 `16000`
- `enable_intermediate_result`：是否返回中间识别结果
- `enable_punctuation_prediction`：是否自动补标点
- `enable_inverse_text_normalization`：是否把中文数字转成阿拉伯数字

## 4. 前端 TypeScript 类型定义

```ts
type SpeechRecognitionConfig = {
  token: string
  app_key: string
  url: string
  expire_time: number
  expires_in: number
  format: string
  sample_rate: number
  enable_intermediate_result: boolean
  enable_punctuation_prediction: boolean
  enable_inverse_text_normalization: boolean
}

type NlsHeader = {
  message_id: string
  task_id: string
  namespace: string
  name: string
  appkey?: string
  status?: number
  status_message?: string
}

type NlsMessage<T = Record<string, unknown>> = {
  header: NlsHeader
  payload?: T
}
```

## 5. 获取识别配置示例

```ts
async function fetchSpeechRecognitionConfig(token: string): Promise<SpeechRecognitionConfig> {
  const response = await fetch("/api/v1/speech/recognition-config", {
    method: "GET",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  })

  if (!response.ok) {
    const text = await response.text()
    throw new Error(`获取语音识别配置失败: ${response.status} ${text}`)
  }

  return response.json()
}
```

## 6. 建立阿里云 WebSocket 连接

阿里云 NLS WebSocket 地址需要把临时 Token 拼到查询参数中：

```ts
function createNlsWebSocket(config: SpeechRecognitionConfig): WebSocket {
  const wsUrl = `${config.url}?token=${encodeURIComponent(config.token)}`
  return new WebSocket(wsUrl)
}
```

## 7. 生成 message_id 和 task_id

阿里云要求：

- `task_id`：整个识别会话保持不变
- `message_id`：每次发送控制消息时都要重新生成
- 两者都建议使用 **32 位 hex 字符串**

```ts
function createHex32Id(): string {
  return Array.from(crypto.getRandomValues(new Uint8Array(16)))
    .map((value) => value.toString(16).padStart(2, "0"))
    .join("")
}
```

## 8. 发送 StartTranscription 指令

WebSocket 连接建立后，先发一条文本帧 JSON，启动识别任务。

```ts
function sendStartTranscription(ws: WebSocket, config: SpeechRecognitionConfig, taskId: string) {
  const message = {
    header: {
      appkey: config.app_key,
      message_id: createHex32Id(),
      task_id: taskId,
      namespace: "SpeechTranscriber",
      name: "StartTranscription",
    },
    payload: {
      format: config.format,
      sample_rate: config.sample_rate,
      enable_intermediate_result: config.enable_intermediate_result,
      enable_punctuation_prediction: config.enable_punctuation_prediction,
      enable_inverse_text_normalization: config.enable_inverse_text_normalization,
    },
  }

  ws.send(JSON.stringify(message))
}
```

## 9. 发送 StopTranscription 指令

录音结束时发送停止指令。

```ts
function sendStopTranscription(ws: WebSocket, config: SpeechRecognitionConfig, taskId: string) {
  const message = {
    header: {
      appkey: config.app_key,
      message_id: createHex32Id(),
      task_id: taskId,
      namespace: "SpeechTranscriber",
      name: "StopTranscription",
    },
  }

  ws.send(JSON.stringify(message))
}
```

## 10. 浏览器录音要求

当前后端默认返回的是：

- `format = pcm`
- `sample_rate = 16000`

因此前端录音时要尽量满足：

- 单声道
- 16 bit PCM
- 16000Hz

如果你前端已经有录音模块，只要最终能拿到 **16k 单声道 PCM 二进制**，就可以直接发给阿里云。

## 11. PCM 数据转换示例

浏览器麦克风原始数据通常是 `Float32Array`，需要转换成 16 bit PCM。

```ts
function downsampleBuffer(buffer: Float32Array, inputSampleRate: number, outputSampleRate: number): Float32Array {
  if (outputSampleRate === inputSampleRate) {
    return buffer
  }

  const sampleRateRatio = inputSampleRate / outputSampleRate
  const newLength = Math.round(buffer.length / sampleRateRatio)
  const result = new Float32Array(newLength)

  let offsetResult = 0
  let offsetBuffer = 0

  while (offsetResult < result.length) {
    const nextOffsetBuffer = Math.round((offsetResult + 1) * sampleRateRatio)
    let accum = 0
    let count = 0

    for (let i = offsetBuffer; i < nextOffsetBuffer && i < buffer.length; i += 1) {
      accum += buffer[i]
      count += 1
    }

    result[offsetResult] = count > 0 ? accum / count : 0
    offsetResult += 1
    offsetBuffer = nextOffsetBuffer
  }

  return result
}

function floatTo16BitPCM(input: Float32Array): ArrayBuffer {
  const buffer = new ArrayBuffer(input.length * 2)
  const view = new DataView(buffer)

  for (let i = 0; i < input.length; i += 1) {
    const sample = Math.max(-1, Math.min(1, input[i]))
    view.setInt16(i * 2, sample < 0 ? sample * 0x8000 : sample * 0x7fff, true)
  }

  return buffer
}
```

## 12. 分片发送音频流

阿里云文档建议单次发送音频大小控制在 `1600` 或 `3200` 字节。

下面示例把 PCM 数据缓存后按 `3200` 字节切片发送：

```ts
function concatUint8Array(a: Uint8Array, b: Uint8Array): Uint8Array {
  const result = new Uint8Array(a.length + b.length)
  result.set(a, 0)
  result.set(b, a.length)
  return result
}

function createPcmChunkSender(ws: WebSocket, chunkSize = 3200) {
  let pending = new Uint8Array(0)

  return {
    push(buffer: ArrayBuffer) {
      pending = concatUint8Array(pending, new Uint8Array(buffer))

      while (pending.length >= chunkSize) {
        ws.send(pending.slice(0, chunkSize))
        pending = pending.slice(chunkSize)
      }
    },
    flush() {
      if (pending.length > 0) {
        ws.send(pending)
        pending = new Uint8Array(0)
      }
    },
  }
}
```

## 13. 一个浏览器端最小接入示例

下面示例展示核心调用链路：

```ts
async function startSpeechRecognition(bearerToken: string) {
  const config = await fetchSpeechRecognitionConfig(bearerToken)
  const taskId = createHex32Id()
  const ws = createNlsWebSocket(config)
  const sender = createPcmChunkSender(ws)

  let mediaStream: MediaStream | null = null
  let audioContext: AudioContext | null = null
  let processor: ScriptProcessorNode | null = null
  let source: MediaStreamAudioSourceNode | null = null
  let started = false

  ws.onopen = async () => {
    sendStartTranscription(ws, config, taskId)
  }

  ws.onmessage = async (event) => {
    const data: NlsMessage<{
      index?: number
      time?: number
      result?: string
      session_id?: string
    }> = JSON.parse(event.data)

    const eventName = data.header.name

    if (eventName === "TranscriptionStarted" && !started) {
      started = true
      mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true })
      audioContext = new AudioContext()
      source = audioContext.createMediaStreamSource(mediaStream)
      processor = audioContext.createScriptProcessor(4096, 1, 1)

      source.connect(processor)
      processor.connect(audioContext.destination)

      processor.onaudioprocess = (audioEvent) => {
        const input = audioEvent.inputBuffer.getChannelData(0)
        const downsampled = downsampleBuffer(input, audioContext!.sampleRate, config.sample_rate)
        const pcmBuffer = floatTo16BitPCM(downsampled)
        sender.push(pcmBuffer)
      }
      return
    }

    if (eventName === "TranscriptionResultChanged") {
      const partialText = data.payload?.result || ""
      console.log("中间结果", partialText)
      return
    }

    if (eventName === "SentenceEnd") {
      const finalSentence = data.payload?.result || ""
      console.log("一句结束", finalSentence)
      return
    }

    if (eventName === "TranscriptionCompleted") {
      console.log("识别完成")
      ws.close()
    }
  }

  ws.onerror = (error) => {
    console.error("NLS WebSocket 错误", error)
  }

  const stop = () => {
    if (processor) {
      processor.disconnect()
      processor.onaudioprocess = null
      processor = null
    }

    if (source) {
      source.disconnect()
      source = null
    }

    if (mediaStream) {
      mediaStream.getTracks().forEach((track) => track.stop())
      mediaStream = null
    }

    if (audioContext) {
      void audioContext.close()
      audioContext = null
    }

    sender.flush()
    sendStopTranscription(ws, config, taskId)
  }

  return {
    stop,
    socket: ws,
  }
}
```

## 14. 前端页面推荐处理方式

建议前端页面维护这几个状态：

- `idle`：未开始录音
- `connecting`：正在获取配置并建立 WebSocket
- `recording`：正在采集音频
- `recognizing`：正在持续接收识别结果
- `completed`：识别完成
- `error`：识别失败

建议维护两个文本变量：

- `partialText`：显示中间识别结果
- `finalText`：累计每句最终结果

推荐逻辑：

- 收到 `TranscriptionResultChanged` 时更新 `partialText`
- 收到 `SentenceEnd` 时把句子追加到 `finalText`
- 用户点击停止时调用 `stop()`

## 15. 常见问题

### 15.1 为什么 WebSocket 一连接就断开

优先检查：

- `token` 是否过期
- `message_id` 和 `task_id` 是否为 32 位 hex 字符串
- 是否先发了 `StartTranscription`
- 音频是不是按二进制帧发送

### 15.2 为什么没有识别结果

优先检查：

- 是否在收到 `TranscriptionStarted` 后才开始发音频
- 音频是否为单声道
- 采样率是否和后端返回的 `sample_rate` 一致
- 前端发送的是否是 PCM 二进制，而不是字符串或 JSON

### 15.3 为什么识别结果乱码或不准

优先检查：

- PCM 是否是 16 bit little-endian
- 是否做了 16k 重采样
- 是否用了浏览器默认录音格式但仍按 `pcm` 告诉阿里云

### 15.4 浏览器中能不能直接用 MediaRecorder

如果当前后端返回的是 `pcm`，则不建议直接把 `MediaRecorder` 默认输出的数据原样发送给阿里云。

原因是 `MediaRecorder` 通常输出的是 `webm/opus` 或其他封装格式，和当前后端返回的 `pcm` 不一致。

如果你希望走 `MediaRecorder` 路线，需要把前端实际输出格式和后端配置的 `format` 保持一致，并确认阿里云项目支持对应格式。

## 16. 接入建议

- 前端每次开始录音前都重新调用一次 `/api/v1/speech/recognition-config`
- 不要缓存过期太久的 `token`
- 开发环境也尽量使用 HTTPS 页面，避免浏览器麦克风权限问题
- 如果页面上已经有聊天输入框，可以把 `SentenceEnd` 的结果实时回填到输入框
- 如果只想要一句最终结果，可以只消费 `SentenceEnd`
- 如果想做“边说边显示”，同时消费 `TranscriptionResultChanged`

## 17. 总结

当前这套语音识别前端接入方式可以理解为：

- 后端负责：生成临时鉴权配置
- 前端负责：录音、连接阿里云 WebSocket、发送音频、接收文本

你前端真正要接的只有两部分：

- `GET /api/v1/speech/recognition-config`
- 阿里云 NLS WebSocket 协议

如果后续要改成“前端只传音频给后端，后端统一返回文本”，则需要后端额外再实现一层代转写接口。
