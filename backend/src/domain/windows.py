from sqlalchemy import text
from sqlalchemy.engine import Connection


EVENT_WINDOWS = """
SELECT code, asset, at_ms, sequence, stage, inspection_ok,
       row_number() OVER asset_events AS position,
       sum(CASE WHEN stage IN ('wash', 'reset') THEN 1 ELSE 0 END)
         OVER asset_events AS cycle,
       lag(at_ms) OVER asset_events AS previous_at_ms
FROM mic_events
WHERE at_ms <= :cutoff
WINDOW asset_events AS (
  PARTITION BY asset ORDER BY at_ms, sequence ROWS UNBOUNDED PRECEDING
)
ORDER BY asset COLLATE "C", position
"""


def timeline(connection: Connection, cutoff_ms: int) -> tuple[list[dict], int]:
    rows = [dict(row) for row in connection.execute(text(EVENT_WINDOWS), {"cutoff": cutoff_ms}).mappings()]
    late = connection.scalar(text("SELECT count(*) FROM mic_events WHERE at_ms > :cutoff"), {"cutoff": cutoff_ms})
    return rows, late
