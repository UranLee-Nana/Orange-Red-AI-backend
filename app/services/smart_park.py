"""智慧游园 Service"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessError
from app.repositories.smart_park import SmartParkRepository
from app.repositories.park_favorite import ParkFavoriteRepository
from app.schemas.smart_park import (
    SmartParkListItem,
    SmartParkListResponse,
    SmartParkDetailOut,
    FavoriteActionResponse,
)


class SmartParkService:
    """智慧游园业务逻辑层"""

    def __init__(self, db: AsyncSession):
        self.repo = SmartParkRepository(db)
        self.favorite_repo = ParkFavoriteRepository(db)

    async def get_park_list(
        self,
        page: int = 1,
        page_size: int = 20,
        keyword: str | None = None,
        user_id: int | None = None,
    ) -> SmartParkListResponse:
        """
        获取游园列表

        Args:
            page: 页码
            page_size: 每页数量
            keyword: 关键词搜索
            user_id: 用户 ID（用于查询收藏状态）

        Returns:
            游园列表响应
        """
        parks, total = await self.repo.get_list(page, page_size, keyword)

        # 批量查询收藏状态
        favorited_ids = set()
        if user_id and parks:
            park_ids = [park.id for park in parks]
            favorited_ids = await self.favorite_repo.get_favorited_park_ids(user_id, park_ids)

        items = []
        for park in parks:
            item = SmartParkListItem.model_validate(park)
            item.is_favorited = park.id in favorited_ids
            items.append(item)

        return SmartParkListResponse(
            total=total,
            page=page,
            page_size=page_size,
            items=items,
        )

    async def get_park_detail(self, park_id: int, user_id: int | None = None) -> SmartParkDetailOut:
        """
        获取游园详情

        Args:
            park_id: 游园 ID
            user_id: 用户 ID（用于查询收藏状态）

        Returns:
            游园详情

        Raises:
            BusinessError: 游园不存在或未启用
        """
        park = await self.repo.get_by_id(park_id)

        if not park or not park.is_active:
            raise BusinessError(
                code="PARK_NOT_FOUND",
                message="游园不存在或未启用",
                status_code=404,
            )

        # 格式化开放时间
        open_time = f"{park.open_time_start.strftime('%H:%M:%S')} - {park.open_time_end.strftime('%H:%M:%S')}"

        # 查询收藏状态
        is_favorited = False
        if user_id:
            is_favorited = await self.favorite_repo.is_favorited(user_id, park_id)

        return SmartParkDetailOut(
            id=park.id,
            name=park.name,
            region=park.region,
            address=park.address,
            cover_image=park.cover_image,
            open_time=open_time,
            description=park.description,
            route_map=park.route_map,
            is_favorited=is_favorited,
            created_at=int(park.created_at.timestamp()),
            updated_at=int(park.updated_at.timestamp()),
        )

    async def toggle_favorite(self, user_id: int, park_id: int) -> FavoriteActionResponse:
        """
        切换收藏状态（收藏/取消收藏）

        Args:
            user_id: 用户 ID
            park_id: 游园 ID

        Returns:
            收藏操作响应

        Raises:
            BusinessError: 游园不存在
        """
        # 检查游园是否存在
        park = await self.repo.get_by_id(park_id)
        if not park or not park.is_active:
            raise BusinessError(
                code="PARK_NOT_FOUND",
                message="游园不存在或未启用",
                status_code=404,
            )

        # 检查当前收藏状态
        is_favorited = await self.favorite_repo.is_favorited(user_id, park_id)

        if is_favorited:
            # 取消收藏
            await self.favorite_repo.remove_favorite(user_id, park_id)
            return FavoriteActionResponse(
                success=True,
                is_favorited=False,
                message="取消收藏成功",
            )
        else:
            # 添加收藏
            await self.favorite_repo.add_favorite(user_id, park_id)
            return FavoriteActionResponse(
                success=True,
                is_favorited=True,
                message="收藏成功",
            )

    async def get_my_favorites(
        self, user_id: int, page: int = 1, page_size: int = 20
    ) -> SmartParkListResponse:
        """
        获取我的收藏列表

        Args:
            user_id: 用户 ID
            page: 页码
            page_size: 每页数量

        Returns:
            游园列表响应
        """
        parks, total = await self.favorite_repo.get_user_favorites(user_id, page, page_size)

        # 收藏列表中的所有游园都是已收藏状态
        items = []
        for park in parks:
            item = SmartParkListItem.model_validate(park)
            item.is_favorited = True
            items.append(item)

        return SmartParkListResponse(
            total=total,
            page=page,
            page_size=page_size,
            items=items,
        )
