from fastapi import APIRouter

from app.api.v1.endpoints import ai, auth, oss, users, smart_park, article

api_v1_router = APIRouter()
api_v1_router.include_router(auth.router)
api_v1_router.include_router(users.router)
api_v1_router.include_router(ai.router)
api_v1_router.include_router(oss.router)
api_v1_router.include_router(smart_park.router)
api_v1_router.include_router(article.router)
