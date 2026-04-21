import base64
from datetime import date, datetime
from io import BytesIO
from uuid import uuid4

from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import BusinessError
from app.core.security import ALGORITHM
from app.models.adopt import AdoptMessage, AdoptOrder, AdoptTimelineEvent, AdoptTree
from app.repositories.adopt import (
    AdoptGridSnapshotRepository,
    AdoptMessageRepository,
    AdoptOrderRepository,
    AdoptTimelineRepository,
    AdoptTreeRepository,
)
from app.repositories.zone import ZoneRepository
from app.schemas.adopt import (
    AdoptMessageItem,
    AdoptMessageListData,
    AdoptOrderDetailData,
    AdoptOrderTreeOut,
    AdoptPackageItem,
    AdoptPackageListData,
    AdoptQrCodeData,
    AdoptSharedTreeData,
    AdoptTreeItem,
    AdoptTreeListData,
    CreateAdoptOrderData,
    CreateAdoptOrderIn,
    GridSnapshotData,
    OrderPackageOut,
    PaymentInfoOut,
    TimelineItemOut,
    TimelineListData,
    TreeActionData,
    WeatherInfoOut,
)

PACKAGE_CATALOG = (
    {"id": 1, "name": "轻享版", "desc": "纯果实+非遗制作", "price": 1080, "tag": "", "period": "年"},
    {"id": 2, "name": "进阶版", "desc": "纯果实+非遗制作+10件工艺品", "price": 1680, "tag": "特惠价", "period": "年"},
    {"id": 3, "name": "尊享版", "desc": "纯果实+非遗制作+20件工艺品", "price": 2280, "tag": "", "period": "年"},
)
PACKAGE_MAP = {item["id"]: item for item in PACKAGE_CATALOG}
ACTION_POWER_DELTA = {"water": 5, "fertilize": 10}
ACTION_MESSAGE_TEXT = {"water": "浇水指令已发送", "fertilize": "施肥指令已发送"}
ACTION_TIMELINE_DESC = {
    "water": "已发起远程浇水，管护系统开始执行补水任务",
    "fertilize": "已发起模拟施肥，管护系统已记录本次施肥任务",
}
ACTION_NOTICE = {
    "water": {
        "tag": "养护提醒",
        "tag_type": "orange",
        "title": "专属橘红树远程浇水已执行",
        "content": "系统已为你的专属橘红树发送浇水指令，当前土壤保湿任务已进入执行状态。",
    },
    "fertilize": {
        "tag": "施肥记录",
        "tag_type": "blue",
        "title": "专属橘红树模拟施肥已记录",
        "content": "系统已记录本次模拟施肥操作，果树养护档案已同步更新。",
    },
}


class AdoptService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.tree_repo = AdoptTreeRepository(db)
        self.order_repo = AdoptOrderRepository(db)
        self.timeline_repo = AdoptTimelineRepository(db)
        self.message_repo = AdoptMessageRepository(db)

    async def get_tree_list(
        self,
        page: int = 1,
        page_size: int = 20,
        keyword: str | None = None,
        yield_level: str | None = None,
        tags: list[str] | None = None,
    ) -> AdoptTreeListData:
        normalized_tags = self._normalize_tags(tags)
        trees, total = await self.tree_repo.get_available_list(page, page_size, keyword, yield_level, normalized_tags)
        return AdoptTreeListData(
            total=total,
            list=[
                AdoptTreeItem(
                    id=tree.id,
                    name=tree.name,
                    age=tree.age_label,
                    estimated_yield=tree.estimated_yield_label,
                    status=tree.status_text,
                    weather_tag=tree.weather_tag,
                    image_url=tree.image_url,
                )
                for tree in trees
            ],
        )

    async def get_package_list(self) -> AdoptPackageListData:
        return AdoptPackageListData(list=[AdoptPackageItem(**item) for item in PACKAGE_CATALOG])

    async def create_order(self, user_id: int, data: CreateAdoptOrderIn) -> CreateAdoptOrderData:
        tree = await self.tree_repo.get_by_id(data.tree_id)
        if tree is None or not tree.is_active:
            raise BusinessError(code="ADOPT_TREE_NOT_FOUND", message="认养树不存在", status_code=404)
        if not tree.is_available:
            raise BusinessError(code="TREE_UNAVAILABLE", message="该橘树已被认养", status_code=409)

        package = PACKAGE_MAP.get(data.package_id)
        if package is None:
            raise BusinessError(code="PACKAGE_NOT_FOUND", message="认养套餐不存在", status_code=404)

        order_no = self._generate_order_no()
        order = AdoptOrder(
            order_no=order_no,
            user_id=user_id,
            tree_id=tree.id,
            package_id=package["id"],
            package_name=package["name"],
            package_price=package["price"],
            status="pending_payment",
        )
        await self.order_repo.create(order)

        tree.is_available = False
        await self.tree_repo.update(tree)

        await self.timeline_repo.create(
            AdoptTimelineEvent(
                tree_id=tree.id,
                event_type="生长记录",
                tag_type="purple",
                event_date=date.today(),
                description=f"认养订单已创建，当前套餐：{package['name']}",
                image_url=None,
                alert_info=None,
            )
        )
        await self.message_repo.create(
            AdoptMessage(
                user_id=user_id,
                tree_id=tree.id,
                tag="服务通知",
                tag_type="orange",
                title="你的专属认养订单已创建",
                content=f"{tree.name} 已成功锁定，当前选择套餐为 {package['name']}，可进入认养详情页查看最新状态。",
                is_read=False,
            )
        )

        await self.db.commit()

        now = datetime.now()
        return CreateAdoptOrderData(
            order_id=order_no,
            status="pending_payment",
            payment_info=PaymentInfoOut(
                time_stamp=str(int(now.timestamp())),
                nonce_str=uuid4().hex[:16],
                package="",
                sign_type="RSA",
                pay_sign="",
            ),
        )

    async def get_order_detail(self, user_id: int, order_no: str) -> AdoptOrderDetailData:
        order = await self.order_repo.get_by_order_no_for_user(order_no, user_id)
        if order is None or order.tree is None:
            raise BusinessError(code="ADOPT_ORDER_NOT_FOUND", message="认养订单不存在", status_code=404)
        return self._build_order_detail(order)

    async def get_my_order_detail(self, user_id: int) -> AdoptOrderDetailData:
        order = await self.order_repo.get_latest_for_user(user_id)
        if order is None or order.tree is None:
            raise BusinessError(code="ADOPT_ORDER_NOT_FOUND", message="当前用户暂无认养记录", status_code=404)
        return self._build_order_detail(order)

    async def get_order_qr_code(self, user_id: int, order_no: str) -> AdoptQrCodeData:
        order = await self.order_repo.get_by_order_no_for_user(order_no, user_id)
        if order is None or order.tree is None:
            raise BusinessError(code="ADOPT_ORDER_NOT_FOUND", message="认养订单不存在", status_code=404)
        if not order.tree.blockchain_hash:
            raise BusinessError(code="BLOCKCHAIN_HASH_MISSING", message="认养树未绑定区块链哈希", status_code=409)

        share_token = self._create_share_token(order.order_no, order.tree_id, order.tree.blockchain_hash)
        share_url = self._build_share_url(share_token)
        qr_code_data_url = self._generate_qr_code_data_url(share_url)

        return AdoptQrCodeData(
            order_id=order.order_no,
            tree_id=order.tree_id,
            blockchain_hash=order.tree.blockchain_hash,
            share_token=share_token,
            share_url=share_url,
            qr_code_data_url=qr_code_data_url,
        )

    async def get_shared_tree(self, share_token: str) -> AdoptSharedTreeData:
        payload = self._decode_share_token(share_token)
        order_no = payload.get("order_no")
        tree_id = payload.get("tree_id")
        blockchain_hash = payload.get("blockchain_hash")

        if not isinstance(order_no, str) or not isinstance(tree_id, int) or not isinstance(blockchain_hash, str):
            raise BusinessError(code="INVALID_SHARE_TOKEN", message="二维码无效或已损坏", status_code=400)

        order = await self.order_repo.get_by_order_no(order_no)
        if order is None or order.tree is None or not order.tree.is_active:
            raise BusinessError(code="ADOPT_ORDER_NOT_FOUND", message="认养订单不存在", status_code=404)
        if order.tree_id != tree_id or order.tree.blockchain_hash != blockchain_hash:
            raise BusinessError(code="INVALID_SHARE_TOKEN", message="二维码无效或已损坏", status_code=400)

        return AdoptSharedTreeData(order_id=order.order_no, tree=self._build_tree_out(order.tree))

    async def get_timeline_by_order(self, user_id: int, order_no: str) -> TimelineListData:
        order = await self.order_repo.get_by_order_no_for_user(order_no, user_id)
        if order is None:
            raise BusinessError(code="ADOPT_ORDER_NOT_FOUND", message="认养订单不存在", status_code=404)
        return await self.get_timeline_by_tree(order.tree_id)

    async def get_timeline_by_tree(self, tree_id: int) -> TimelineListData:
        tree = await self.tree_repo.get_by_id(tree_id)
        if tree is None or not tree.is_active:
            raise BusinessError(code="ADOPT_TREE_NOT_FOUND", message="橘树不存在", status_code=404)
        events = await self.timeline_repo.get_by_tree_id(tree_id)
        return TimelineListData(
            list=[
                TimelineItemOut(
                    id=event.id,
                    type=event.event_type,
                    tag_type=event.tag_type,
                    date=event.event_date.isoformat(),
                    desc=event.description,
                    image_url=event.image_url,
                    alert_info=event.alert_info,
                )
                for event in events
            ]
        )

    async def do_tree_action(self, user_id: int, tree_id: int, action: str) -> TreeActionData:
        if action not in ACTION_POWER_DELTA:
            raise BusinessError(code="INVALID_ACTION", message="不支持的树操作", status_code=400)

        order = await self.order_repo.get_user_tree_order(user_id, tree_id)
        if order is None or order.tree is None:
            raise BusinessError(code="ADOPT_ORDER_NOT_FOUND", message="当前用户未认养该橘树", status_code=404)

        tree = order.tree
        tree.power_value += ACTION_POWER_DELTA[action]
        await self.tree_repo.update(tree)

        await self.timeline_repo.create(
            AdoptTimelineEvent(
                tree_id=tree.id,
                event_type="日常护理",
                tag_type="green",
                event_date=date.today(),
                description=ACTION_TIMELINE_DESC[action],
                image_url=None,
                alert_info=None,
            )
        )
        notice = ACTION_NOTICE[action]
        await self.message_repo.create(
            AdoptMessage(
                user_id=user_id,
                tree_id=tree.id,
                tag=notice["tag"],
                tag_type=notice["tag_type"],
                title=notice["title"],
                content=notice["content"],
                is_read=False,
            )
        )

        await self.db.commit()

        return TreeActionData(message=ACTION_MESSAGE_TEXT[action], power_value=tree.power_value)

    async def get_message_list(
        self,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        tree_id: int | None = None,
    ) -> AdoptMessageListData:
        messages, total, unread_count = await self.message_repo.get_list(user_id, page, page_size, tree_id)
        return AdoptMessageListData(
            total=total,
            unread_count=unread_count,
            list=[
                AdoptMessageItem(
                    id=message.id,
                    tag=message.tag,
                    tag_type=message.tag_type,
                    title=message.title,
                    content=message.content,
                    tree_name=self._build_message_tree_name(message.tree.name if message.tree else ""),
                    time=message.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                    read=message.is_read,
                )
                for message in messages
            ],
        )

    async def mark_message_read(self, user_id: int, message_id: int) -> None:
        message = await self.message_repo.get_by_id_for_user(message_id, user_id)
        if message is None:
            raise BusinessError(code="MESSAGE_NOT_FOUND", message="认养消息不存在", status_code=404)
        message.is_read = True
        await self.message_repo.update(message)
        await self.db.commit()

    async def mark_all_messages_read(self, user_id: int) -> None:
        await self.message_repo.mark_all_read(user_id)
        await self.db.commit()

    @staticmethod
    def _generate_order_no() -> str:
        return f"ORD{datetime.now():%Y%m%d%H%M%S}{uuid4().hex[:4].upper()}"

    @staticmethod
    def _normalize_tags(tags: list[str] | None) -> list[str] | None:
        if not tags:
            return None
        normalized: list[str] = []
        for tag in tags:
            for item in tag.split(","):
                stripped = item.strip()
                if stripped:
                    normalized.append(stripped)
        return normalized or None

    @staticmethod
    def _build_message_tree_name(tree_name: str) -> str:
        return f"{tree_name}橘红树" if tree_name else ""

    @staticmethod
    def _build_order_detail(order: AdoptOrder) -> AdoptOrderDetailData:
        tree = order.tree
        if tree is None:
            raise BusinessError(code="ADOPT_ORDER_NOT_FOUND", message="认养订单不存在", status_code=404)
        return AdoptOrderDetailData(
            order_id=order.order_no,
            package=OrderPackageOut(id=order.package_id, name=order.package_name),
            tree=AdoptService._build_tree_out(tree),
        )

    @staticmethod
    def _build_tree_out(tree: AdoptTree) -> AdoptOrderTreeOut:
        return AdoptOrderTreeOut(
            id=tree.id,
            name=tree.name,
            display_name=tree.display_name,
            image_url=tree.image_url,
            age=tree.age_label,
            blockchain_hash=tree.blockchain_hash,
            farmer_name=tree.farmer_name,
            farmer_avatar=tree.farmer_avatar,
            weather_info=WeatherInfoOut(
                location=tree.weather_location,
                wind=tree.weather_wind,
                temperature=tree.weather_temperature,
            ),
            growth_stage=tree.growth_stage,
            growth_progress=tree.growth_progress,
            power_value=tree.power_value,
        )

    @staticmethod
    def _create_share_token(order_no: str, tree_id: int, blockchain_hash: str) -> str:
        payload = {
            "type": "adopt_share",
            "order_no": order_no,
            "tree_id": tree_id,
            "blockchain_hash": blockchain_hash,
        }
        return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)

    @staticmethod
    def _decode_share_token(share_token: str) -> dict[str, object]:
        try:
            payload = jwt.decode(share_token, settings.SECRET_KEY, algorithms=[ALGORITHM])
        except JWTError as exc:
            raise BusinessError(code="INVALID_SHARE_TOKEN", message="二维码无效或已损坏", status_code=400) from exc

        if payload.get("type") != "adopt_share":
            raise BusinessError(code="INVALID_SHARE_TOKEN", message="二维码无效或已损坏", status_code=400)
        return payload

    @staticmethod
    def _build_share_url(share_token: str) -> str:
        base_url = settings.PUBLIC_BASE_URL.rstrip("/")
        return f"{base_url}/api/v1/adopt/share/{share_token}"

    @staticmethod
    def _generate_qr_code_data_url(content: str) -> str:
        try:
            import qrcode
            from qrcode.image.svg import SvgPathImage
        except ImportError as exc:
            raise BusinessError(code="QRCODE_LIBRARY_MISSING", message="服务端未安装二维码依赖", status_code=500) from exc

        qr = qrcode.QRCode(box_size=8, border=2)
        qr.add_data(content)
        qr.make(fit=True)
        image = qr.make_image(image_factory=SvgPathImage)
        buffer = BytesIO()
        image.save(buffer)
        encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
        return f"data:image/svg+xml;base64,{encoded}"


class GridService:
    def __init__(self, db: AsyncSession) -> None:
        self.grid_repo = AdoptGridSnapshotRepository(db)
        self.zone_repo = ZoneRepository(db)

    async def get_snapshot(self, grid_id: int) -> GridSnapshotData:
        snapshot = await self.grid_repo.get_by_grid_id(grid_id)
        if snapshot is not None:
            return GridSnapshotData(
                soil_moisture=snapshot.soil_moisture,
                temperature=snapshot.temperature,
                ai_health_score=snapshot.ai_health_score,
                panorama_url=snapshot.panorama_url,
            )

        zone = await self.zone_repo.get_by_id(grid_id)
        if zone is None or not zone.is_active:
            raise BusinessError(code="GRID_NOT_FOUND", message="网格快照不存在", status_code=404)

        return GridSnapshotData(
            soil_moisture=int(zone.humidity),
            temperature=int(zone.temperature),
            ai_health_score=max(0, min(100, 60 + int(zone.humidity * 0.3) - abs(int(zone.temperature) - 26))),
            panorama_url=None,
        )
