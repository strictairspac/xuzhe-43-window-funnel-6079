from dataclasses import dataclass

from .inputs import Policy


@dataclass
class Cycle:
    asset: str
    number: int
    state: str = "idle"
    deadline: int | None = None
    reason: str | None = None
    closing_event: str | None = None

    def expire(self, at_ms: int) -> None:
        if self.deadline is not None and at_ms > self.deadline:
            self.reason = "dry_timeout" if self.state == "awaiting_dry" else "inspection_timeout"
            self.state = "blocked"
            self.deadline = None

    def apply(self, row: dict, policy: Policy) -> str:
        self.expire(row["at_ms"])
        stage = row["stage"]
        if stage == "wash":
            self.state = "awaiting_dry"
            self.deadline = row["at_ms"] + policy.dry_within_ms
            return "cycle_started"
        if stage == "reset":
            self.state = "blocked"
            self.reason = "reset"
            self.closing_event = row["code"]
            return "reset"
        if stage == "dry" and self.state == "awaiting_dry":
            self.state = "awaiting_inspection"
            self.deadline = row["at_ms"] + policy.inspection_within_ms
            return "dry_confirmed"
        if stage == "inspection" and self.state == "awaiting_inspection":
            self.deadline = None
            self.closing_event = row["code"]
            self.state = "released" if row["inspection_ok"] else "blocked"
            self.reason = None if row["inspection_ok"] else "inspection_failed"
            return "inspection_passed" if row["inspection_ok"] else "inspection_failed"
        if stage == "inspection" and self.state == "released" and not row["inspection_ok"]:
            self.state = "blocked"
            self.reason = "inspection_failed"
            self.closing_event = row["code"]
            return "release_revoked"
        return "ignored_out_of_order"

    def supersede(self, row: dict) -> None:
        self.expire(row["at_ms"])
        if self.state.startswith("awaiting"):
            self.state = "superseded"
            self.reason = "cycle_restarted" if row["stage"] == "wash" else "reset"
            self.deadline = None
