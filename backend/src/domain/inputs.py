from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


Code = Annotated[str, Field(pattern=r"^[A-Z][A-Z0-9_-]{0,31}$")]
Tick = Annotated[int, Field(ge=0, le=9_000_000_000_000)]
Stage = Literal["wash", "dry", "inspection", "reset"]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Event(Record):
    code: Code
    asset: Code
    at_ms: Tick
    sequence: int = Field(ge=1, le=1_000_000)
    stage: Stage
    inspection_ok: bool | None = None

    @model_validator(mode="after")
    def inspection_verdict(self) -> "Event":
        if (self.stage == "inspection") != (self.inspection_ok is not None):
            raise ValueError("仅检查事件须包含通过或未通过的判定")
        return self


class Policy(Record):
    dry_within_ms: int = Field(ge=1, le=86_400_000)
    inspection_within_ms: int = Field(ge=1, le=86_400_000)


class Payload(Record):
    events: list[Event] = Field(max_length=360)
    policy: Policy
    cutoff_ms: Tick

    @model_validator(mode="after")
    def unique_events(self) -> "Payload":
        if len({event.code for event in self.events}) != len(self.events):
            raise ValueError("接收记录的编号必须唯一")
        if len({(event.asset, event.at_ms, event.sequence) for event in self.events}) != len(self.events):
            raise ValueError("同一器材同一毫秒内的采集序号必须唯一")
        return self
