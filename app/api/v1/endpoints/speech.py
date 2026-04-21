from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.speech import SpeechRecognitionConfigOut
from app.services.nls_service import NLSService

router = APIRouter(prefix="/speech", tags=["Speech"])


@router.get(
    "/recognition-config",
    response_model=SpeechRecognitionConfigOut,
    response_model_exclude_none=True,
)
async def get_recognition_config(
    current_user: User = Depends(get_current_user),
) -> SpeechRecognitionConfigOut:
    service = NLSService()
    return await service.get_recognition_config()
