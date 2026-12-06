"""档案勘误与公众查阅答复接续路由。

路由层只负责请求参数装配与结果封装，状态流转和业务校验全部位于
hydrology_archive / public_service 两个领域服务中。
"""
from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.schemas import ActionResult
from app.services import SERVICES
from app.services.hydrology_archive import HydrologyArchiveService
from app.services.public_service import PublicServiceService

router = APIRouter(prefix="/api", tags=["档案勘误与公众答复"])


class CorrigendumPayload(BaseModel):
    申请号: str
    更正表号: str
    原单位: str
    更正单位: str
    勘误范围: str
    勘误说明: str | None = ""
    引用依据: list[dict[str, Any]] = Field(default_factory=list)
    附件清单: list[dict[str, Any]] = Field(default_factory=list)


class AcknowledgePayload(BaseModel):
    勘误编号: str
    签收人: str
    签收时间: str | None = None


class ReplyCorrectionPayload(BaseModel):
    整编档案ID: int


class ReplyPayload(BaseModel):
    引用依据: list[dict[str, Any]] = Field(default_factory=list)
    发出材料: list[dict[str, Any]] = Field(default_factory=list)
    发送回执号: str
    经办人: str
    发送时间: str
    需继续补答: bool = False


def _archive_service() -> HydrologyArchiveService:
    return SERVICES["hydrology_archive"]  # type: ignore[return-value]


def _public_service() -> PublicServiceService:
    return SERVICES["public_service"]  # type: ignore[return-value]


# ---- 资料整编窗口：归档后勘误 ----
@router.post("/hydrology_archive/{entry_id}/corrigendum", response_model=ActionResult)
def submit_corrigendum(entry_id: int, payload: CorrigendumPayload) -> ActionResult:
    entry, message = _archive_service().submit_corrigendum(entry_id, payload.model_dump())
    return ActionResult(ok=entry is not None, message=message, entry=entry)


@router.post("/hydrology_archive/{entry_id}/corrigendum/acknowledge", response_model=ActionResult)
def acknowledge_corrigendum(entry_id: int, payload: AcknowledgePayload) -> ActionResult:
    received_at = payload.签收时间 or date.today().isoformat()
    entry, message = _archive_service().acknowledge_corrigendum(
        entry_id, payload.勘误编号.strip(), payload.签收人, received_at)
    return ActionResult(ok=entry is not None, message=message, entry=entry)


# ---- 公众服务窗口：在办答复更正与提供答复 ----
@router.post("/public_service/{entry_id}/reply-correction", response_model=ActionResult)
def submit_reply_correction(entry_id: int, payload: ReplyCorrectionPayload) -> ActionResult:
    entry, message = _public_service().submit_reply_correction(entry_id, payload.model_dump())
    return ActionResult(ok=entry is not None, message=message, entry=entry)


@router.post("/public_service/{entry_id}/reply", response_model=ActionResult)
def provide_reply(entry_id: int, payload: ReplyPayload) -> ActionResult:
    entry, message = _public_service().provide_reply(entry_id, payload.model_dump())
    return ActionResult(ok=entry is not None, message=message, entry=entry)


# ---- 两个窗口共用：按原申请号核对当时发出的材料与后来更正的内容 ----
@router.get("/application/{application_no}/review")
def review_application(application_no: str) -> dict[str, Any]:
    return _public_service().review_by_application_no(application_no)
