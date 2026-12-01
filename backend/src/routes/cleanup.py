from fastapi import APIRouter, Body, Depends
from pydantic import BaseModel, ConfigDict, Field

from src.security.access import Actor, is_admin
from src.services.cleanup import run_pass


router = APIRouter(prefix="/api/cleanup", tags=["cleanup"])


class CleanupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expired_before_ms: int | None = Field(default=None, ge=0, le=9_000_000_000_000)


@router.post("")
def trigger(
    current: Actor = Depends(is_admin),
    body: CleanupRequest = Body(default_factory=CleanupRequest),
):
    """执行一轮月底清理；缺省截止为本月 1 日 0 点（UTC），之前的批次视为过期。"""
    return run_pass(body.expired_before_ms, current.email)
