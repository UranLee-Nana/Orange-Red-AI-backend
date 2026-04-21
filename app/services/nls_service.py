import asyncio
import json
import time

from app.core.config import settings
from app.core.exceptions import BusinessError
from app.schemas.speech import SpeechRecognitionConfigOut


class NLSService:
    def __init__(self) -> None:
        self._refresh_settings()

    def _refresh_settings(self) -> None:
        self.access_key_id = settings.NLS_ACCESS_KEY_ID
        self.access_key_secret = settings.NLS_ACCESS_KEY_SECRET
        self.app_key = settings.NLS_APP_KEY
        self.url = settings.NLS_URL
        self.region_id = settings.NLS_REGION_ID
        self.meta_domain = settings.NLS_META_DOMAIN
        self.audio_format = settings.NLS_AUDIO_FORMAT
        self.sample_rate = settings.NLS_SAMPLE_RATE
        self.enable_intermediate_result = settings.NLS_ENABLE_INTERMEDIATE_RESULT
        self.enable_punctuation_prediction = settings.NLS_ENABLE_PUNCTUATION_PREDICTION
        self.enable_inverse_text_normalization = settings.NLS_ENABLE_INVERSE_TEXT_NORMALIZATION

    def _validate_settings(self) -> None:
        missing_fields: list[str] = []
        if not self.access_key_id:
            missing_fields.append("NLS_ACCESS_KEY_ID")
        if not self.access_key_secret:
            missing_fields.append("NLS_ACCESS_KEY_SECRET")
        if not self.app_key:
            missing_fields.append("NLS_APP_KEY")
        if not self.url:
            missing_fields.append("NLS_URL")
        if not self.region_id:
            missing_fields.append("NLS_REGION_ID")
        if not self.meta_domain:
            missing_fields.append("NLS_META_DOMAIN")
        if missing_fields:
            raise BusinessError(
                code="NLS_CONFIG_MISSING",
                message=f"NLS 配置缺失: {', '.join(missing_fields)}",
                status_code=500,
            )

    def _create_token_sync(self) -> tuple[str, int]:
        self._refresh_settings()
        self._validate_settings()
        try:
            from aliyunsdkcore.client import AcsClient
            from aliyunsdkcore.request import CommonRequest

            client = AcsClient(self.access_key_id, self.access_key_secret, self.region_id)
            request = CommonRequest()
            request.set_method("POST")
            request.set_domain(self.meta_domain)
            request.set_version("2019-02-28")
            request.set_action_name("CreateToken")
            response = client.do_action_with_exception(request)
            payload = json.loads(response)
            token_payload = payload.get("Token")
            if not isinstance(token_payload, dict):
                raise BusinessError(
                    code="NLS_TOKEN_ERROR",
                    message="NLS Token 响应缺少 Token 字段",
                    status_code=500,
                )
            token = token_payload.get("Id")
            expire_time = token_payload.get("ExpireTime")
            if not isinstance(token, str) or not isinstance(expire_time, (int, float, str)):
                raise BusinessError(
                    code="NLS_TOKEN_ERROR",
                    message="NLS Token 响应格式异常",
                    status_code=500,
                )
            return token, int(expire_time)
        except BusinessError:
            raise
        except Exception as exc:
            raise BusinessError(
                code="NLS_TOKEN_ERROR",
                message=f"获取 NLS Token 失败: {exc}",
                status_code=500,
            ) from exc

    async def get_recognition_config(self) -> SpeechRecognitionConfigOut:
        token, expire_time = await asyncio.to_thread(self._create_token_sync)
        expires_in = max(expire_time - int(time.time()), 0)
        return SpeechRecognitionConfigOut(
            token=token,
            app_key=self.app_key,
            url=self.url,
            expire_time=expire_time,
            expires_in=expires_in,
            format=self.audio_format,
            sample_rate=self.sample_rate,
            enable_intermediate_result=self.enable_intermediate_result,
            enable_punctuation_prediction=self.enable_punctuation_prediction,
            enable_inverse_text_normalization=self.enable_inverse_text_normalization,
        )
