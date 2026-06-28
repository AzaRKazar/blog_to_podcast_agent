"""
Pipeline orchestration: scrape -> summarize -> generate audio.

This is the async background function that POST /jobs kicks off. At each
step it does two things:
  1. Updates the Job row in the database (durable source of truth)
  2. Pushes a status message over the WebSocket (live notification)

If anything fails, we catch it, record the error on the job, and notify
the socket — we never want a job to silently disappear in "pending" state.
"""

import os
import traceback

from app.database import SessionLocal
from app.models import Job, JobStatus
from app.websockets import manager, job_to_ws_message
from app.config import settings


async def _update_status(db, job: Job, status: JobStatus, **fields):
    """Persist a status change and push it to any listening WebSocket."""
    job.status = status
    for key, value in fields.items():
        setattr(job, key, value)
    db.commit()
    db.refresh(job)

    await manager.broadcast(job.id, job_to_ws_message(job))


async def run_pipeline(job_id: str):
    db = SessionLocal()
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if job is None:
            return  # shouldn't happen, but don't crash the background task

        # --- Step 1: Scrape ---
        await _update_status(db, job, JobStatus.SCRAPING)
        blog_text = await _scrape_blog(job.url)

        # --- Step 2: Summarize (local Ollama) ---
        await _update_status(db, job, JobStatus.SUMMARIZING)
        summary = await _summarize(blog_text)

        # --- Step 3: Generate audio (ElevenLabs) ---
        await _update_status(db, job, JobStatus.GENERATING_AUDIO, summary_text=summary)
        audio_filename = await _generate_audio(job.id, summary, job.voice_id)

        # --- Done ---
        await _update_status(db, job, JobStatus.DONE, audio_filename=audio_filename)

    except Exception as e:
        error_text = f"{e}\n{traceback.format_exc()}"
        if job is not None:
            await _update_status(db, job, JobStatus.FAILED, error_message=str(e))
        print(error_text)  # also goes to server logs for debugging
    finally:
        db.close()


# --- Individual step implementations ---
# These are intentionally separated from run_pipeline so each one can be
# tested / replaced independently (e.g. swapping Firecrawl for another
# scraper later doesn't touch the orchestration logic above).

async def _scrape_blog(url: str) -> str:
    from firecrawl import FirecrawlApp

    app = FirecrawlApp(api_key=settings.firecrawl_api_key)
    result = app.scrape_url(url, params={"formats": ["markdown"]})
    content = result.get("markdown") if isinstance(result, dict) else getattr(result, "markdown", None)

    if not content:
        raise ValueError("Firecrawl returned no content for this URL")
    return content


async def _summarize(blog_text: str) -> str:
    import ollama

    client = ollama.Client(host=settings.ollama_host)
    prompt = (
        "Summarize the following blog post into an engaging, conversational "
        "podcast script. Keep it under 2000 characters.\n\n"
        f"BLOG CONTENT:\n{blog_text}"
    )
    response = client.chat(
        model=settings.ollama_model,
        messages=[{"role": "user", "content": prompt}],
    )
    summary = response["message"]["content"].strip()

    if not summary:
        raise ValueError("Ollama returned an empty summary")
    return summary[:2000]


async def _generate_audio(job_id: str, summary_text: str, voice_id: str) -> str:
    from elevenlabs.client import ElevenLabs

    client = ElevenLabs(api_key=settings.eleven_labs_api_key)
    audio_stream = client.text_to_speech.convert(
        text=summary_text,
        voice_id=voice_id,
        model_id=settings.elevenlabs_model_id,
    )

    os.makedirs("audio_generations", exist_ok=True)
    filename = f"{job_id}.mp3"
    filepath = os.path.join("audio_generations", filename)

    with open(filepath, "wb") as f:
        for chunk in audio_stream:
            f.write(chunk)

    return filename
