from __future__ import annotations

RULESET_VERSION = "fnol-material-rules-v1.0"

REQUIRED_MATERIALS = [
    {"material_type": "scene_photo", "display_name": "事故现场照片", "rule_id": "RULE-MOTOR-01"},
    {"material_type": "driver_license", "display_name": "驾驶证影像", "rule_id": "RULE-MOTOR-02"},
    {"material_type": "accident_certificate", "display_name": "事故证明", "rule_id": "RULE-MOTOR-03"},
]


def _record(material_type: str, record_id: str, excerpt: str, state: str, content_hash: str, system: str = "影像系统") -> dict:
    return {
        "material_type": material_type,
        "source_system": system,
        "record_id": record_id,
        "excerpt": excerpt,
        "received_at": "2026-11-20T10:00:00+08:00",
        "verification_state": state,
        "content_hash": content_hash,
    }


CASES = {
    "FNOL-2026-001": {
        "case_id": "FNOL-2026-001",
        "title": "合成案件 A · 补件后仍被追问",
        "claimant_alias": "客户 A（合成）",
        "incident_type": "车辆剐蹭",
        "status": "材料核对中",
        "records": [
            _record("scene_photo", "IMG-A-001", "两张车辆剐蹭现场照片，案件号匹配。", "verified", "sha-a-1"),
            _record("driver_license", "IMG-A-002", "驾驶证影像已接收并完成清晰度核对。", "verified", "sha-a-2"),
            _record("supplement_note", "NOTE-A-001", "沟通记录称事故证明已补传，但影像系统未找到对应记录。", "received", "sha-a-3", "沟通记录"),
        ],
    },
    "FNOL-2026-002": {
        "case_id": "FNOL-2026-002",
        "title": "合成案件 B · 多版本与状态歧义",
        "claimant_alias": "客户 B（合成）",
        "incident_type": "车辆碰撞",
        "status": "等待人工复核",
        "records": [
            _record("scene_photo", "IMG-B-001", "现场照片版本 1，包含车辆全景。", "verified", "sha-b-1a"),
            _record("scene_photo", "IMG-B-002", "现场照片版本 2，仅包含局部细节，来源未确认。", "received", "sha-b-1b"),
            _record("driver_license", "IMG-B-003", "驾驶证影像已核对。", "verified", "sha-b-2"),
            _record("accident_certificate", "IMG-B-004", "事故证明已接收，尚未由经办人核对。", "received", "sha-b-3"),
        ],
    },
    "FNOL-2026-003": {
        "case_id": "FNOL-2026-003",
        "title": "合成案件 C · 材料齐备待交接",
        "claimant_alias": "客户 C（合成）",
        "incident_type": "车辆剐蹭",
        "status": "待人工交接",
        "records": [
            _record("scene_photo", "IMG-C-001", "现场照片齐全，案件号匹配。", "verified", "sha-c-1"),
            _record("driver_license", "IMG-C-002", "驾驶证影像已核对。", "verified", "sha-c-2"),
            _record("accident_certificate", "IMG-C-003", "事故证明已接收并核对。", "verified", "sha-c-3"),
        ],
    },
}
