"""OSS 相关的 Pydantic Schema"""

from pydantic import BaseModel, Field


class FileUploadOut(BaseModel):
    """文件上传响应"""

    object_name: str = Field(..., description="OSS 对象名称（文件路径）")
    url: str = Field(..., description="文件访问 URL")
    size: int = Field(..., description="文件大小（字节）")


class PresignedUrlOut(BaseModel):
    """预签名 URL 响应"""

    object_name: str = Field(..., description="OSS 对象名称")
    url: str = Field(..., description="预签名 URL")
    expires_in: int = Field(..., description="过期时间（秒）")


class FileDeleteOut(BaseModel):
    """文件删除响应"""

    object_name: str = Field(..., description="已删除的对象名称")
    success: bool = Field(True, description="是否删除成功")
