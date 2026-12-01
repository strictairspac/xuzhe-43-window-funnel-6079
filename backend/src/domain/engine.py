from sqlalchemy import Engine

from .catalog import install
from .handoff import handoff
from .inputs import Payload
from .trace import reconstruct
from .windows import timeline


def compute(payload: Payload, db: Engine) -> dict:
    with db.begin() as connection:
        install(connection, payload.events)
        events, after_cutoff = timeline(connection, payload.cutoff_ms)
    workflows = reconstruct(events, payload.policy, payload.cutoff_ms)
    return {
        "cutoff_ms": payload.cutoff_ms, "considered_events": len(events),
        "after_cutoff_events": after_cutoff, "workflows": workflows,
        "handoff": handoff(workflows),
    }
