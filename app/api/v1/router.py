from fastapi import APIRouter

from app.api.v1.endpoints import ai, auth, oss, users, smart_park, article, banner, recipe, favorite, zone, exhibition

api_v1_router = APIRouter()
api_v1_router.include_router(auth.router)
api_v1_router.include_router(users.router)
api_v1_router.include_router(ai.router)
api_v1_router.include_router(oss.router)
api_v1_router.include_router(smart_park.router)
api_v1_router.include_router(article.router)
api_v1_router.include_router(banner.router)
api_v1_router.include_router(recipe.router)
api_v1_router.include_router(favorite.router)
api_v1_router.include_router(zone.router)
api_v1_router.include_router(exhibition.router)
