"""OSS 业务逻辑层"""

import uuid
from datetime import datetime
from pathlib import Path

from fastapi import UploadFile

from app.core.config import settings
from app.core.exceptions import BusinessError
from app.schemas.oss import FileDeleteOut, FileUploadOut, PresignedUrlOut
from app.utils.oss_client import (
    check_file_exists,
    delete_file_from_oss,
    download_file_from_oss,
    generate_presigned_url,
    upload_file_to_oss,
)


class OSSService:
    """OSS 服务类"""

    # 允许的文件扩展名（可根据需求调整）
    ALLOWED_EXTENSIONS = {
        ".jpg",
        ".jpeg",
        ".png",
        ".gif",
        ".bmp",
        ".webp",
        ".pdf",
        ".doc",
        ".docx",
        ".xls",
        ".xlsx",
        ".ppt",
        ".pptx",
        ".txt",
        ".zip",
        ".rar",
        ".mp4",
        ".mp3",
    }

    # 最大文件大小（字节）
    MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB

    @staticmethod
    def _generate_object_name(filename: str, folder: str = "uploads") -> str:
        """
        生成 OSS 对象名称（带时间戳和 UUID 避免重名）

        Args:
            filename: 原始文件名
            folder: 存储文件夹

        Returns:
            OSS 对象名称
        """
        # 获取文件扩展名
        ext = Path(filename).suffix.lower()

        # 生成唯一文件名：folder/YYYYMMDD/uuid.ext
        date_str = datetime.now().strftime("%Y%m%d")
        unique_name = f"{uuid.uuid4().hex}{ext}"

        return f"{folder}/{date_str}/{unique_name}"

    @staticmethod
    def _validate_file(file: UploadFile) -> None:
        """
        验证上传文件

        Args:
            file: 上传的文件

        Raises:
            BusinessError: 文件验证失败
        """
        # 检查文件名
        if not file.filename:
            raise BusinessError(code="INVALID_FILE", message="文件名不能为空", status_code=400)

        # 检查文件扩展名
        ext = Path(file.filename).suffix.lower()
        if ext not in OSSService.ALLOWED_EXTENSIONS:
            raise BusinessError(
                code="INVALID_FILE_TYPE",
                message=f"不支持的文件类型：{ext}",
                status_code=400,
            )

        # 检查文件大小
        if file.size and file.size > OSSService.MAX_FILE_SIZE:
            raise BusinessError(
                code="FILE_TOO_LARGE",
                message=f"文件大小超过限制（最大 {OSSService.MAX_FILE_SIZE // 1024 // 1024}MB）",
                status_code=400,
            )

    async def upload_file(self, file: UploadFile, folder: str = "uploads") -> FileUploadOut:
        """
        上传文件到 OSS

        Args:
            file: 上传的文件
            folder: 存储文件夹

        Returns:
            文件上传结果
        """
        # 验证文件
        self._validate_file(file)

        # 生成对象名称
        object_name = self._generate_object_name(file.filename or "unknown", folder)

        # 读取文件内容
        file_data = await file.read()
        file_size = len(file_data)

        # 上传到 OSS
        url = await upload_file_to_oss(object_name, file_data)

        return FileUploadOut(object_name=object_name, url=url, size=file_size)

    async def get_presigned_url(self, object_name: str, expires: int | None = None) -> PresignedUrlOut:
        """
        获取文件的预签名 URL

        Args:
            object_name: OSS 对象名称
            expires: 过期时间（秒）

        Returns:
            预签名 URL
        """
        # 检查文件是否存在
        exists = await check_file_exists(object_name)
        if not exists:
            raise BusinessError(code="FILE_NOT_FOUND", message="文件不存在", status_code=404)

        # 生成预签名 URL
        expires = expires or settings.OSS_URL_EXPIRE_SECONDS
        url = await generate_presigned_url(object_name, expires)

        return PresignedUrlOut(object_name=object_name, url=url, expires_in=expires)

    async def download_file(self, object_name: str) -> bytes:
        """
        下载文件

        Args:
            object_name: OSS 对象名称

        Returns:
            文件内容
        """
        # 检查文件是否存在
        exists = await check_file_exists(object_name)
        if not exists:
            raise BusinessError(code="FILE_NOT_FOUND", message="文件不存在", status_code=404)

        # 下载文件
        return await download_file_from_oss(object_name)

    async def delete_file(self, object_name: str) -> FileDeleteOut:
        """
        删除文件

        Args:
            object_name: OSS 对象名称

        Returns:
            删除结果
        """
        # 检查文件是否存在
        exists = await check_file_exists(object_name)
        if not exists:
            raise BusinessError(code="FILE_NOT_FOUND", message="文件不存在", status_code=404)

        # 删除文件
        await delete_file_from_oss(object_name)

        return FileDeleteOut(object_name=object_name, success=True)
