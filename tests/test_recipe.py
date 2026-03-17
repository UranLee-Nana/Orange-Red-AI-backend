"""养生食谱功能测试"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


class TestRecipeAPI:
    """食谱 API 测试"""

    @pytest.mark.asyncio
    async def test_create_recipe(self, client: AsyncClient, test_user_token: str):
        """测试创建食谱"""
        response = await client.post(
            "/api/v1/recipes",
            json={
                "title": "枸杞红枣养生汤",
                "description": "一道简单营养的养生汤品，适合秋冬季节饮用。",
                "cover_image": "https://example.com/soup.jpg",
                "ingredients": ["枸杞10g", "红枣5颗", "冰糖适量", "清水500ml"],
                "steps": [
                    "将枸杞和红枣洗净备用",
                    "锅中加入清水，大火烧开",
                    "放入红枣，小火煮15分钟",
                    "加入枸杞和冰糖，再煮5分钟即可"
                ]
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "枸杞红枣养生汤"
        assert data["description"] == "一道简单营养的养生汤品，适合秋冬季节饮用。"
        assert data["like_count"] == 0
        assert data["favorite_count"] == 0
        assert data["view_count"] == 0
        assert data["is_liked"] is False
        assert data["is_favorited"] is False
        assert "author" in data
        print(f"✅ 创建食谱成功: ID={data['id']}, 标题={data['title']}")

    @pytest.mark.asyncio
    async def test_get_recipe_list(self, client: AsyncClient, test_user_token: str):
        """测试获取食谱列表"""
        # 先创建几个食谱
        for i in range(3):
            await client.post(
                "/api/v1/recipes",
                json={
                    "title": f"养生食谱 {i + 1}",
                    "description": f"第 {i + 1} 个养生食谱",
                    "ingredients": [f"食材A{i}", f"食材B{i}"],
                    "steps": [f"步骤1-{i}", f"步骤2-{i}"]
                },
                headers={"Authorization": f"Bearer {test_user_token}"}
            )

        # 获取食谱列表
        response = await client.get(
            "/api/v1/recipes?page=1&page_size=10",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "total" in data
        assert "items" in data
        assert len(data["items"]) >= 3
        print(f"✅ 获取食谱列表成功: 总数={data['total']}, 当前页数量={len(data['items'])}")

    @pytest.mark.asyncio
    async def test_get_recipe_list_hot(self, client: AsyncClient, test_user_token: str):
        """测试按热度排序获取食谱列表"""
        response = await client.get(
            "/api/v1/recipes?page=1&page_size=10&sort_by=hot",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "total" in data
        assert "items" in data
        print(f"✅ 按热度获取食谱列表成功: 总数={data['total']}")

    @pytest.mark.asyncio
    async def test_get_recipe_detail(self, client: AsyncClient, test_user_token: str):
        """测试获取食谱详情（包含食材和步骤）"""
        # 先创建一个食谱
        create_response = await client.post(
            "/api/v1/recipes",
            json={
                "title": "详情测试食谱",
                "description": "测试详情接口",
                "ingredients": ["食材A", "食材B", "食材C"],
                "steps": ["步骤一", "步骤二", "步骤三"]
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        recipe_id = create_response.json()["id"]

        # 获取食谱详情
        response = await client.get(
            f"/api/v1/recipes/{recipe_id}",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == recipe_id
        assert data["title"] == "详情测试食谱"
        assert data["view_count"] == 1
        # 验证食材和步骤是分开的字段
        assert data["ingredients"] == ["食材A", "食材B", "食材C"]
        assert data["steps"] == ["步骤一", "步骤二", "步骤三"]
        print(f"✅ 获取食谱详情成功: ID={data['id']}, 食材数={len(data['ingredients'])}, 步骤数={len(data['steps'])}")

    @pytest.mark.asyncio
    async def test_update_recipe(self, client: AsyncClient, test_user_token: str):
        """测试更新食谱"""
        # 先创建一个食谱
        create_response = await client.post(
            "/api/v1/recipes",
            json={
                "title": "原始食谱",
                "description": "原始描述",
                "ingredients": ["原始食材"],
                "steps": ["原始步骤"]
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        recipe_id = create_response.json()["id"]

        # 更新食谱
        response = await client.put(
            f"/api/v1/recipes/{recipe_id}",
            json={
                "title": "更新后的食谱",
                "description": "更新后的描述",
                "ingredients": ["新食材A", "新食材B"],
                "steps": ["新步骤1", "新步骤2", "新步骤3"]
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "更新后的食谱"
        print(f"✅ 更新食谱成功: ID={data['id']}, 新标题={data['title']}")

    @pytest.mark.asyncio
    async def test_like_recipe(self, client: AsyncClient, test_user_token: str):
        """测试喜欢食谱"""
        # 先创建一个食谱
        create_response = await client.post(
            "/api/v1/recipes",
            json={
                "title": "喜欢测试食谱",
                "description": "测试喜欢功能",
                "ingredients": ["食材"],
                "steps": ["步骤"]
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        recipe_id = create_response.json()["id"]

        # 喜欢
        response = await client.post(
            f"/api/v1/recipes/{recipe_id}/like",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        assert response.json()["message"] == "喜欢成功"
        print(f"✅ 喜欢成功: 食谱ID={recipe_id}")

        # 验证喜欢状态
        detail_response = await client.get(
            f"/api/v1/recipes/{recipe_id}",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert detail_response.json()["like_count"] == 1
        assert detail_response.json()["is_liked"] is True
        print(f"✅ 验证喜欢状态: 喜欢数=1, 已喜欢=True")

        # 取消喜欢
        response = await client.post(
            f"/api/v1/recipes/{recipe_id}/like",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        assert response.json()["message"] == "取消喜欢"
        print(f"✅ 取消喜欢成功: 食谱ID={recipe_id}")

    @pytest.mark.asyncio
    async def test_favorite_recipe(self, client: AsyncClient, test_user_token: str):
        """测试收藏食谱"""
        # 先创建一个食谱
        create_response = await client.post(
            "/api/v1/recipes",
            json={
                "title": "收藏测试食谱",
                "description": "测试收藏功能",
                "ingredients": ["食材"],
                "steps": ["步骤"]
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        recipe_id = create_response.json()["id"]

        # 收藏
        response = await client.post(
            f"/api/v1/recipes/{recipe_id}/favorite",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        assert response.json()["message"] == "收藏成功"
        print(f"✅ 收藏成功: 食谱ID={recipe_id}")

        # 验证收藏状态
        detail_response = await client.get(
            f"/api/v1/recipes/{recipe_id}",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert detail_response.json()["favorite_count"] == 1
        assert detail_response.json()["is_favorited"] is True
        print(f"✅ 验证收藏状态: 收藏数=1, 已收藏=True")

        # 取消收藏
        response = await client.post(
            f"/api/v1/recipes/{recipe_id}/favorite",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        assert response.json()["message"] == "取消收藏"
        print(f"✅ 取消收藏成功: 食谱ID={recipe_id}")

    @pytest.mark.asyncio
    async def test_delete_recipe(self, client: AsyncClient, test_user_token: str):
        """测试删除食谱"""
        # 先创建一个食谱
        create_response = await client.post(
            "/api/v1/recipes",
            json={
                "title": "待删除食谱",
                "description": "这个食谱将被删除",
                "ingredients": ["食材"],
                "steps": ["步骤"]
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        recipe_id = create_response.json()["id"]

        # 删除食谱
        response = await client.delete(
            f"/api/v1/recipes/{recipe_id}",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        assert response.json()["message"] == "食谱已删除"
        print(f"✅ 删除食谱成功: ID={recipe_id}")

        # 验证已删除
        detail_response = await client.get(
            f"/api/v1/recipes/{recipe_id}",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert detail_response.status_code == 404
        print(f"✅ 验证食谱已删除: 返回404")

    @pytest.mark.asyncio
    async def test_recipe_complete_workflow(self, client: AsyncClient, test_user_token: str):
        """测试完整工作流：创建食谱 -> 查看详情 -> 喜欢 -> 收藏 -> 热度排行"""
        print("\n" + "=" * 50)
        print("开始食谱完整工作流测试")
        print("=" * 50)

        # 1. 创建食谱
        create_response = await client.post(
            "/api/v1/recipes",
            json={
                "title": "银耳莲子羹",
                "description": "传统养生甜品，滋阴润肺。",
                "cover_image": "https://example.com/dessert.jpg",
                "ingredients": ["银耳1朵", "莲子20颗", "红枣5颗", "冰糖适量", "枸杞少许"],
                "steps": [
                    "银耳提前泡发，撕成小朵",
                    "莲子去心，红枣洗净",
                    "所有食材放入炖锅，加适量水",
                    "大火烧开后转小火炖2小时",
                    "最后加入冰糖和枸杞，再炖10分钟即可"
                ]
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        recipe_id = create_response.json()["id"]
        print(f"1. 创建食谱: ID={recipe_id}")

        # 2. 查看详情
        detail_response = await client.get(
            f"/api/v1/recipes/{recipe_id}",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        detail = detail_response.json()
        assert detail["ingredients"] == ["银耳1朵", "莲子20颗", "红枣5颗", "冰糖适量", "枸杞少许"]
        assert len(detail["steps"]) == 5
        print(f"2. 查看详情: 食材数={len(detail['ingredients'])}, 步骤数={len(detail['steps'])}")

        # 3. 喜欢
        await client.post(
            f"/api/v1/recipes/{recipe_id}/like",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        print(f"3. 喜欢食谱: ID={recipe_id}")

        # 4. 收藏
        await client.post(
            f"/api/v1/recipes/{recipe_id}/favorite",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        print(f"4. 收藏食谱: ID={recipe_id}")

        # 5. 验证最终状态
        final_response = await client.get(
            f"/api/v1/recipes/{recipe_id}",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        final_data = final_response.json()

        print(f"\n最终状态:")
        print(f"   - 喜欢数: {final_data['like_count']}")
        print(f"   - 收藏数: {final_data['favorite_count']}")
        print(f"   - 浏览数: {final_data['view_count']}")
        print(f"   - 已喜欢: {final_data['is_liked']}")
        print(f"   - 已收藏: {final_data['is_favorited']}")

        assert final_data["like_count"] == 1
        assert final_data["favorite_count"] == 1
        assert final_data["is_liked"] is True
        assert final_data["is_favorited"] is True

        # 6. 按热度获取列表
        hot_response = await client.get(
            "/api/v1/recipes?sort_by=hot&page=1&page_size=10",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert hot_response.status_code == 200
        print(f"5. 热度排行: 总数={hot_response.json()['total']}")

        print("\n✅ 食谱完整工作流测试通过！")
        print("=" * 50)


class TestFavoriteAPI:
    """统一收藏列表 API 测试"""

    @pytest.mark.asyncio
    async def test_get_article_favorites(self, client: AsyncClient, test_user_token: str):
        """测试获取文章收藏列表"""
        # 先创建并收藏一篇文章
        create_response = await client.post(
            "/api/v1/articles",
            json={"title": "收藏测试文章", "content": "测试内容"},
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        article_id = create_response.json()["id"]
        await client.post(
            f"/api/v1/articles/{article_id}/favorite",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )

        # 获取文章收藏列表
        response = await client.get(
            "/api/v1/me/favorites?type=article&page=1&page_size=10",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["type"] == "article"
        assert data["total"] >= 1
        print(f"✅ 获取文章收藏列表成功: 总数={data['total']}")

    @pytest.mark.asyncio
    async def test_get_recipe_favorites(self, client: AsyncClient, test_user_token: str):
        """测试获取食谱收藏列表"""
        # 先创建并收藏一个食谱
        create_response = await client.post(
            "/api/v1/recipes",
            json={
                "title": "收藏列表测试食谱",
                "description": "测试",
                "ingredients": ["食材"],
                "steps": ["步骤"]
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        recipe_id = create_response.json()["id"]
        await client.post(
            f"/api/v1/recipes/{recipe_id}/favorite",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )

        # 获取食谱收藏列表
        response = await client.get(
            "/api/v1/me/favorites?type=recipe&page=1&page_size=10",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["type"] == "recipe"
        assert data["total"] >= 1
        print(f"✅ 获取食谱收藏列表成功: 总数={data['total']}")


class TestLikeAPI:
    """统一喜欢列表 API 测试"""

    @pytest.mark.asyncio
    async def test_get_article_likes(self, client: AsyncClient, test_user_token: str):
        """测试获取文章喜欢列表"""
        # 先创建并点赞一篇文章
        create_response = await client.post(
            "/api/v1/articles",
            json={"title": "喜欢测试文章", "content": "测试内容"},
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        article_id = create_response.json()["id"]
        await client.post(
            f"/api/v1/articles/{article_id}/like",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )

        # 获取文章喜欢列表
        response = await client.get(
            "/api/v1/me/likes?type=article&page=1&page_size=10",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["type"] == "article"
        assert data["total"] >= 1
        print(f"✅ 获取文章喜欢列表成功: 总数={data['total']}")

    @pytest.mark.asyncio
    async def test_get_recipe_likes(self, client: AsyncClient, test_user_token: str):
        """测试获取食谱喜欢列表"""
        # 先创建并喜欢一个食谱
        create_response = await client.post(
            "/api/v1/recipes",
            json={
                "title": "喜欢列表测试食谱",
                "description": "测试",
                "ingredients": ["食材"],
                "steps": ["步骤"]
            },
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        recipe_id = create_response.json()["id"]
        await client.post(
            f"/api/v1/recipes/{recipe_id}/like",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )

        # 获取食谱喜欢列表
        response = await client.get(
            "/api/v1/me/likes?type=recipe&page=1&page_size=10",
            headers={"Authorization": f"Bearer {test_user_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["type"] == "recipe"
        assert data["total"] >= 1
        print(f"✅ 获取食谱喜欢列表成功: 总数={data['total']}")
