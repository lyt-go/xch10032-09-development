"""资料整编领域服务：归档后勘误流程与勘误签收。

普通状态流转仍复用基类骨架；归档（已归档）之后允许档案员对整编表
提交勘误，由窗口签收后生效。勘误范围、引用依据和附件版本会被公众
服务窗口在提供答复时读取。
"""
from __future__ import annotations

from typing import Any

from app.services.base import BaseModuleService
from app.store import store


class HydrologyArchiveService(BaseModuleService):
    MODULE = "hydrology_archive"
    ENTITY = "整编档案"
    OPERATION_TERM = "开始整编"
    ACTION_HOLD = None
    LIST_FIELDS = ["整编年度", "整编项目", "原始数据", "整编成果", "整编规范", "整编人", "完成日期", "备注说明"]
    REQUIRED_FIELDS = ["整编年度", "整编项目", "原始数据"]
    STATUS_ORDER = ["待整编", "整编中", "已审查", "已刊印", "已归档"]
    ACTION_RULES = {"开始整编": "整编中", "完成整编": "已审查", "审查确认": "已刊印", "刊印发文": "已归档"}
    NEGATIVE_ACTIONS = []

    # ---- 归档后勘误：档案员提交勘误 ----
    def submit_corrigendum(
        self,
        entry_id: int,
        payload: dict[str, Any],
    ) -> tuple[dict[str, Any] | None, str]:
        with store.edit(self.MODULE):
            entry = store.find(self.MODULE, entry_id)
            if entry is None:
                return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
            if entry.get("status") != "已归档":
                return None, "仅已归档的整编档案可在归档后办理勘误"

            application_no = str(payload.get("申请号") or "").strip()
            table_no = str(payload.get("更正表号") or "").strip()
            old_unit = str(payload.get("原单位") or "").strip()
            new_unit = str(payload.get("更正单位") or "").strip()
            scope = str(payload.get("勘误范围") or "").strip()
            reason = str(payload.get("勘误说明") or "").strip()
            basis = payload.get("引用依据")
            attachments = payload.get("附件清单")

            missing = [
                name for name, value in (
                    ("申请号", application_no),
                    ("更正表号", table_no),
                    ("原单位", old_unit),
                    ("更正单位", new_unit),
                    ("勘误范围", scope),
                ) if not value
            ]
            if missing:
                return None, f"缺少勘误必填内容：{'、'.join(missing)}"
            if old_unit == new_unit:
                return None, "更正单位与原单位一致，无须办理勘误"
            if not isinstance(basis, list) or not basis or not all(
                isinstance(item, dict) and str(item.get("依据编号") or "").strip()
                and str(item.get("依据内容") or "").strip()
                for item in basis
            ):
                return None, "一份勘误只能登记一套完整的引用依据（依据编号、依据内容均不得为空）"
            if not isinstance(attachments, list) or not attachments:
                return None, "缺少附件清单，无法界定更正附件与无须更改的原始数值附件"

            normalized: list[dict[str, Any]] = []
            corrected_attachments: list[str] = []
            for index, item in enumerate(attachments, start=1):
                if not isinstance(item, dict):
                    return None, "附件清单格式不正确"
                name = str(item.get("附件名称") or "").strip()
                affected = bool(item.get("是否更正"))
                if not name:
                    return None, f"第 {index} 个附件缺少附件名称"
                if affected:
                    old_version = str(item.get("原版本号") or "").strip()
                    new_version = str(item.get("新版本号") or "").strip()
                    if not old_version or not new_version or old_version == new_version:
                        return None, f"更正附件「{name}」必须填写不同的原版本号与新版本号"
                    normalized.append({
                        "附件名称": name,
                        "是否更正": True,
                        "原版本号": old_version,
                        "新版本号": new_version,
                        "原单位": old_unit,
                        "更正单位": new_unit,
                    })
                    corrected_attachments.append(name)
                else:
                    version = str(item.get("版本号") or "").strip()
                    if not version:
                        return None, f"未更改附件「{name}」必须填写版本号"
                    normalized.append({
                        "附件名称": name,
                        "是否更正": False,
                        "版本号": version,
                    })
            if not corrected_attachments:
                return None, "勘误至少应包含一个被更正的附件，未受影响的原始数值附件请标记为无须更改"

            records = entry.setdefault("勘误记录", [])
            if any(
                record.get("申请号") == application_no
                and record.get("更正表号") == table_no
                and record.get("状态") in ("待签收", "已签收")
                for record in records
            ):
                return None, f"申请号 {application_no} 针对表号 {table_no} 的勘误已存在，不得重复提交"

            record = {
                "勘误编号": f"GE-{entry_id}-{len(records) + 1:02d}",
                "申请号": application_no,
                "更正表号": table_no,
                "原单位": old_unit,
                "更正单位": new_unit,
                "勘误范围": scope,
                "勘误说明": reason,
                "引用依据": [dict(item) for item in basis],
                "附件清单": normalized,
                "更正附件": corrected_attachments,
                "状态": "待签收",
                "档案签收人": "",
                "档案签收时间": "",
            }
            records.append(record)
            entry["pending"] = True
            return entry, f"勘误 {record['勘误编号']} 已提交，等待档案窗口签收"

    # ---- 档案窗口签收勘误 ----
    def acknowledge_corrigendum(
        self,
        entry_id: int,
        corrigendum_no: str,
        receiver: str,
        received_at: str,
    ) -> tuple[dict[str, Any] | None, str]:
        with store.edit(self.MODULE):
            entry = store.find(self.MODULE, entry_id)
            if entry is None:
                return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
            record = next(
                (item for item in entry.get("勘误记录", []) if item.get("勘误编号") == corrigendum_no),
                None,
            )
            if record is None:
                return None, f"勘误 {corrigendum_no} 不存在"
            if record.get("状态") != "待签收":
                return None, f"勘误 {corrigendum_no} 已{record.get('状态')}，不能重复签收"
            if not receiver.strip():
                return None, "缺少签收人，无法完成勘误签收"
            record["状态"] = "已签收"
            record["档案签收人"] = receiver.strip()
            record["档案签收时间"] = received_at.strip()
            entry["pending"] = False
            return entry, f"勘误 {corrigendum_no} 已由 {receiver.strip()} 签收，更正内容生效"

    def latest_corrigendum(self, entry_id: int, application_no: str = "") -> dict[str, Any] | None:
        """返回档案窗口已签收的最新勘误。

        勘误针对整编档案的表号/单位，对引用同一份文件的所有窗口生效；
        申请号仅记录触发来源。优先返回与该申请号对应的勘误，否则返回
        该档案最近一次已签收勘误（同一份文件的更正同样适用）。
        未签收的勘误不向答复窗口生效。
        """
        entry = store.find(self.MODULE, entry_id)
        if entry is None:
            return None
        signed = [
            record for record in entry.get("勘误记录", [])
            if record.get("状态") == "已签收"
        ]
        if not signed:
            return None
        exact = [record for record in signed if record.get("申请号") == application_no]
        return exact[-1] if exact else signed[-1]
