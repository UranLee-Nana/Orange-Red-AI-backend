from pydantic import BaseModel, Field


class SpeechRecognitionConfigOut(BaseModel):
    token: str = Field(..., description="NLS 临时 Token")
    app_key: str = Field(..., description="NLS 应用 AppKey")
    url: str = Field(..., description="NLS WebSocket 地址")
    expire_time: int = Field(..., description="Token 过期时间戳（秒）")
    expires_in: int = Field(..., description="Token 剩余有效期（秒）")
    format: str = Field(..., description="音频格式")
    sample_rate: int = Field(..., description="采样率")
    enable_intermediate_result: bool = Field(..., description="是否返回中间结果")
    enable_punctuation_prediction: bool = Field(..., description="是否开启标点预测")
    enable_inverse_text_normalization: bool = Field(..., description="是否开启逆文本规范化")
