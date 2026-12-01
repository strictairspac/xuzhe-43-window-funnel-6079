from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from src.constants import Status
from src.repositories.runs import BatchClosed, enqueue, get_run, list_runs
from src.schemas.jobs import RunCreate
from src.security.access import Actor, actor, can_write
from src.services.evidence import make_export
from src.services.profile import describe


router = APIRouter(prefix="/api/runs", tags=["runs"])


@router.get("", dependencies=[Depends(actor)])
def index(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
    return {"items": list_runs(limit, offset), "limit": limit, "offset": offset}


@router.post("", status_code=202)
def submit(body: RunCreate, current: Actor = Depends(can_write)):
    try:
        row = enqueue(str(body.input_id), current.email)
    except BatchClosed:
        raise HTTPException(409, "Batch is closed for cleanup and no longer accepts new runs")
    if row is None:
        raise HTTPException(404, "Input batch not found")
    return row


def require_run(run_id: UUID):
    row = get_run(str(run_id))
    if row is None:
        raise HTTPException(404, "Run not found")
    return row


@router.get("/{run_id}", dependencies=[Depends(actor)])
def detail(run_id: UUID):
    return require_run(run_id)


@router.get("/{run_id}/export", dependencies=[Depends(actor)])
def export(run_id: UUID):
    run = require_run(run_id)
    if run["status"] != Status.SUCCEEDED:
        raise HTTPException(409, "Evidence is available after successful execution")
    return Response(
        make_export(describe(), run), media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{run_id}.json"'},
    )
