from calendar import monthrange
from datetime import UTC, datetime
from time import monotonic

from src.config import CLEANUP_TICK_SECONDS, CLEANUP_WINDOW_DAYS
from src.constants import SYSTEM_ACTOR
from src.repositories.cleanup import close_expired, count_closing, purge_next


def month_start_ms(moment: datetime) -> int:
    start = moment.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return int(start.timestamp() * 1000)


def window_open(moment: datetime) -> bool:
    """清理窗口在每月最后 CLEANUP_WINDOW_DAYS 天起开启（UTC）。"""
    last_day = monthrange(moment.year, moment.month)[1]
    return moment.day > last_day - CLEANUP_WINDOW_DAYS


def run_pass(expired_before_ms: int | None, actor: str) -> dict:
    """执行一轮清理：过期批次停接新核验，已排空的批次完成扫码脱敏。"""
    before = expired_before_ms
    if before is None:
        before = month_start_ms(datetime.now(UTC))
    closed = close_expired(before, actor)
    purged = []
    while True:
        batch_id = purge_next(actor)
        if batch_id is None:
            break
        purged.append(batch_id)
    return {
        "expired_before_ms": before,
        "closed": closed,
        "purged": purged,
        "awaiting_drain": count_closing(),
    }


_last_tick = 0.0


def cleanup_tick() -> bool:
    """worker 周期入口：窗口内关闭过期批次；任何时刻都推进中断或未完的清理。"""
    global _last_tick
    now = monotonic()
    if now - _last_tick < CLEANUP_TICK_SECONDS:
        return False
    _last_tick = now
    if window_open(datetime.now(UTC)):
        run_pass(None, SYSTEM_ACTOR)
        return True
    purged = False
    while purge_next(SYSTEM_ACTOR):
        purged = True
    return purged
