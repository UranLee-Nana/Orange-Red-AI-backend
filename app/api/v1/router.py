from fastapi import APIRouter

from app.api.v1.endpoints import (
    admin,
    adopt,
    ai,
    article,
    auth,
    banner,
    exhibition,
    favorite,
    grid,
    oss,
    recipe,
    smart_park,
    speech,
    users,
    zone,
)

api_v1_router = APIRouter()
api_v1_router.include_router(auth.router)
api_v1_router.include_router(admin.router)
api_v1_router.include_router(users.router)
api_v1_router.include_router(adopt.router)
api_v1_router.include_router(ai.router)
api_v1_router.include_router(oss.router)
api_v1_router.include_router(smart_park.router)
api_v1_router.include_router(article.router)
api_v1_router.include_router(banner.router)
api_v1_router.include_router(recipe.router)
api_v1_router.include_router(favorite.router)
api_v1_router.include_router(grid.router)
api_v1_router.include_router(zone.router)
api_v1_router.include_router(exhibition.router)
api_v1_router.include_router(speech.router)
