def handoff(workflows: list[dict]) -> dict:
    ready = []
    hold = []
    for workflow in workflows:
        current = workflow["current"]
        if current["state"] == "released":
            ready.append({"asset": workflow["asset"], "approval": current["closing_event"]})
        else:
            hold.append({
                "asset": workflow["asset"], "status": current["state"],
                "reason": current["reason"] or ("awaiting_wash" if current["state"] == "idle" else current["state"]),
                "deadline_ms": current["deadline"],
            })
    return {"ready": ready, "hold": hold}
