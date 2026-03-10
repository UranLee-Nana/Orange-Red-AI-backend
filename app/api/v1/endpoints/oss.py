"""OSS 文件上传下载接口"""

from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import StreamingResponse

from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.oss import FileDeleteOut, FileUploadOut, PresignedUrlOut
from app.services.oss_service import OSSService

router = APIRouter(prefix="/oss", tags=["OSS"])


@router.post(
    "/upload",
    response_model=FileUploadOut,
    summary="上传文件到 OSS",
    description="上传文件到阿里云 OSS，支持图片、文档、视频等多种格式",
)
async def upload_file(
    file: UploadFile = File(..., description="要上传的文件"),
    folder: str = Query("uploads", description="存储文件夹"),
    current_user: User = Depends(get_current_user),
) -> FileUploadOut:
    """上传文件"""
    service = OSSService()
    return await service.upload_file(file, folder)


@router.get(
    "/presigned-url",
    response_model=PresignedUrlOut,
    summary="获取文件预签名 URL",
    description="生成临时访问 URL，用于私有 bucket 的文件访问",
)
async def get_presigned_url(
    object_name: str = Query(..., description="OSS 对象名称"),
    expires: int | None = Query(None, description="过期时间（秒）", ge=60, le=86400),
    current_user: User = Depends(get_current_user),
) -> PresignedUrlOut:
    """获取预签名 URL"""
    service = OSSService()
    return await service.get_presigned_url(object_name, expires)


@router.get(
    "/download",
    summary="下载文件",
    description="从 OSS 下载文件",
    responses={
        200: {"description": "文件内容", "content": {"application/octet-stream": {}}},
        404: {"description": "文件不存在"},
    },
)
async def download_file(
    object_name: str = Query(..., description="OSS 对象名称"),
    current_user: User = Depends(get_current_user),
) -> StreamingResponse:
    """下载文件"""
    service = OSSService()
    file_data = await service.download_file(object_name)

    # 从对象名称提取文件名
    filename = object_name.split("/")[-1]

    return StreamingResponse(
        iter([file_data]),
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.delete(
    "/delete",
    response_model=FileDeleteOut,
    summary="删除文件",
    description="从 OSS 删除文件",
)
async def delete_file(
    object_name: str = Query(..., description="OSS 对象名称"),
    current_user: User = Depends(get_current_user),
) -> FileDeleteOut:
    """删除文件"""
    service = OSSService()
    return await service.delete_file(object_name)
