"""阿里云 OSS 客户端工具"""

import asyncio
from functools import lru_cache
from typing import BinaryIO

import oss2

from app.core.config import settings


@lru_cache
def get_oss_bucket() -> oss2.Bucket:
    """获取 OSS Bucket 实例（单例）"""
    auth = oss2.Auth(settings.OSS_ACCESS_KEY_ID, settings.OSS_ACCESS_KEY_SECRET)
    return oss2.Bucket(auth, settings.OSS_ENDPOINT, settings.OSS_BUCKET_NAME)


async def upload_file_to_oss(object_name: str, file_data: bytes | BinaryIO) -> str:
    """
    上传文件到 OSS

    Args:
        object_name: OSS 对象名称（文件路径）
        file_data: 文件数据（字节或文件对象）

    Returns:
        文件的公网访问 URL
    """
    bucket = get_oss_bucket()

    # oss2 是同步库，使用 to_thread 避免阻塞事件循环
    await asyncio.to_thread(bucket.put_object, object_name, file_data)

    # 返回文件 URL（如果 bucket 是私有的，需要生成签名 URL）
    return f"https://{settings.OSS_BUCKET_NAME}.{settings.OSS_ENDPOINT}/{object_name}"


async def generate_presigned_url(object_name: str, expires: int | None = None) -> str:
    """
    生成预签名 URL（用于私有 bucket 的临时访问）

    Args:
        object_name: OSS 对象名称
        expires: 过期时间（秒），默认使用配置值

    Returns:
        预签名 URL
    """
    bucket = get_oss_bucket()
    expires = expires or settings.OSS_URL_EXPIRE_SECONDS

    # 生成签名 URL
    url = await asyncio.to_thread(bucket.sign_url, "GET", object_name, expires)
    return url


async def download_file_from_oss(object_name: str) -> bytes:
    """
    从 OSS 下载文件

    Args:
        object_name: OSS 对象名称

    Returns:
        文件内容（字节）
    """
    bucket = get_oss_bucket()

    # 下载文件
    result = await asyncio.to_thread(bucket.get_object, object_name)
    return result.read()


async def delete_file_from_oss(object_name: str) -> None:
    """
    从 OSS 删除文件

    Args:
        object_name: OSS 对象名称
    """
    bucket = get_oss_bucket()
    await asyncio.to_thread(bucket.delete_object, object_name)


async def check_file_exists(object_name: str) -> bool:
    """
    检查文件是否存在

    Args:
        object_name: OSS 对象名称

    Returns:
        文件是否存在
    """
    bucket = get_oss_bucket()
    return await asyncio.to_thread(bucket.object_exists, object_name)
