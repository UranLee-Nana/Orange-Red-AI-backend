"""
认养模块测试数据 Seed 脚本
用法: python scripts/seed_adopt.py
"""

import asyncio
import sys
import os
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.core.config import settings
from app.core.security import create_access_token
from app.models.user import User, UserRole
from app.models.adopt import (
    AdoptTree,
    AdoptOrder,
    AdoptTimelineEvent,
    AdoptMessage,
    AdoptGridSnapshot,
)


async def seed():
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as db:
        # ── 查找或创建测试用户 ──
        result = await db.execute(select(User).where(User.phone == "13800000003").limit(1))
        user = result.scalar_one_or_none()

        if not user:
            user = User(
                phone="13800000003",
                wx_openid="test_openid_adopt_001",
                nickname="认养用户",
                avatar_url="https://example.com/adopter-avatar.jpg",
                role=UserRole.TOURIST,
                is_active=True,
            )
            db.add(user)
            await db.flush()
            await db.refresh(user)
            print(f"👤 创建测试用户: ID={user.id}, 昵称={user.nickname}")
        else:
            print(f"👤 复用已有用户: ID={user.id}, 昵称={user.nickname}")

        # ── 插入网格快照 ──
        grid_snapshots_data = [
            dict(
                grid_id=1,
                soil_moisture=65,
                temperature=26,
                ai_health_score=92,
                panorama_url="https://example.com/panorama/grid1.jpg",
                is_active=True,
            ),
            dict(
                grid_id=2,
                soil_moisture=58,
                temperature=27,
                ai_health_score=88,
                panorama_url="https://example.com/panorama/grid2.jpg",
                is_active=True,
            ),
            dict(
                grid_id=3,
                soil_moisture=72,
                temperature=25,
                ai_health_score=95,
                panorama_url="https://example.com/panorama/grid3.jpg",
                is_active=True,
            ),
        ]

        grid_snapshots = []
        for gsd in grid_snapshots_data:
            gs = AdoptGridSnapshot(**gsd)
            db.add(gs)
            grid_snapshots.append(gs)

        await db.flush()
        for gs in grid_snapshots:
            await db.refresh(gs)

        # ── 插入可认养的树 ──
        trees_data = [
            dict(
                name="化橘红-001",
                display_name="化橘红",
                age_label="8年树龄",
                estimated_yield_label="预计产量 80kg",
                yield_score=85,
                status_text="生长良好",
                weather_tag="晴朗",
                image_url="https://example.com/trees/tree001.jpg",
                tags="优质,有机,老树",
                blockchain_hash="0xabc123def456",
                farmer_name="张大叔",
                farmer_avatar="https://example.com/farmers/farmer1.jpg",
                weather_location="化州市平定镇",
                weather_wind="东南风 2级",
                weather_temperature=28,
                growth_stage="结果期",
                growth_progress=75,
                power_value=1200,
                grid_id=1,
                is_active=True,
                is_available=True,
                sort_order=100,
            ),
            dict(
                name="化橘红-002",
                display_name="化橘红",
                age_label="5年树龄",
                estimated_yield_label="预计产量 60kg",
                yield_score=78,
                status_text="健康",
                weather_tag="多云",
                image_url="https://example.com/trees/tree002.jpg",
                tags="有机,绿色",
                blockchain_hash="0xdef456ghi789",
                farmer_name="李大哥",
                farmer_avatar="https://example.com/farmers/farmer2.jpg",
                weather_location="化州市河儿口镇",
                weather_wind="东风 3级",
                weather_temperature=26,
                growth_stage="生长期",
                growth_progress=60,
                power_value=980,
                grid_id=1,
                is_active=True,
                is_available=True,
                sort_order=90,
            ),
            dict(
                name="化橘红-003",
                display_name="化橘红",
                age_label="12年树龄",
                estimated_yield_label="预计产量 100kg",
                yield_score=95,
                status_text="长势极佳",
                weather_tag="晴朗",
                image_url="https://example.com/trees/tree003.jpg",
                tags="优质,老树,精品",
                blockchain_hash="0xghi789jkl012",
                farmer_name="王师傅",
                farmer_avatar="https://example.com/farmers/farmer3.jpg",
                weather_location="化州市平定镇",
                weather_wind="南风 1级",
                weather_temperature=29,
                growth_stage="盛果期",
                growth_progress=90,
                power_value=1500,
                grid_id=2,
                is_active=True,
                is_available=True,
                sort_order=95,
            ),
            dict(
                name="化橘红-004",
                display_name="化橘红",
                age_label="3年树龄",
                estimated_yield_label="预计产量 40kg",
                yield_score=70,
                status_text="幼苗期",
                weather_tag="阴天",
                image_url="https://example.com/trees/tree004.jpg",
                tags="幼苗,有机",
                blockchain_hash="0xjkl012mno345",
                farmer_name="赵大姐",
                farmer_avatar="https://example.com/farmers/farmer4.jpg",
                weather_location="化州市河儿口镇",
                weather_wind="北风 2级",
                weather_temperature=24,
                growth_stage="幼苗期",
                growth_progress=30,
                power_value=500,
                grid_id=2,
                is_active=True,
                is_available=True,
                sort_order=80,
            ),
            dict(
                name="化橘红-005",
                display_name="化橘红",
                age_label="15年树龄",
                estimated_yield_label="预计产量 120kg",
                yield_score=98,
                status_text="古树珍品",
                weather_tag="晴朗",
                image_url="https://example.com/trees/tree005.jpg",
                tags="古树,珍品,有机",
                blockchain_hash="0xmno345pqr678",
                farmer_name="陈老伯",
                farmer_avatar="https://example.com/farmers/farmer5.jpg",
                weather_location="化州市平定镇",
                weather_wind="东南风 1级",
                weather_temperature=30,
                growth_stage="盛果期",
                growth_progress=95,
                power_value=1800,
                grid_id=3,
                is_active=True,
                is_available=True,
                sort_order=99,
            ),
        ]

        trees = []
        for td in trees_data:
            tree = AdoptTree(**td)
            db.add(tree)
            trees.append(tree)

        await db.flush()
        for t in trees:
            await db.refresh(t)

        # ── 插入认养订单 ──
        orders_data = [
            dict(
                order_no="ADOPT20240413001",
                user_id=user.id,
                tree_id=trees[0].id,
                package_id=1,
                package_name="基础认养套餐",
                package_price=299,
                status="paid",
            ),
            dict(
                order_no="ADOPT20240413002",
                user_id=user.id,
                tree_id=trees[2].id,
                package_id=2,
                package_name="尊享认养套餐",
                package_price=599,
                status="paid",
            ),
        ]

        orders = []
        for od in orders_data:
            order = AdoptOrder(**od)
            db.add(order)
            orders.append(order)

        await db.flush()
        for o in orders:
            await db.refresh(o)

        # ── 插入时间轴事件 ──
        timeline_events_data = [
            # 树001的时间轴
            dict(
                tree_id=trees[0].id,
                event_type="planting",
                tag_type="milestone",
                event_date=date(2016, 3, 15),
                description="种植化橘红树苗",
                image_url="https://example.com/timeline/planting.jpg",
                alert_info=None,
                sort_order=100,
                is_active=True,
            ),
            dict(
                tree_id=trees[0].id,
                event_type="fertilizing",
                tag_type="care",
                event_date=date(2024, 3, 10),
                description="春季施肥，施有机肥2kg",
                image_url="https://example.com/timeline/fertilizing.jpg",
                alert_info=None,
                sort_order=90,
                is_active=True,
            ),
            dict(
                tree_id=trees[0].id,
                event_type="watering",
                tag_type="care",
                event_date=date(2024, 4, 1),
                description="远程浇水成功",
                image_url=None,
                alert_info=None,
                sort_order=85,
                is_active=True,
            ),
            dict(
                tree_id=trees[0].id,
                event_type="pruning",
                tag_type="care",
                event_date=date(2024, 2, 20),
                description="修剪徒长枝和病枝",
                image_url="https://example.com/timeline/pruning.jpg",
                alert_info=None,
                sort_order=80,
                is_active=True,
            ),
            dict(
                tree_id=trees[0].id,
                event_type="pest_control",
                tag_type="alert",
                event_date=date(2024, 1, 15),
                description="发现柑橘木虱，已喷药防治",
                image_url="https://example.com/timeline/pest.jpg",
                alert_info="病虫害预警",
                sort_order=70,
                is_active=True,
            ),
            # 树003的时间轴
            dict(
                tree_id=trees[2].id,
                event_type="planting",
                tag_type="milestone",
                event_date=date(2012, 4, 20),
                description="种植化橘红树苗",
                image_url="https://example.com/timeline/planting2.jpg",
                alert_info=None,
                sort_order=100,
                is_active=True,
            ),
            dict(
                tree_id=trees[2].id,
                event_type="harvest",
                tag_type="milestone",
                event_date=date(2023, 11, 15),
                description="采收果实，产量95kg",
                image_url="https://example.com/timeline/harvest.jpg",
                alert_info=None,
                sort_order=95,
                is_active=True,
            ),
            dict(
                tree_id=trees[2].id,
                event_type="fertilizing",
                tag_type="care",
                event_date=date(2024, 3, 15),
                description="春季追肥，复合肥1.5kg",
                image_url="https://example.com/timeline/fertilizing2.jpg",
                alert_info=None,
                sort_order=90,
                is_active=True,
            ),
        ]

        for ted in timeline_events_data:
            db.add(AdoptTimelineEvent(**ted))

        # ── 插入消息 ──
        messages_data = [
            dict(
                user_id=user.id,
                tree_id=trees[0].id,
                tag="浇水通知",
                tag_type="care",
                title="您的树已浇水",
                content="您认养的化橘红-001已于2024-04-01完成远程浇水，水量5L。",
                is_read=True,
            ),
            dict(
                user_id=user.id,
                tree_id=trees[0].id,
                tag="施肥提醒",
                tag_type="alert",
                title="建议施肥",
                content="您的化橘红-001已进入生长期，建议近期进行施肥，可使用有机肥或复合肥。",
                is_read=False,
            ),
            dict(
                user_id=user.id,
                tree_id=trees[2].id,
                tag="认养成功",
                tag_type="milestone",
                title="认养成功通知",
                content="恭喜您成功认养化橘红-003（尊享认养套餐），感谢您的支持！",
                is_read=True,
            ),
            dict(
                user_id=user.id,
                tree_id=trees[2].id,
                tag="生长报告",
                tag_type="care",
                title="生长状况更新",
                content="您的化橘红-003当前生长状况良好，AI健康评分95分，预计今年可采收约100kg。",
                is_read=False,
            ),
        ]

        for md in messages_data:
            db.add(AdoptMessage(**md))

        await db.commit()

        # ── 生成 JWT Token ──
        token = create_access_token(subject=str(user.id))

        print("\n" + "=" * 60)
        print("✅ 认养模块测试数据插入成功！")
        print("=" * 60)

        print(f"\n👤 用户 ID: {user.id}  昵称: {user.nickname}")
        print(f"\n🔑 JWT Token（有效期 {settings.ACCESS_TOKEN_EXPIRE_MINUTES} 分钟）：")
        print(f"\n{token}\n")

        print("=" * 60)
        print("📋 数据统计")
        print("=" * 60)
        print(f"  网格快照: {len(grid_snapshots)} 条")
        print(f"  可认养树: {len(trees)} 棵")
        print(f"  认养订单: {len(orders)} 单")
        print(f"  时间轴事件: {len(timeline_events_data)} 条")
        print(f"  消息: {len(messages_data)} 条")

        print("\n" + "=" * 60)
        print("🌳 可认养树列表")
        print("=" * 60)
        for t in trees:
            status = "可认养" if t.is_available else "已认养"
            print(f"  [ID={t.id}] {t.name}  {t.age_label}  {status}")

        print("\n" + "=" * 60)
        print("📦 认养订单")
        print("=" * 60)
        for o in orders:
            print(f"  [订单号={o.order_no}] {o.package_name} ¥{o.package_price}  状态={o.status}")

        # ── curl 测试命令 ──
        base = "http://localhost:8000"
        auth = f'-H "Authorization: Bearer {token}"'

        print("\n" + "=" * 60)
        print("🚀 curl 测试命令（复制直接用）")
        print("=" * 60)
        print(f"""
# 1. 获取可认养树列表
curl -s {base}/api/v1/adopt/trees {auth} | python -m json.tool

# 2. 获取认养套餐列表
curl -s {base}/api/v1/adopt/packages {auth} | python -m json.tool

# 3. 创建认养订单
curl -s -X POST {base}/api/v1/adopt/orders \\
  {auth} \\
  -H "Content-Type: application/json" \\
  -d '{{"tree_id":{trees[1].id},"package_id":1}}' \\
  | python -m json.tool

# 4. 获取用户认养订单列表
curl -s {base}/api/v1/adopt/orders {auth} | python -m json.tool

# 5. 获取认养详情
curl -s {base}/api/v1/adopt/orders/{orders[0].id} {auth} | python -m json.tool

# 6. 获取认养时间轴
curl -s {base}/api/v1/adopt/orders/{orders[0].id}/timeline {auth} | python -m json.tool

# 7. 远程浇水
curl -s -X POST {base}/api/v1/adopt/orders/{orders[0].id}/water {auth} | python -m json.tool

# 8. 远程施肥
curl -s -X POST {base}/api/v1/adopt/orders/{orders[0].id}/fertilize {auth} | python -m json.tool

# 9. 获取认养消息列表
curl -s {base}/api/v1/adopt/messages {auth} | python -m json.tool

# 10. 标记消息已读
curl -s -X POST {base}/api/v1/adopt/messages/read {auth} | python -m json.tool

# 11. 获取网格快照
curl -s {base}/api/v1/grid/1/snapshot | python -m json.tool

# 12. 获取订单二维码
curl -s {base}/api/v1/adopt/orders/{orders[0].id}/qrcode {auth} | python -m json.tool
""")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
