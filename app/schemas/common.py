from pydantic import BaseModel


class PaginationParams(BaseModel):
    page: int = 1
    page_size: int = 20


class ListOut(BaseModel):
    total: int
    page: int
    page_size: int
    items: list


class HealthCheckItem(BaseModel):
    """单个健康检查项。"""

    status: str
    message: str | None = None


class HealthCheckOut(BaseModel):
    """健康检查响应。"""

    status: str
    checks: dict[str, HealthCheckItem]
