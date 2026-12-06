"""档案勘误与公众查阅答复接续的端到端场景测试。

直接驱动领域服务，覆盖：
1. 已归档整编档案提交勘误与窗口签收；
2. 公众服务在办答复读取已签收勘误、校验引用依据与材料版本；
3. 已发答复快照不可变、未更改附件保持原版本、禁止版本混搭；
4. 原窗口再次提交答复（补答）与按申请号跨窗口核对。
"""
from __future__ import annotations

import os
import tempfile

_tmp = tempfile.NamedTemporaryFile(suffix=".sqlite3", delete=False)
_tmp.close()
os.environ["WORKBENCH_DB"] = _tmp.name

from app.services import SERVICES  # noqa: E402

archive_svc = SERVICES["hydrology_archive"]
public_svc = SERVICES["public_service"]

failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    status = "PASS" if ok else "FAIL"
    print(f"[{status}] {name}" + (f" -> {detail}" if detail and not ok else ""))
    if not ok:
        failures.append(name)


CORRIGENDUM = {
    "申请号": "GZ-2025-FLOW-009",
    "更正表号": "LZ-2025-07",
    "原单位": "L/s",
    "更正单位": "m³/s",
    "勘误范围": "仅限梧州站2025流量整编表单位刊误，表内数值与原始数值附件不变",
    "勘误说明": "整编表流量单位误刊，按 SL247-2012 办理单位更正",
    "引用依据": [{"依据编号": "YJ-GE-001", "依据内容": "梧州站流量测验原始记载簿第3册及单位换算复核单"}],
    "附件清单": [
        {"附件名称": "梧州站2025流量整编表", "是否更正": True, "原版本号": "V1.0", "新版本号": "V1.1"},
        {"附件名称": "梧州站2025流量原始数值表", "是否更正": False, "版本号": "V1.0"},
    ],
}

# ---------- 1. 资料整编：归档后勘误 ----------
entry, msg = archive_svc.submit_corrigendum(3, dict(CORRIGENDUM))
check("非已归档档案不能勘误", entry is None, msg)

bad = dict(CORRIGENDUM)
bad["引用依据"] = []
entry, msg = archive_svc.submit_corrigendum(9, bad)
check("缺少完整引用依据被拒绝", entry is None, msg)

bad = dict(CORRIGENDUM)
bad["附件清单"] = []
entry, msg = archive_svc.submit_corrigendum(9, bad)
check("缺少附件清单被拒绝", entry is None, msg)

bad = dict(CORRIGENDUM)
bad["附件清单"] = [
    {"附件名称": "梧州站2025流量整编表", "是否更正": True, "原版本号": "V1.0", "新版本号": "V1.0"},
    {"附件名称": "梧州站2025流量原始数值表", "是否更正": False, "版本号": "V1.0"},
]
entry, msg = archive_svc.submit_corrigendum(9, bad)
check("更正附件新旧版本相同被拒绝", entry is None, msg)

bad = dict(CORRIGENDUM)
bad["附件清单"] = [
    {"附件名称": "梧州站2025流量原始数值表", "是否更正": False, "版本号": "V1.0"},
]
entry, msg = archive_svc.submit_corrigendum(9, bad)
check("没有任何更正附件被拒绝", entry is None, msg)

bad = dict(CORRIGENDUM)
bad["更正单位"] = "L/s"
entry, msg = archive_svc.submit_corrigendum(9, bad)
check("新旧单位一致被拒绝", entry is None, msg)

entry, msg = archive_svc.submit_corrigendum(9, dict(CORRIGENDUM))
check("已归档档案提交勘误成功", entry is not None, msg)
corr_no = entry["勘误记录"][-1]["勘误编号"]
check("勘误初始状态为待签收", entry["勘误记录"][-1]["状态"] == "待签收")

entry, msg = archive_svc.submit_corrigendum(9, dict(CORRIGENDUM))
check("同一申请号同一表号重复勘误被拒绝", entry is None, msg)

# ---------- 2. 未签收前，公众窗口不能更正 ----------
entry, msg = public_svc.submit_reply_correction(9, {"整编档案ID": 9})
check("勘误未签收时窗口更正被拒绝", entry is None, msg)

entry, msg = archive_svc.acknowledge_corrigendum(9, corr_no, "周档案", "2026-12-01")
check("档案窗口签收勘误成功", entry is not None and entry["勘误记录"][-1]["状态"] == "已签收", msg)

entry, msg = archive_svc.acknowledge_corrigendum(9, corr_no, "周档案", "2026-12-01")
check("勘误不能重复签收", entry is None, msg)

# ---------- 3. 公众服务在办答复（GZ-2025-FLOW-009） ----------
entry, msg = public_svc.submit_reply_correction(9, {"整编档案ID": 9})
check("在办答复读取已签收勘误成功", entry is not None, msg)
correction = entry["在办更正"]
check("更正读取了勘误范围", correction and "单位刊误" in correction["勘误范围"])
check("更正读取了一套引用依据", correction and len(correction["引用依据"]) == 1)
check("未受影响附件保持 V1.0", correction and any(
    a["附件名称"] == "梧州站2025流量原始数值表" and not a["是否更正"] and a["版本号"] == "V1.0"
    for a in correction["附件清单"]))

entry, msg = public_svc.submit_reply_correction(9, {"整编档案ID": 9})
check("同一勘误不能重复登记更正", entry is None, msg)

entry, msg = public_svc.run_action(9, "提供答复")
check("旧版提供答复动作被拦截并引导", entry is None and "答复办理入口" in msg, msg)

reply_base = {
    "发送回执号": "HZ-202612-009",
    "经办人": "陈服务",
    "发送时间": "2026-12-02",
    "需继续补答": False,
}
entry, msg = public_svc.provide_reply(9, {**reply_base, "引用依据": [], "发出材料": []})
check("无引用依据的答复被拒绝", entry is None, msg)

entry, msg = public_svc.provide_reply(9, {
    **reply_base,
    "引用依据": [
        {"依据编号": "YJ-GE-001", "依据内容": "复核单"},
        {"依据编号": "YJ-EXTRA", "依据内容": "另一套依据"},
    ],
    "发出材料": [{"附件名称": "x", "表号": "t", "单位": "m³/s", "版本号": "V1.1"}],
})
check("一套答复提交两套引用依据被拒绝", entry is None, msg)

entry, msg = public_svc.provide_reply(9, {
    **reply_base,
    "引用依据": [{"依据编号": "YJ-OLD-009", "依据内容": "旧版刊印依据"}],
    "发出材料": [
        {"附件名称": "梧州站2025流量整编表", "表号": "LZ-2025-07", "单位": "m³/s", "版本号": "V1.1"},
    ],
})
check("引用依据与整编确认不一致被拒绝", entry is None, msg)

entry, msg = public_svc.provide_reply(9, {
    **reply_base,
    "引用依据": [{"依据编号": "YJ-GE-001", "依据内容": "梧州站流量测验原始记载簿第3册及单位换算复核单"}],
    "发出材料": [
        {"附件名称": "梧州站2025流量整编表", "表号": "LZ-2025-07", "单位": "L/s", "版本号": "V1.1"},
        {"附件名称": "梧州站2025流量原始数值表", "表号": "LZ-2025-07-S", "单位": "m³/s", "版本号": "V1.0"},
    ],
})
check("更正附件仍用旧单位被拒绝", entry is None, msg)

entry, msg = public_svc.provide_reply(9, {
    **reply_base,
    "引用依据": [{"依据编号": "YJ-GE-001", "依据内容": "梧州站流量测验原始记载簿第3册及单位换算复核单"}],
    "发出材料": [
        {"附件名称": "梧州站2025流量整编表", "表号": "LZ-2025-07", "单位": "m³/s", "版本号": "V1.0"},
        {"附件名称": "梧州站2025流量原始数值表", "表号": "LZ-2025-07-S", "单位": "m³/s", "版本号": "V1.0"},
    ],
})
check("更正附件仍用旧版本号被拒绝", entry is None, msg)

entry, msg = public_svc.provide_reply(9, {
    **reply_base,
    "引用依据": [{"依据编号": "YJ-GE-001", "依据内容": "梧州站流量测验原始记载簿第3册及单位换算复核单"}],
    "发出材料": [
        {"附件名称": "梧州站2025流量整编表", "表号": "LZ-2025-07", "单位": "m³/s", "版本号": "V1.1"},
        {"附件名称": "梧州站2025流量整编表", "表号": "LZ-2025-07", "单位": "m³/s", "版本号": "V1.0"},
    ],
})
check("同一附件两种版本混搭被拒绝", entry is None, msg)

entry, msg = public_svc.provide_reply(9, {
    **reply_base,
    "引用依据": [{"依据编号": "YJ-GE-001", "依据内容": "梧州站流量测验原始记载簿第3册及单位换算复核单"}],
    "发出材料": [
        {"附件名称": "梧州站2025流量整编表", "表号": "LZ-2025-07", "单位": "m³/s", "版本号": "V1.1"},
        {"附件名称": "外来临时计算稿", "表号": "LZ-X", "单位": "m³/s", "版本号": "V0.9"},
        {"附件名称": "梧州站2025流量原始数值表", "表号": "LZ-2025-07-S", "单位": "m³/s", "版本号": "V1.0"},
    ],
})
check("清单外材料随答复发出被拒绝", entry is None, msg)

valid_materials = [
    {"附件名称": "梧州站2025流量整编表", "表号": "LZ-2025-07", "单位": "m³/s", "版本号": "V1.1"},
    {"附件名称": "梧州站2025流量原始数值表", "表号": "LZ-2025-07-S", "单位": "m³/s", "版本号": "V1.0"},
]
entry, msg = public_svc.provide_reply(9, {
    **reply_base,
    "引用依据": [{"依据编号": "YJ-GE-001", "依据内容": "梧州站流量测验原始记载簿第3册及单位换算复核单"}],
    "发出材料": valid_materials,
})
check("合规答复发出成功", entry is not None and entry["status"] == "已办结", msg)
snapshot = entry["已发答复"][-1]
check("发送回执保留表号单位", snapshot["表号"] == "LZ-2025-07" and snapshot["单位"] == "m³/s"
      and snapshot["发送回执号"] == "HZ-202612-009")
check("发出件中更正版与未更改附件版本各自独立",
      snapshot["发出材料"][0]["版本号"] == "V1.1" and snapshot["发出材料"][1]["版本号"] == "V1.0")
check("在办更正已清空", entry["在办更正"] is None)

entry, msg = public_svc.submit_reply_correction(9, {"整编档案ID": 9})
check("办结后不能再走在办更正", entry is None, msg)

# 已发快照不可变：再次尝试同回执号被拒
entry, msg = public_svc.provide_reply(10, {
    "发送回执号": "HZ-202510-010",
    "经办人": "陈服务",
    "发送时间": "2026-12-03",
    "引用依据": [{"依据编号": "YJ-GE-001", "依据内容": "复核单"}],
    "发出材料": valid_materials,
})
check("重复发送回执号被拒绝", entry is None, msg)

# ---------- 4. 原窗口再次提交答复请求（GZ-2025-FLOW-010，需跟进补答） ----------
entry = public_svc.get_entry(10)
first_snapshot = entry["已发答复"][0]
check("首版答复保留旧单位与旧回执", first_snapshot["单位"] == "L/s"
      and first_snapshot["发送回执号"] == "HZ-202510-010")

entry, msg = public_svc.submit_reply_correction(10, {"整编档案ID": 9})
check("需跟进窗口重新提交更正成功", entry is not None, msg)

entry, msg = public_svc.provide_reply(10, {
    "发送回执号": "HZ-202612-010",
    "经办人": "陈服务",
    "发送时间": "2026-12-03",
    "需继续补答": False,
    "引用依据": [{"依据编号": "YJ-GE-001", "依据内容": "梧州站流量测验原始记载簿第3册及单位换算复核单"}],
    "发出材料": valid_materials,
})
check("补答发出并办结", entry is not None and entry["status"] == "已办结", msg)
entry = public_svc.get_entry(10)
check("两次发送记录并存且首版内容未被改写",
      len(entry["已发答复"]) == 2
      and entry["已发答复"][0]["单位"] == "L/s"
      and entry["已发答复"][1]["单位"] == "m³/s"
      and entry["已发答复"][1]["依据勘误编号"] == corr_no)

# ---------- 5. 按原申请号跨窗口核对 ----------
review = public_svc.review_by_application_no("GZ-2025-FLOW-009")
check("按申请号核对到记录与档案", review["found"] and review["整编档案"]["id"] == 9)
check("核对视图含已发答复与勘误记录",
      len(review["已发答复"]) == 1 and len(review["勘误记录"]) == 1
      and review["勘误记录"][0]["状态"] == "已签收")
sent_names = {m["附件名称"]: m["版本号"] for m in review["已发答复"][0]["发出材料"]}
corr = review["勘误记录"][0]
check("整编表与未更改附件可分别找到且版本不混搭",
      sent_names["梧州站2025流量整编表"] == "V1.1"
      and sent_names["梧州站2025流量原始数值表"] == "V1.0"
      and any(a["是否更正"] for a in corr["附件清单"])
      and any(not a["是否更正"] for a in corr["附件清单"]))

review = public_svc.review_by_application_no("NOT-EXISTS")
check("未知申请号返回未找到", not review["found"])

print()
if failures:
    print(f"{len(failures)} 项失败：{failures}")
    raise SystemExit(1)
print("全部场景通过")
