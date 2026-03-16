"""文章功能测试"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.article import Article, ArticleLike, ArticleFavorite, ArticleComment
from app.models.user import User


class TestArticleAPI:
    """文章 API 测试"""

    @pytest.mark.asyncio
    async def test_create_article(self, client: AsyncClient, test_user_token: str):
        """测试创建文章"""
        response = await client.post(
            "/api/v1/articles",
            json={
                "title": "我的第一篇橘红动态",
                "content": "这是一篇测试文章的内容，包含了很多有趣的信息。"
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "我的第一篇橘红动态"
        assert data["content"] == "这是一篇测试文章的内容，包含了很多有趣的信息。"
        assert data["like_count"] == 0
        assert data["favorite_count"] == 0
        assert data["comment_count"] == 0
        assert data["view_count"] == 0
        assert data["is_liked"] is False
        assert data["is_favorited"] is False
        assert "author" in data
        print(f"✅ 创建文章成功: ID={data['id']}, 标题={data['title']}")

    @pytest.mark.asyncio
    async def test_get_article_list(self, client: AsyncClient, test_user_token: str, db: AsyncSession):
        """测试获取文章列表"""
        # 先创建几篇文章
        for i in range(3):
            await client.post(
                "/api/v1/articles",
                json={
                    "title": f"测试文章 {i + 1}",
                    "content": f"这是第 {i + 1} 篇测试文章的内容。"
                },
                headers={"Authorization": f"Bearer {test_user_token}"}
            )

        # 获取文章列表
        response = await client.get(
            "/api/v1/articles?page=1&page_size=10",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "total" in data
        assert "items" in data
        assert len(data["items"]) >= 3
        print(f"✅ 获取文章列表成功: 总数={data['total']}, 当前页数量={len(data['items'])}")

    @pytest.mark.asyncio
    async def test_get_article_detail(self, client: AsyncClient, test_user_token: str):
        """测试获取文章详情"""
        # 先创建一篇文章
        create_response = await client.post(
            "/api/v1/articles",
            json={
                "title": "详情测试文章",
                "content": "这是用于测试详情接口的文章内容。"
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        article_id = create_response.json()["id"]

        # 获取文章详情
        response = await client.get(
            f"/api/v1/articles/{article_id}",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == article_id
        assert data["title"] == "详情测试文章"
        assert data["view_count"] == 1  # 浏览数应该增加了
        print(f"✅ 获取文章详情成功: ID={data['id']}, 浏览数={data['view_count']}")

    @pytest.mark.asyncio
    async def test_update_article(self, client: AsyncClient, test_user_token: str):
        """测试更新文章"""
        # 先创建一篇文章
        create_response = await client.post(
            "/api/v1/articles",
            json={
                "title": "原始标题",
                "content": "原始内容"
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        article_id = create_response.json()["id"]

        # 更新文章
        response = await client.put(
            f"/api/v1/articles/{article_id}",
            json={
                "title": "更新后的标题",
                "content": "更新后的内容"
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "更新后的标题"
        assert data["content"] == "更新后的内容"
        print(f"✅ 更新文章成功: ID={data['id']}, 新标题={data['title']}")

    @pytest.mark.asyncio
    async def test_like_article(self, client: AsyncClient, test_user_token: str):
        """测试点赞文章"""
        # 先创建一篇文章
        create_response = await client.post(
            "/api/v1/articles",
            json={
                "title": "点赞测试文章",
                "content": "测试点赞功能"
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        article_id = create_response.json()["id"]

        # 点赞
        response = await client.post(
            f"/api/v1/articles/{article_id}/like",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        assert response.json()["message"] == "点赞成功"
        print(f"✅ 点赞成功: 文章ID={article_id}")

        # 验证点赞数
        detail_response = await client.get(
            f"/api/v1/articles/{article_id}",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert detail_response.json()["like_count"] == 1
        assert detail_response.json()["is_liked"] is True
        print(f"✅ 验证点赞状态: 点赞数=1, 已点赞=True")

        # 取消点赞
        response = await client.post(
            f"/api/v1/articles/{article_id}/like",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        assert response.json()["message"] == "取消点赞"
        print(f"✅ 取消点赞成功: 文章ID={article_id}")

    @pytest.mark.asyncio
    async def test_favorite_article(self, client: AsyncClient, test_user_token: str):
        """测试收藏文章"""
        # 先创建一篇文章
        create_response = await client.post(
            "/api/v1/articles",
            json={
                "title": "收藏测试文章",
                "content": "测试收藏功能"
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        article_id = create_response.json()["id"]

        # 收藏
        response = await client.post(
            f"/api/v1/articles/{article_id}/favorite",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        assert response.json()["message"] == "收藏成功"
        print(f"✅ 收藏成功: 文章ID={article_id}")

        # 验证收藏数
        detail_response = await client.get(
            f"/api/v1/articles/{article_id}",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert detail_response.json()["favorite_count"] == 1
        assert detail_response.json()["is_favorited"] is True
        print(f"✅ 验证收藏状态: 收藏数=1, 已收藏=True")

        # 取消收藏
        response = await client.post(
            f"/api/v1/articles/{article_id}/favorite",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        assert response.json()["message"] == "取消收藏"
        print(f"✅ 取消收藏成功: 文章ID={article_id}")

    @pytest.mark.asyncio
    async def test_create_comment(self, client: AsyncClient, test_user_token: str):
        """测试创建评论"""
        # 先创建一篇文章
        create_response = await client.post(
            "/api/v1/articles",
            json={
                "title": "评论测试文章",
                "content": "测试评论功能"
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        article_id = create_response.json()["id"]

        # 创建顶级评论
        response = await client.post(
            f"/api/v1/articles/{article_id}/comments",
            json={
                "content": "这是一条测试评论"
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["content"] == "这是一条测试评论"
        assert data["parent_id"] is None
        print(f"✅ 创建顶级评论成功: ID={data['id']}, 内容={data['content']}")

        # 验证文章评论数
        detail_response = await client.get(
            f"/api/v1/articles/{article_id}",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert detail_response.json()["comment_count"] == 1
        print(f"✅ 验证评论数: 评论数=1")

    @pytest.mark.asyncio
    async def test_create_reply_comment(self, client: AsyncClient, test_user_token: str, test_user_id: int):
        """测试创建子评论"""
        # 先创建一篇文章
        create_response = await client.post(
            "/api/v1/articles",
            json={
                "title": "子评论测试文章",
                "content": "测试子评论功能"
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        article_id = create_response.json()["id"]

        # 创建父评论
        parent_response = await client.post(
            f"/api/v1/articles/{article_id}/comments",
            json={
                "content": "这是父评论"
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        parent_id = parent_response.json()["id"]

        # 创建子评论
        response = await client.post(
            f"/api/v1/articles/{article_id}/comments",
            json={
                "content": "这是子评论，回复父评论",
                "parent_id": parent_id,
                "reply_to_user_id": test_user_id
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["content"] == "这是子评论，回复父评论"
        assert data["parent_id"] == parent_id
        assert data["reply_to_user_id"] == test_user_id
        print(f"✅ 创建子评论成功: ID={data['id']}, 父评论ID={parent_id}")

    @pytest.mark.asyncio
    async def test_get_comment_list(self, client: AsyncClient, test_user_token: str):
        """测试获取评论列表"""
        # 先创建一篇文章
        create_response = await client.post(
            "/api/v1/articles",
            json={
                "title": "评论列表测试文章",
                "content": "测试评论列表功能"
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        article_id = create_response.json()["id"]

        # 创建多条评论
        for i in range(3):
            await client.post(
                f"/api/v1/articles/{article_id}/comments",
                json={
                    "content": f"测试评论 {i + 1}"
                },
                headers={"Authorization": f"Bearer {test_user_token}"}
            )

        # 获取评论列表
        response = await client.get(
            f"/api/v1/articles/{article_id}/comments?page=1&page_size=10"
        )
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 3
        assert len(data["items"]) == 3
        print(f"✅ 获取评论列表成功: 总数={data['total']}, 当前页数量={len(data['items'])}")

    @pytest.mark.asyncio
    async def test_delete_article(self, client: AsyncClient, test_user_token: str):
        """测试删除文章"""
        # 先创建一篇文章
        create_response = await client.post(
            "/api/v1/articles",
            json={
                "title": "待删除文章",
                "content": "这篇文章将被删除"
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        article_id = create_response.json()["id"]

        # 删除文章
        response = await client.delete(
            f"/api/v1/articles/{article_id}",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        assert response.json()["message"] == "文章已删除"
        print(f"✅ 删除文章成功: ID={article_id}")

        # 验证文章已删除
        detail_response = await client.get(
            f"/api/v1/articles/{article_id}",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert detail_response.status_code == 404
        print(f"✅ 验证文章已删除: 返回404")

    @pytest.mark.asyncio
    async def test_complete_workflow(self, client: AsyncClient, test_user_token: str, test_user_id: int):
        """测试完整工作流：创建文章 -> 点赞收藏 -> 评论 -> 子评论"""
        print("\n" + "="*50)
        print("开始完整工作流测试")
        print("="*50)

        # 1. 创建文章
        create_response = await client.post(
            "/api/v1/articles",
            json={
                "title": "完整工作流测试文章",
                "content": "这是一篇用于测试完整工作流的文章，包含点赞、收藏、评论等功能。"
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        article_id = create_response.json()["id"]
        print(f"1️⃣ 创建文章: ID={article_id}")

        # 2. 点赞
        await client.post(
            f"/api/v1/articles/{article_id}/like",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        print(f"2️⃣ 点赞文章: ID={article_id}")

        # 3. 收藏
        await client.post(
            f"/api/v1/articles/{article_id}/favorite",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        print(f"3️⃣ 收藏文章: ID={article_id}")

        # 4. 创建评论
        comment_response = await client.post(
            f"/api/v1/articles/{article_id}/comments",
            json={
                "content": "这是一条顶级评论"
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        comment_id = comment_response.json()["id"]
        print(f"4️⃣ 创建评论: ID={comment_id}")

        # 5. 创建子评论
        reply_response = await client.post(
            f"/api/v1/articles/{article_id}/comments",
            json={
                "content": "这是一条子评论",
                "parent_id": comment_id,
                "reply_to_user_id": test_user_id
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        reply_id = reply_response.json()["id"]
        print(f"5️⃣ 创建子评论: ID={reply_id}")

        # 6. 验证最终状态
        detail_response = await client.get(
            f"/api/v1/articles/{article_id}",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        final_data = detail_response.json()

        print(f"\n📊 最终状态:")
        print(f"   - 点赞数: {final_data['like_count']}")
        print(f"   - 收藏数: {final_data['favorite_count']}")
        print(f"   - 评论数: {final_data['comment_count']}")
        print(f"   - 浏览数: {final_data['view_count']}")
        print(f"   - 已点赞: {final_data['is_liked']}")
        print(f"   - 已收藏: {final_data['is_favorited']}")

        assert final_data["like_count"] == 1
        assert final_data["favorite_count"] == 1
        assert final_data["comment_count"] == 2
        assert final_data["is_liked"] is True
        assert final_data["is_favorited"] is True

        print("\n✅ 完整工作流测试通过！")
        print("="*50)
