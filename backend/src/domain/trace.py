from dataclasses import asdict
from itertools import groupby

from .automaton import Cycle
from .inputs import Policy


def reconstruct(events: list[dict], policy: Policy, cutoff_ms: int) -> list[dict]:
    workflows = []
    for asset, selected in groupby(events, key=lambda event: event["asset"]):
        cycles = []
        actions = []
        active = Cycle(asset, 0)
        for event in selected:
            if event["cycle"] != active.number:
                active.supersede(event)
                if active.number:
                    cycles.append(asdict(active))
                active = Cycle(asset, event["cycle"])
            action = active.apply(event, policy)
            previous = event["previous_at_ms"]
            actions.append({
                "event": event["code"], "stage": event["stage"], "position": event["position"],
                "cycle": event["cycle"], "state": active.state, "action": action,
                "at_ms": event["at_ms"],
                "gap_ms": None if previous is None else event["at_ms"] - previous,
            })
        active.expire(cutoff_ms)
        if active.number:
            cycles.append(asdict(active))
        workflows.append({"asset": asset, "current": asdict(active), "cycles": cycles, "events": actions})
    return workflows
