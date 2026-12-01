from sqlalchemy import text
from sqlalchemy.engine import Connection

from .inputs import Event


DDL = """
CREATE TEMPORARY TABLE mic_events (
    code varchar(32) PRIMARY KEY, asset varchar(32) NOT NULL, at_ms bigint NOT NULL,
    sequence integer NOT NULL, stage varchar(15) NOT NULL, inspection_ok boolean,
    UNIQUE (asset, at_ms, sequence),
    CHECK (stage IN ('wash', 'dry', 'inspection', 'reset')),
    CHECK ((stage = 'inspection') = (inspection_ok IS NOT NULL))
) ON COMMIT DROP
"""


def install(connection: Connection, events: list[Event]) -> None:
    connection.execute(text(DDL))
    if events:
        connection.execute(text("""
           INSERT INTO mic_events VALUES (:code, :asset, :at_ms, :sequence, :stage, :inspection_ok)
        """), [event.model_dump() for event in events])
