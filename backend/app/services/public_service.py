"""公众服务领域服务：申请受理、勘误衔接、答复提供与发送回执。

公众服务窗口通过申请号与资料整编窗口衔接：
- 在办答复准备采用旧版材料时，可先提交更正，读取档案窗口已签收的勘误；
- 提供答复时只能引用一套完整的引用依据，并登记实际发出的材料版本；
- 已发答复保留发出当时的表号、单位与发送回执，事后不可改写；
- 未受影响的原始数值附件仍与已发答复对应查阅，不得与更正版混搭。
"""
from __future__ import annotations

from typing import Any

from app.services.base import BaseModuleService
from app.services.hydrology_archive import HydrologyArchiveService
from app.store import store


class PublicServiceService(BaseModuleService):
    MODULE = "public_service"
    ENTITY = "服务记录"
    OPERATION_TERM = "受理请求"
    ACTION_HOLD = None
    LIST_FIELDS = ["申请号", "服务内容", "服务对象", "服务方式", "服务效果", "反馈评价", "服务人", "服务日期", "备注说明"]
    REQUIRED_FIELDS = ["申请号", "服务内容", "服务对象", "服务方式"]
    STATUS_ORDER = ["待受理", "已受理", "已办结", "需跟进", "已评价"]
    ACTION_RULES = {"受理请求": "已受理", "提供答复": "已办结", "办结处理": "需跟进", "收集反馈": "已评价"}
    NEGATIVE_ACTIONS = []

    def _find_by_application_no(self, application_no: str) -> dict[str, Any] | None:
        return next(
            (row for row in store.rows(self.MODULE) if row.get("申请号") == application_no),
            None,
        )

    # ---- 在办答复窗口提交更正：读取整编确认的勘误范围与引用依据 ----
    def submit_reply_correction(
        self,
        entry_id: int,
        payload: dict[str, Any],
    ) -> tuple[dict[str, Any] | None, str]:
        with store.edit(self.MODULE):
            entry = store.find(self.MODULE, entry_id)
            if entry is None:
                return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
            if entry.get("status") not in ("已受理", "需跟进"):
                return None, "仅在办（已受理/需跟进）的答复可以提交更正"
            if entry.get("status") == "已受理" and entry.get("已发答复"):
                return None, "已发答复保留发出当时的表号、单位与回执，不能再对在办窗口重复更正"

            archive_id = payload.get("整编档案ID")
            if not isinstance(archive_id, int):
                return None, "缺少整编档案ID，无法核对勘误来源"
            application_no = str(entry.get("申请号") or "").strip()
            archive_service = HydrologyArchiveService()
            archive = store.find(archive_service.MODULE, archive_id)
            if archive is None:
                return None, f"整编档案 {archive_id} 不存在"
            record = archive_service.latest_corrigendum(archive_id, application_no)
            if record is None:
                return None, "资料整编窗口尚未签收与本申请号对应的勘误，暂不能提交更正"
            if entry.get("在办更正") and entry["在办更正"].get("勘误编号") == record["勘误编号"]:
                return None, f"勘误 {record['勘误编号']} 已在本答复窗口登记，请勿重复提交"

            entry["关联整编档案ID"] = archive_id
            entry["在办更正"] = {
                "勘误编号": record["勘误编号"],
                "申请号": application_no,
                "更正表号": record["更正表号"],
                "原单位": record["原单位"],
                "更正单位": record["更正单位"],
                "勘误范围": record["勘误范围"],
                "引用依据": [dict(item) for item in record["引用依据"]],
                "附件清单": [dict(item) for item in record["附件清单"]],
                "更正附件": list(record["更正附件"]),
            }
            entry["pending"] = True
            return entry, (
                f"已读取勘误 {record['勘误编号']}：表号 {record['更正表号']} 单位 "
                f"{record['原单位']} → {record['更正单位']}，请按更正后版本提供答复"
            )

    # ---- 提供答复：校验引用依据与材料版本，登记发送回执 ----
    def provide_reply(
        self,
        entry_id: int,
        payload: dict[str, Any],
    ) -> tuple[dict[str, Any] | None, str]:
        with store.edit(self.MODULE):
            entry = store.find(self.MODULE, entry_id)
            if entry is None:
                return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
            if entry.get("status") not in ("已受理", "需跟进"):
                return None, "仅在办（已受理/需跟进）的答复可以提供答复"

            basis = payload.get("引用依据")
            materials = payload.get("发出材料")
            receipt_no = str(payload.get("发送回执号") or "").strip()
            sender = str(payload.get("经办人") or "").strip()
            sent_at = str(payload.get("发送时间") or "").strip()
            need_follow_up = bool(payload.get("需继续补答", False))

            if not isinstance(basis, list) or len(basis) != 1 or not isinstance(basis[0], dict):
                return None, "一份在办答复只能提交一套完整的引用依据"
            basis_item = basis[0]
            if not str(basis_item.get("依据编号") or "").strip() or not str(basis_item.get("依据内容") or "").strip():
                return None, "引用依据不完整：依据编号与依据内容均不得为空"
            if not isinstance(materials, list) or not materials:
                return None, "缺少发出材料清单，无法登记实际发出的材料版本"
            for index, item in enumerate(materials, start=1):
                if not isinstance(item, dict) or not str(item.get("附件名称") or "").strip():
                    return None, f"第 {index} 项发出材料缺少附件名称"
                if not str(item.get("表号") or "").strip():
                    return None, f"第 {index} 项发出材料缺少表号"
                if not str(item.get("单位") or "").strip():
                    return None, f"第 {index} 项发出材料缺少单位"
                if not str(item.get("版本号") or "").strip():
                    return None, f"第 {index} 项发出材料缺少版本号"
            if not receipt_no or not sender or not sent_at:
                return None, "缺少发送回执号、经办人或发送时间，无法登记发送回执"

            correction = entry.get("在办更正")
            archive_id = entry.get("关联整编档案ID")
            confirmed_basis: list[dict[str, Any]] = []
            if correction:
                # 已提交更正：必须采用勘误后的单位与版本，且引用依据与整编确认的一套一致
                confirmed_basis = correction["引用依据"]
                if basis_item["依据编号"] != confirmed_basis[0]["依据编号"]:
                    return None, "引用依据与资料整编确认的勘误引用依据不一致"
                corrected_names = set(correction["更正附件"])
                expected_versions = {
                    item["附件名称"]: item["新版本号"]
                    for item in correction["附件清单"] if item.get("是否更正")
                }
                unaffected = {
                    item["附件名称"]: item["版本号"]
                    for item in correction["附件清单"] if not item.get("是否更正")
                }
                for item in materials:
                    name = item["附件名称"]
                    if name in corrected_names:
                        if item["单位"] != correction["更正单位"]:
                            return None, f"材料「{name}」仍使用旧单位 {item['单位']}，须改为 {correction['更正单位']}"
                        if item["版本号"] != expected_versions[name]:
                            return None, f"材料「{name}」版本与勘误确认的 {expected_versions[name]} 不一致"
                        if item["表号"] != correction["更正表号"]:
                            return None, f"材料「{name}」表号与勘误确认的 {correction['更正表号']} 不一致"
                    elif name in unaffected:
                        if item["版本号"] != unaffected[name]:
                            return None, f"未更改附件「{name}」版本号被改动，应保持 {unaffected[name]}"
                    else:
                        return None, f"材料「{name}」不在勘误确认的附件清单内，禁止随答复发出"
            elif archive_id:
                return None, "该答复关联了整编勘误但尚未提交更正，请先在在办窗口提交更正"

            # 同一份发出材料只能出现一个版本，禁止新旧版本混搭
            seen: dict[str, str] = {}
            for item in materials:
                name = item["附件名称"]
                if name in seen:
                    return None, f"材料「{name}」出现多个版本，已发送件不能两种版本混搭"
                seen[name] = item["版本号"]

            snapshot = {
                "发送回执号": receipt_no,
                "经办人": sender,
                "发送时间": sent_at,
                "表号": materials[0]["表号"],
                "单位": materials[0]["单位"],
                "发出材料": [dict(item) for item in materials],
                "引用依据": [dict(basis_item)],
                "依据勘误编号": correction["勘误编号"] if correction else "",
                "需继续补答": need_follow_up,
            }
            sent_replies = entry.setdefault("已发答复", [])
            if any(item.get("发送回执号") == receipt_no for item in sent_replies):
                return None, f"发送回执号 {receipt_no} 已登记，不能重复使用"
            sent_replies.append(snapshot)
            entry["在办更正"] = None
            entry["status"] = "需跟进" if need_follow_up else "已办结"
            entry["pending"] = need_follow_up
            entry["abnormal"] = False
            return entry, (
                f"答复已发出并登记回执 {receipt_no}，材料版本已固化"
                + ("，该申请需继续补答" if need_follow_up else "")
            )

    # 通用动作入口：拦截旧版「提供答复」，避免绕过勘误校验直接办结
    def run_action(self, entry_id: int, action: str) -> tuple[dict[str, Any] | None, str]:
        if action == "提供答复":
            return None, "提供答复须随附引用依据、发出材料与发送回执，请使用答复办理入口提交"
        return super().run_action(entry_id, action)

    # ---- 按原申请号核对：当时发送的材料 + 后来更正的内容 ----
    def review_by_application_no(self, application_no: str) -> dict[str, Any]:
        application_no = application_no.strip()
        entry = self._find_by_application_no(application_no)
        if entry is None:
            return {"申请号": application_no, "found": False, "message": "未找到该申请号对应的公众服务记录"}

        archive: dict[str, Any] | None = None
        corrigenda: list[dict[str, Any]] = []
        archive_id = entry.get("关联整编档案ID")
        if archive_id is not None:
            archive = store.find("hydrology_archive", archive_id)
            if archive:
                # 同一份文件的勘误对所有引用窗口可见，标注与本申请号的对应关系
                corrigenda = [
                    {**record, "与本申请同号": record.get("申请号") == application_no}
                    for record in archive.get("勘误记录", [])
                ]

        return {
            "申请号": application_no,
            "found": True,
            "公众服务记录": {
                "id": entry["id"],
                "申请号": entry.get("申请号"),
                "服务内容": entry.get("服务内容"),
                "服务对象": entry.get("服务对象"),
                "status": entry.get("status"),
                "关联整编档案ID": archive_id,
                "在办更正": entry.get("在办更正"),
            },
            "已发答复": entry.get("已发答复", []),
            "整编档案": (
                None if archive is None else {
                    "id": archive["id"],
                    "整编年度": archive.get("整编年度"),
                    "整编项目": archive.get("整编项目"),
                    "status": archive.get("status"),
                }
            ),
            "勘误记录": corrigenda,
        }
