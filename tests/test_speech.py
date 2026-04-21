import pytest
from httpx import AsyncClient

import app.services.nls_service as nls_service_module
from app.schemas.speech import SpeechRecognitionConfigOut


@pytest.mark.asyncio
async def test_get_recognition_config(auth_client: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_get_recognition_config(
        _self: nls_service_module.NLSService,
    ) -> SpeechRecognitionConfigOut:
        return SpeechRecognitionConfigOut(
            token="mock-token",
            app_key="mock-app-key",
            url="wss://nls-gateway-cn-shanghai.aliyuncs.com/ws/v1",
            expire_time=1893456000,
            expires_in=3600,
            format="pcm",
            sample_rate=16000,
            enable_intermediate_result=True,
            enable_punctuation_prediction=True,
            enable_inverse_text_normalization=True,
        )

    monkeypatch.setattr(
        nls_service_module.NLSService,
        "get_recognition_config",
        fake_get_recognition_config,
    )

    resp = await auth_client.get("/api/v1/speech/recognition-config")

    assert resp.status_code == 200
    assert resp.json() == {
        "token": "mock-token",
        "app_key": "mock-app-key",
        "url": "wss://nls-gateway-cn-shanghai.aliyuncs.com/ws/v1",
        "expire_time": 1893456000,
        "expires_in": 3600,
        "format": "pcm",
        "sample_rate": 16000,
        "enable_intermediate_result": True,
        "enable_punctuation_prediction": True,
        "enable_inverse_text_normalization": True,
    }


@pytest.mark.asyncio
async def test_get_recognition_config_requires_auth(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/speech/recognition-config")

    assert resp.status_code == 403
