"""月底清理的脱敏规则。

过期批次不再保留原始扫码：事件编号（code）与扫码时间（at_ms）及其派生时刻
（gap_ms、deadline、deadline_ms、closing_event、approval）一律移除。
每台话筒当时是否合格、为何扣留仍可核对：asset、stage、position、cycle、
state、action、reason 以及事件计数、核验参数（policy、cutoff_ms）保留。
"""


def redact_payload(payload: dict) -> dict:
    """清空批次原始扫码事件，仅保留核验参数。"""
    return {
        "events": [],
        "policy": payload["policy"],
        "cutoff_ms": payload["cutoff_ms"],
    }


def redact_evidence(evidence: dict) -> dict:
    """移除结论中的扫码编号与时间，保留每台话筒的判定与扣留原因。"""
    return {
        "cutoff_ms": evidence["cutoff_ms"],
        "considered_events": evidence["considered_events"],
        "after_cutoff_events": evidence["after_cutoff_events"],
        "workflows": [_redact_workflow(workflow) for workflow in evidence["workflows"]],
        "handoff": _redact_handoff(evidence["handoff"]),
    }


def _redact_workflow(workflow: dict) -> dict:
    return {
        "asset": workflow["asset"],
        "current": _redact_cycle(workflow["current"]),
        "cycles": [_redact_cycle(cycle) for cycle in workflow["cycles"]],
        "events": [_redact_action(action) for action in workflow["events"]],
    }


def _redact_cycle(cycle: dict) -> dict:
    return {
        "asset": cycle["asset"],
        "number": cycle["number"],
        "state": cycle["state"],
        "reason": cycle["reason"],
    }


def _redact_action(action: dict) -> dict:
    return {
        "stage": action["stage"],
        "position": action["position"],
        "cycle": action["cycle"],
        "state": action["state"],
        "action": action["action"],
    }


def _redact_handoff(handoff: dict) -> dict:
    return {
        "ready": [{"asset": item["asset"]} for item in handoff["ready"]],
        "hold": [
            {"asset": item["asset"], "status": item["status"], "reason": item["reason"]}
            for item in handoff["hold"]
        ],
    }
