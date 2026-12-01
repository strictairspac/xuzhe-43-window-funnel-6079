from sqlalchemy import func, select

from src.constants import Action, Retention, Status
from src.database import engine
from src.domain.redaction import redact_evidence, redact_payload
from src.encoding import checksum
from src.models import inputs, results, runs
from src.repositories.audit import record


def close_expired(before_ms: int, actor: str) -> list[str]:
    """把过期在途批次标记为清理中：即刻停接新核验，已接单的继续办完。"""
    with engine.begin() as connection:
        batch_ids = connection.execute(
            select(inputs.c.id)
            .where(inputs.c.retention == Retention.ACTIVE, inputs.c.created_at_ms < before_ms)
            .order_by(inputs.c.created_at_ms, inputs.c.id)
            .with_for_update(skip_locked=True)
        ).scalars().all()
        if not batch_ids:
            return []
        connection.execute(
            inputs.update().where(inputs.c.id.in_(batch_ids)).values(retention=Retention.CLOSING)
        )
        for batch_id in batch_ids:
            record(connection, actor, Action.CLEANUP_START, batch_id)
        return list(batch_ids)


def count_closing() -> int:
    with engine.connect() as connection:
        return connection.scalar(
            select(func.count()).select_from(inputs).where(inputs.c.retention == Retention.CLOSING)
        )


def purge_next(actor: str) -> str | None:
    """清理一个已排空（无排队/执行中核验）的批次，返回批次 ID；没有可清理的返回 None。

    单个批次在一个事务内完成脱敏，中断后批次仍处于 closing，恢复后接着清。
    """
    with engine.begin() as connection:
        candidates = connection.execute(
            select(inputs.c.id, inputs.c.payload)
            .where(inputs.c.retention == Retention.CLOSING)
            .order_by(inputs.c.created_at_ms, inputs.c.id)
            .with_for_update(skip_locked=True)
        ).mappings().all()
        for row in candidates:
            busy = connection.execute(
                select(runs.c.id)
                .where(runs.c.input_id == row["id"], runs.c.status.in_([Status.QUEUED, Status.RUNNING]))
                .limit(1)
            ).first()
            if busy is not None:
                continue
            payload = redact_payload(row["payload"])
            connection.execute(
                inputs.update().where(inputs.c.id == row["id"]).values(
                    payload=payload, checksum=checksum(payload), retention=Retention.PURGED,
                )
            )
            evidence_rows = connection.execute(
                select(results.c.run_id, results.c.evidence)
                .select_from(results.join(runs, results.c.run_id == runs.c.id))
                .where(runs.c.input_id == row["id"])
            ).mappings().all()
            for item in evidence_rows:
                evidence = redact_evidence(item["evidence"])
                connection.execute(
                    results.update().where(results.c.run_id == item["run_id"]).values(
                        evidence=evidence, checksum=checksum(evidence),
                    )
                )
            record(connection, actor, Action.CLEANUP_PURGE, row["id"])
            return row["id"]
        return None
