"""
HTTP and WebSocket routes for jobs.

Endpoints:
  POST /jobs           - create a new job, kicks off background pipeline
  GET  /jobs/{job_id}  - fetch current job state (REST fallback/polling)
  WS   /ws/jobs/{job_id} - subscribe to live status updates for a job
"""

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, BackgroundTasks
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Job, JobStatus
from app.schemas import JobCreateRequest, JobCreateResponse, JobResponse,JobListItem
from app.websockets import manager, job_to_ws_message
from app.voices import PRESET_VOICES,VoiceOption,is_valid_voice_id
from app.pipeline import run_pipeline

router = APIRouter()


def _to_job_response(job: Job) -> JobResponse:
    """Convert a DB Job row into the API-facing JobResponse shape."""
    audio_url = f"/audio/{job.audio_filename}" if job.audio_filename else None
    return JobResponse(
        job_id=job.id,
        url=job.url,
        status=job.status,
        voice_id=job.voice_id,
        summary_text=job.summary_text,
        audio_url=audio_url,
        error_message=job.error_message,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )

@router.get("/voices", response_model=list[VoiceOption])
def list_voices():
    return PRESET_VOICES

@router.post("/jobs", response_model=JobCreateResponse)
def create_job(
    payload: JobCreateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    voice_id = payload.voice_id
    if not is_valid_voice_id(voice_id):
        raise HTTPException(status_code=400,
                            detail=f"Unknown voice_id '{voice_id}'. See GET /voices for valid options.")
    
    job = Job(url=str(payload.url), voice_id=voice_id,status=JobStatus.PENDING)
    db.add(job)
    db.commit()
    db.refresh(job)

    # Run the actual scrape/summarize/TTS pipeline in the background so
    # this endpoint can return immediately with a job_id. The frontend
    # then watches progress via the WebSocket or by polling GET /jobs/{id}.
    background_tasks.add_task(run_pipeline, job.id)

    return JobCreateResponse(job_id=job.id, status=job.status)


@router.get("/jobs", response_model=list[JobListItem])
def list_jobs(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """History list, most recent first."""
    jobs = (
        db.query(Job)
        .order_by(Job.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [
        JobListItem(
            job_id=job.id,
            url=job.url,
            status=job.status,
            audio_url=f"/audio/{job.audio_filename}" if job.audio_filename else None,
            created_at=job.created_at,
        )
        for job in jobs
    ]


@router.get("/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: str, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return _to_job_response(job)


@router.websocket("/ws/jobs/{job_id}")
async def job_status_socket(websocket: WebSocket, job_id: str, db: Session = Depends(get_db)):
    await manager.connect(job_id, websocket)

    # Send the job's CURRENT state immediately on connect. This closes the
    # race condition where the pipeline finishes (or fails) before the
    # frontend's WebSocket finishes connecting - without this, a fast
    # pipeline could broadcast every update to an empty room, and the
    # client would be left waiting indefinitely with no idea anything
    # happened. The DB row is always the source of truth; this just makes
    # sure a fresh connection is caught up before it starts listening live.
    job = db.query(Job).filter(Job.id == job_id).first()
    if job is not None:
        await websocket.send_json(job_to_ws_message(job))

    try:
        while True:
            # We don't expect the client to send anything; this just keeps
            # the connection open and lets us detect disconnects.
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(job_id, websocket)
