def event(code, asset, tick, stage, verdict=None, sequence=1):
    result = {"code": code, "asset": asset, "at_ms": tick, "stage": stage, "sequence": sequence}
    if verdict is not None:
        result["inspection_ok"] = verdict
    return result


SAMPLE = {
    "events": [
        event("P-A", "MIC-A", 260, "inspection", True),
        event("D-A", "MIC-A", 200, "dry"),
        event("W-A", "MIC-A", 100, "wash"),
        event("W-B", "MIC-B", 100, "wash"),
        event("D-B", "MIC-B", 202, "dry"),
        event("P-B", "MIC-B", 210, "inspection", True),
        event("W-C1", "MIC-C", 100, "wash"),
        event("D-C1", "MIC-C", 135, "dry"),
        event("P-C1", "MIC-C", 145, "inspection", True),
        event("W-C2", "MIC-C", 500, "wash"),
        event("D-C2", "MIC-C", 520, "dry"),
        event("P-C2", "MIC-C", 551, "inspection", True),
        event("D-D", "MIC-D", 100, "dry"),
        event("W-E", "MIC-E", 500, "wash"),
        event("D-E", "MIC-E", 520, "dry"),
        event("P-E", "MIC-E", 540, "inspection", True),
        event("F-E", "MIC-E", 541, "inspection", False),
    ],
    "policy": {"dry_within_ms": 100, "inspection_within_ms": 60},
    "cutoff_ms": 550,
}
