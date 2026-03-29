"""
片区测试数据 Seed 脚本
用法: python scripts/seed_zones.py
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.core.config import settings
from app.core.security import create_access_token
from app.models.user import User, UserRole
from app.models.zone import Zone, ZoneTodo


async def seed():
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as db:
        # ── 创建测试用户 ──
        user = User(
            phone="13800000001",
            wx_openid="test_openid_seed_001",
            nickname="果园管理员",
            avatar_url="https://example.com/avatar.jpg",
            role=UserRole.ADMIN,
            is_active=True,
        )
        db.add(user)
        await db.flush()
        await db.refresh(user)

        # ── 创建片区 ──
        zones_data = [
            dict(
                code="zone-A1",
                name="A1 片区",
                address="广西壮族自治区桂林市灌阳县新街镇东区 A1 地块",
                temperature=26.5,
                humidity=68.0,
                planting_density=120.0,
                description="A1 片区为主产区，主要种植纽荷尔脐橙，树龄 5-8 年，长势良好。",
                is_active=True,
                sort_order=100,
            ),
            dict(
                code="zone-B2",
                name="B2 片区",
                address="广西壮族自治区桂林市灌阳县新街镇西区 B2 地块",
                temperature=25.0,
                humidity=72.0,
                planting_density=100.0,
                description="B2 片区为扩展区，主要种植血橙，树龄 2-3 年，处于幼树期。",
                is_active=True,
                sort_order=90,
            ),
            dict(
                code="zone-C3",
                name="C3 片区",
                address="广西壮族自治区桂林市灌阳县新街镇南坡 C3 地块",
                temperature=27.8,
                humidity=63.5,
                planting_density=110.0,
                description="C3 片区为老果园改造区，混种脐橙与蜜桔，坡地地形，排水良好。",
                is_active=True,
                sort_order=80,
            ),
        ]

        zones = []
        for zd in zones_data:
            z = Zone(**zd)
            db.add(z)
            zones.append(z)

        await db.flush()
        for z in zones:
            await db.refresh(z)

        # ── 创建各片区待办事项 ──
        todos_data = [
            # A1 片区
            dict(zone_id=zones[0].id, title="今日浇水", is_completed=True, sort_order=30),
            dict(zone_id=zones[0].id, title="施有机肥（每株 2kg）", is_completed=False, sort_order=20),
            dict(zone_id=zones[0].id, title="修剪徒长枝", is_completed=False, sort_order=10),
            dict(zone_id=zones[0].id, title="检查滴灌管道", is_completed=True, sort_order=5),
            # B2 片区
            dict(zone_id=zones[1].id, title="幼树培土", is_completed=False, sort_order=30),
            dict(zone_id=zones[1].id, title="喷施叶面肥", is_completed=False, sort_order=20),
            dict(zone_id=zones[1].id, title="清除杂草", is_completed=True, sort_order=10),
            # C3 片区
            dict(zone_id=zones[2].id, title="病虫害防治（柑橘木虱）", is_completed=False, sort_order=30),
            dict(zone_id=zones[2].id, title="疏果处理", is_completed=False, sort_order=20),
            dict(zone_id=zones[2].id, title="更新果园记录台账", is_completed=False, sort_order=10),
        ]

        for td in todos_data:
            db.add(ZoneTodo(**td))

        await db.commit()

        # ── 生成 JWT Token ──
        token = create_access_token(subject=str(user.id))

        print("\n" + "=" * 60)
        print("✅ 测试数据插入成功！")
        print("=" * 60)
        print(f"\n👤 测试用户 ID  : {user.id}")
        print(f"📱 手机号       : {user.phone}")
        print(f"\n🔑 JWT Token（有效期 {settings.ACCESS_TOKEN_EXPIRE_MINUTES} 分钟）：")
        print(f"\n{token}\n")

        print("=" * 60)
        print("📋 片区数据")
        print("=" * 60)
        for z in zones:
            print(f"  [{z.code}] {z.name}  ID={z.id}")

        print("\n" + "=" * 60)
        print("🚀 curl 测试命令（复制直接用）")
        print("=" * 60)

        base = "http://localhost:8000"
        auth = f'-H "Authorization: Bearer {token}"'

        print(f"""
# 1. 获取片区列表
curl -s {base}/api/v1/zones {auth} | python -m json.tool

# 2. 获取片区列表（关键词搜索）
curl -s "{base}/api/v1/zones?keyword=A1" {auth} | python -m json.tool

# 3. 根据 code 获取片区详情（含待办事项）
curl -s {base}/api/v1/zones/code/zone-A1 {auth} | python -m json.tool

# 4. 根据 ID 获取片区详情
curl -s {base}/api/v1/zones/{zones[0].id} {auth} | python -m json.tool

# 5. 创建新片区
curl -s -X POST {base}/api/v1/zones \\
  {auth} \\
  -H "Content-Type: application/json" \\
  -d '{{"code":"zone-D4","name":"D4 片区","address":"南坡 D4","temperature":24.0,"humidity":65.0,"planting_density":105.0,"description":"新开辟片区"}}' \\
  | python -m json.tool

# 6. 更新片区温湿度
curl -s -X PATCH {base}/api/v1/zones/{zones[0].id} \\
  {auth} \\
  -H "Content-Type: application/json" \\
  -d '{{"temperature":28.5,"humidity":70.0}}' \\
  | python -m json.tool

# 7. 为 A1 片区新增待办事项
curl -s -X POST {base}/api/v1/zones/{zones[0].id}/todos \\
  {auth} \\
  -H "Content-Type: application/json" \\
  -d '{{"title":"今日打药防虫","sort_order":25}}' \\
  | python -m json.tool

# 8. 切换待办事项完成状态（先查 ID 再用）
# curl -s -X POST {base}/api/v1/zones/{zones[0].id}/todos/<todo_id>/toggle \\
#   {auth} | python -m json.tool
""")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
