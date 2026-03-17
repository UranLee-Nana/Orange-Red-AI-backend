"""Kimi API 客户端封装"""

import httpx
from typing import Any

from app.core.config import settings
from app.core.exceptions import BusinessError


class KimiClient:
    """Kimi API 异步客户端"""

    def __init__(self):
        self.api_key = settings.KIMI_API_KEY
        self.api_base = settings.KIMI_API_BASE
        self.model = settings.KIMI_MODEL
        self.max_tokens = settings.KIMI_MAX_TOKENS
        self.temperature = settings.KIMI_TEMPERATURE

    def _refresh_settings(self) -> None:
        self.api_key = settings.KIMI_API_KEY
        self.api_base = settings.KIMI_API_BASE
        self.model = settings.KIMI_MODEL
        self.max_tokens = settings.KIMI_MAX_TOKENS
        self.temperature = settings.KIMI_TEMPERATURE

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> str:
        """
        调用 Kimi Chat Completion API

        Args:
            messages: 对话消息列表 [{"role": "user", "content": "..."}]
            temperature: 温度参数（可选）
            max_tokens: 最大 token 数（可选）

        Returns:
            AI 回复内容
        """
        self._refresh_settings()
        if not self.api_key:
            raise RuntimeError("KIMI_API_KEY 未配置")

        url = f"{self.api_base}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature or self.temperature,
            "max_tokens": max_tokens or self.max_tokens,
        }

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()

                # 提取回复内容
                if "choices" in data and len(data["choices"]) > 0:
                    return data["choices"][0]["message"]["content"]
                else:
                    raise BusinessError(
                        code="KIMI_API_ERROR",
                        message="Kimi API 返回格式异常",
                        status_code=500,
                    )

        except httpx.HTTPStatusError as e:
            error_detail = e.response.text if e.response else str(e)
            raise BusinessError(
                code="KIMI_API_ERROR",
                message=f"Kimi API 请求失败: {error_detail}",
                status_code=500,
            )
        except httpx.RequestError as e:
            raise BusinessError(
                code="KIMI_API_ERROR",
                message=f"Kimi API 网络错误: {str(e)}",
                status_code=500,
            )


# 全局单例
kimi_client = KimiClient()
