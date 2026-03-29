"""
文章测试数据 Seed 脚本
用法: python scripts/seed_articles.py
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
from app.models.article import Article


async def seed():
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as db:
        # ── 查找或创建测试用户 ──
        result = await db.execute(select(User).where(User.phone == "13800000002").limit(1))
        user = result.scalar_one_or_none()

        if not user:
            user = User(
                phone="13800000002",
                wx_openid="test_openid_article_001",
                nickname="橘红小编",
                avatar_url="https://example.com/editor-avatar.jpg",
                role=UserRole.ADMIN,
                is_active=True,
            )
            db.add(user)
            await db.flush()
            await db.refresh(user)
            print(f"👤 创建测试用户: ID={user.id}, 昵称={user.nickname}")
        else:
            print(f"👤 复用已有用户: ID={user.id}, 昵称={user.nickname}")

        # ── 插入 5 篇文章 ──
        articles_data = [
            dict(
                title="春季橘红果园管理要点",
                content=(
                    "春季是橘红生长的关键期。一要做好清园工作，清除枯枝落叶；"
                    "二要合理施肥，以氮肥为主促进春梢萌发；"
                    "三要注意病虫害防治，重点防范柑橘木虱和溃疡病；"
                    "四要做好水分管理，春旱时及时灌溉。"
                ),
            ),
            dict(
                title="橘红烘干工艺与品质控制",
                content=(
                    "橘红果的烘干温度一般控制在 60-70℃，分三阶段进行：\n"
                    "第一阶段（0-4h）：升温排湿，温度 55-60℃，湿度控制在 60% 以下；\n"
                    "第二阶段（4-12h）：恒温干燥，温度 65-70℃，每 2 小时翻面一次；\n"
                    "第三阶段（12-16h）：降温回润，温度降至 50℃，使水分分布均匀。\n"
                    "成品含水量应低于 13%，色泽金黄、香气浓郁为佳。"
                ),
            ),
            dict(
                title="如何辨别正宗化州橘红",
                content=(
                    "正宗化州橘红有几个关键辨别特征：\n"
                    "1. 外观：表面密布绒毛，色泽棕褐或深褐；\n"
                    "2. 气味：切开后有浓郁的辛香味，带有淡淡的柚皮清香；\n"
                    "3. 口感：泡水后味微苦回甘，汤色金黄透亮；\n"
                    "4. 产地：认准化州市核心产区，如平定、河儿口等镇；\n"
                    "5. 年份：陈年橘红效果更佳，三年以上为优。"
                ),
            ),
            dict(
                title="果园智慧灌溉系统实践分享",
                content=(
                    "我们果园去年引入了智慧灌溉系统，效果显著：\n"
                    "- 土壤湿度传感器实时监测，自动触发灌溉；\n"
                    "- 水肥一体化，节约肥料用量约 30%；\n"
                    "- 手机 App 远程控制，随时查看各片区状态；\n"
                    "- 全年节水约 40%，果实品质反而提升。\n\n"
                    "系统投入约 3 万元/亩，预计 2 年内回本。推荐中小果园尝试。"
                ),
            ),
            dict(
                title="橘红文化：从药用到日常养生",
                content=(
                    "橘红入药历史悠久，《本草纲目》记载其'消痰下气、利膈宽中'。"
                    "现代研究表明，橘红中的柚皮苷和新橙皮苷具有抗炎、镇咳功效。\n\n"
                    "日常养生推荐几种吃法：\n"
                    "1. 橘红泡水：取 3-5g 橘红片，沸水冲泡 5 分钟；\n"
                    "2. 橘红炖梨：橘红 5g + 雪梨 1 个，冰糖适量，炖煮 30 分钟；\n"
                    "3. 橘红蜂蜜茶：橘红水晾温后加蜂蜜，润喉效果更佳。\n\n"
                    "注意：阴虚燥咳者不宜长期大量服用。"
                ),
            ),
        ]

        articles = []
        for ad in articles_data:
            article = Article(title=ad["title"], content=ad["content"], author_id=user.id)
            db.add(article)
            articles.append(article)

        await db.flush()
        for a in articles:
            await db.refresh(a)

        await db.commit()

        # ── 生成 JWT Token ──
        token = create_access_token(subject=str(user.id))

        print("\n" + "=" * 60)
        print("✅ 文章测试数据插入成功！")
        print("=" * 60)

        print(f"\n👤 作者 ID: {user.id}  昵称: {user.nickname}")
        print(f"\n🔑 JWT Token（有效期 {settings.ACCESS_TOKEN_EXPIRE_MINUTES} 分钟）：")
        print(f"\n{token}\n")

        print("=" * 60)
        print("📝 文章数据")
        print("=" * 60)
        for a in articles:
            print(f"  [ID={a.id}] {a.title}")

        # ── curl 测试命令 ──
        base = "http://localhost:8000"
        auth = f'-H "Authorization: Bearer {token}"'

        print("\n" + "=" * 60)
        print("🚀 curl 测试命令（复制直接用）")
        print("=" * 60)
        print(f"""
# 1. 获取文章列表
curl -s {base}/api/v1/articles {auth} | python -m json.tool

# 2. 获取文章详情
curl -s {base}/api/v1/articles/{articles[0].id} {auth} | python -m json.tool

# 3. 按作者筛选文章
curl -s "{base}/api/v1/articles?author_id={user.id}" {auth} | python -m json.tool

# 4. 点赞文章
curl -s -X POST {base}/api/v1/articles/{articles[0].id}/like {auth} | python -m json.tool

# 5. 收藏文章
curl -s -X POST {base}/api/v1/articles/{articles[0].id}/favorite {auth} | python -m json.tool

# 6. 发表评论
curl -s -X POST {base}/api/v1/articles/{articles[0].id}/comments \\
  {auth} \\
  -H "Content-Type: application/json" \\
  -d '{{"content":"写得太好了！"}}' \\
  | python -m json.tool

# 7. 获取评论列表
curl -s {base}/api/v1/articles/{articles[0].id}/comments | python -m json.tool
""")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
