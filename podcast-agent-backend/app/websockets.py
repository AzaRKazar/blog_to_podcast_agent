"""
WebSocket connection manager.

A WebSocket connection is tied to one browser tab watching one job.
This class tracks "which open sockets care about job X" so that when
the pipeline updates job X's status, we know exactly which socket(s)
to push that update to.

Important: this state lives only in memory, per-process. If the backend
restarts, all open connections drop — but that's fine, because the
*durable* source of truth is the database (see models.py / routers/jobs.py),
not this manager. The frontend can always fall back to polling
GET /jobs/{id} if the socket disconnects.
"""

from fastapi import WebSocket

from app.models import Job


def job_to_ws_message(job:Job)->dict:
    audio_url = f"/audio/{job.audio_filename}" if job.audio_filename else None
    return {
        "job_id": job.id,
        "status": job.status,
        "voice_id": job.voice_id,
        "summary_text": job.summary_text,
        "audio_url": audio_url,
        "error_message": job.error_message,
    }
    

class ConnectionManager:
    def __init__(self):
        # Maps job_id -> list of active WebSocket connections watching it
        self._connections: dict[str, list[WebSocket]] = {}

    async def connect(self, job_id: str, websocket: WebSocket):
        await websocket.accept()
        self._connections.setdefault(job_id, []).append(websocket)

    def disconnect(self, job_id: str, websocket: WebSocket):
        if job_id in self._connections:
            if websocket in self._connections[job_id]:
                self._connections[job_id].remove(websocket)
            if not self._connections[job_id]:
                del self._connections[job_id]

    async def broadcast(self, job_id: str, message: dict):
        """Push a JSON message to every socket currently watching this job."""
        for websocket in self._connections.get(job_id, []):
            try:
                await websocket.send_json(message)
            except Exception:
                # Connection may have dropped between checks; ignore and
                # let the next disconnect cycle clean it up.
                pass


# Single shared instance used across the app
manager = ConnectionManager()
