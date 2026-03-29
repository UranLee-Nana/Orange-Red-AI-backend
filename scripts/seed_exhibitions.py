"""
展厅动态测试数据 Seed 脚本
用法: python scripts/seed_exhibitions.py
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.core.config import settings
from app.core.security import create_access_token
from app.models.user import User, UserRole
from app.models.exhibition import Exhibition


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
                wx_openid="test_openid_exhibition_001",
                nickname="展厅小橘",
                avatar_url="https://example.com/exhibition-avatar.jpg",
                role=UserRole.ADMIN,
                is_active=True,
            )
            db.add(user)
            await db.flush()
            await db.refresh(user)
            print(f"👤 创建测试用户: ID={user.id}, 昵称={user.nickname}")
        else:
            print(f"👤 复用已有用户: ID={user.id}, 昵称={user.nickname}")

        # ── 插入 5 条展厅动态 ──
        exhibitions_data = [
            dict(
                title="2024 化州橘红文化展正式开幕",
                content=(
                    "今日，2024 化州橘红文化展在化州市展览馆盛大开幕。\n\n"
                    "本次展览汇聚了全市 30 余家橘红种植与加工企业，展出了从鲜果、"
                    "切片到精深加工产品的全产业链展品。现场吸引了来自省内外的客商逾千人，"
                    "开幕首日签约金额超过 2000 万元。\n\n"
                    "欢迎各位朋友莅临参观，共同见证橘红产业的新发展！"
                ),
            ),
            dict(
                title="展厅新品上市：三年陈橘红珍藏版",
                content=(
                    "经过三年精心陈化，我们的橘红珍藏版正式与大家见面！\n\n"
                    "这批橘红原料采自化州核心产区平定镇，经手工采摘、低温烘干后"
                    "在恒温恒湿仓库陈化三年。陈化后的橘红色泽更深沉，香气更醇厚，"
                    "化痰止咳效果较新品明显提升。\n\n"
                    "每盒限量 100g，扫码即可预约品鉴，数量有限，先到先得。"
                ),
            ),
            dict(
                title="果园实地参观活动回顾",
                content=(
                    "上周末，我们迎来了一批来自广州的农业考察团，共 30 余人赴化州"
                    "橘红示范基地开展实地参观。\n\n"
                    "活动亮点：\n"
                    "- 现场讲解橘红的生长周期与采收标准；\n"
                    "- 体验手工采果与切片烘干工艺；\n"
                    "- 参观智慧果园水肥一体化管理系统；\n"
                    "- 品鉴不同年份橘红茶，感受风味差异。\n\n"
                    "嘉宾们纷纷表示收获颇丰，期待下次再来！"
                ),
            ),
            dict(
                title="橘红养生讲座圆满结束",
                content=(
                    "由橘红文化研究会主办的「橘红与现代养生」专题讲座于昨日在展厅"
                    "多功能厅成功举办，吸引近 200 名市民参与。\n\n"
                    "主讲嘉宾、中医药学者李教授从以下几个维度做了深入分享：\n"
                    "1. 橘红的核心活性成分及药理机制；\n"
                    "2. 秋冬季节橘红防咳润肺的科学依据；\n"
                    "3. 橘红与不同食材搭配的注意事项；\n"
                    "4. 家庭日常如何正确存储橘红。\n\n"
                    "讲座录像将在本公众号内陆续发布，敬请关注。"
                ),
            ),
            dict(
                title="展厅改造升级，焕然一新迎客来",
                content=(
                    "历时一个月的改造，橘红展厅今日重新对外开放！\n\n"
                    "此次升级改造主要涵盖以下内容：\n"
                    "🌿 产品陈列区全面重新规划，分为鲜果体验区、加工工艺区、"
                    "历史文化区及健康生活区四大板块；\n"
                    "📱 新增 AR 互动体验装置，扫码即可虚拟游览橘红果园；\n"
                    "☕ 增设橘红茶饮品鉴台，提供免费品鉴服务；\n"
                    "🏆 设立荣誉展示墙，展示历年获奖及认证资质。\n\n"
                    "欢迎新老朋友前来参观，开放时间：周二至周日 9:00-17:30。"
                ),
            ),
        ]

        exhibitions = []
        for ed in exhibitions_data:
            exhibition = Exhibition(title=ed["title"], content=ed["content"], author_id=user.id)
            db.add(exhibition)
            exhibitions.append(exhibition)

        await db.flush()
        for e in exhibitions:
            await db.refresh(e)

        await db.commit()

        # ── 生成 JWT Token ──
        token = create_access_token(subject=str(user.id))

        print("\n" + "=" * 60)
        print("✅ 展厅动态测试数据插入成功！")
        print("=" * 60)

        print(f"\n👤 作者 ID: {user.id}  昵称: {user.nickname}")
        print(f"\n🔑 JWT Token（有效期 {settings.ACCESS_TOKEN_EXPIRE_MINUTES} 分钟）：")
        print(f"\n{token}\n")

        print("=" * 60)
        print("📋 展厅动态数据")
        print("=" * 60)
        for e in exhibitions:
            print(f"  [ID={e.id}] {e.title}")

        # ── curl 测试命令 ──
        base = "http://localhost:8000"
        auth = f'-H "Authorization: Bearer {token}"'

        print("\n" + "=" * 60)
        print("🚀 curl 测试命令（复制直接用）")
        print("=" * 60)
        print(f"""
# 1. 获取展厅动态列表
curl -s {base}/api/v1/exhibitions {auth} | python -m json.tool

# 2. 获取展厅动态详情
curl -s {base}/api/v1/exhibitions/{exhibitions[0].id} {auth} | python -m json.tool

# 3. 按作者筛选动态
curl -s "{base}/api/v1/exhibitions?author_id={user.id}" {auth} | python -m json.tool

# 4. 点赞动态
curl -s -X POST {base}/api/v1/exhibitions/{exhibitions[0].id}/like {auth} | python -m json.tool

# 5. 收藏动态
curl -s -X POST {base}/api/v1/exhibitions/{exhibitions[0].id}/favorite {auth} | python -m json.tool

# 6. 发表评论
curl -s -X POST {base}/api/v1/exhibitions/{exhibitions[0].id}/comments \\
  {auth} \\
  -H "Content-Type: application/json" \\
  -d '{{"content":"展厅真棒，下次还来！"}}' \\
  | python -m json.tool

# 7. 获取评论列表
curl -s {base}/api/v1/exhibitions/{exhibitions[0].id}/comments | python -m json.tool
""")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
