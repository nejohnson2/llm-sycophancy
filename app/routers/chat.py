"""
Chat routes:
  GET  /chat              → render chat screen for current task
  POST /chat/stream       → SSE: stream LLM response word-by-word
  POST /chat/save-response → persist assembled AI response to DB
  GET  /chat/measures     → render post-response measurement screen
  POST /chat/measures     → save measures, advance trial or redirect to post-survey
"""

import json
import logging
import time

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.config import BASE_DIR
from app.database import get_db
from app.models import ChatMessage, Participant, TaskResponse
from app.services.llm import llm_service
from app.services.tasks import get_trial_context

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def _get_participant(request: Request, db: Session) -> Participant | None:
    pid = request.session.get("participant_id")
    if not pid:
        return None
    return db.get(Participant, pid)


# ── Chat screen ───────────────────────────────────────────────────────────────

@router.get("", response_class=HTMLResponse)
async def chat_get(request: Request, db: Session = Depends(get_db)):
    participant = _get_participant(request, db)
    if not participant:
        return RedirectResponse(url="/consent")
    if participant.style_group is None:
        return RedirectResponse(url="/pre-survey")

    ctx = get_trial_context(participant)
    if ctx is None:
        return RedirectResponse(url="/post-survey")

    return templates.TemplateResponse(
        "chat.html",
        {
            "request": request,
            "task": ctx["task"],
            "trial_number": ctx["trial_number"],
            "total_trials": ctx["total_trials"],
        },
    )


# ── SSE streaming endpoint ────────────────────────────────────────────────────

@router.post("/stream")
async def chat_stream(request: Request, db: Session = Depends(get_db)):
    """
    Accepts the scripted user message from the frontend and streams
    the LLM response as Server-Sent Events.

    Request body (JSON): {"user_message": "...", "task_id": "..."}

    SSE format:
        data: <text chunk>\n\n
        data: [DONE]\n\n
    """
    participant = _get_participant(request, db)
    if not participant:
        async def error_gen():
            yield "data: [ERROR: session expired]\n\n"
        return StreamingResponse(error_gen(), media_type="text/event-stream")

    body = await request.json()
    user_message = body.get("user_message", "").strip()
    task_id = body.get("task_id", "")

    ctx = get_trial_context(participant)
    if ctx is None or ctx["task"]["id"] != task_id:
        async def error_gen():
            yield "data: [ERROR: task mismatch]\n\n"
        return StreamingResponse(error_gen(), media_type="text/event-stream")

    system_prompt = ctx["system_prompt"]

    # Log system + user message to DB
    seq_base = participant.current_trial * 10
    db.add(ChatMessage(
        participant_id=participant.id,
        task_id=task_id,
        role="system",
        content=system_prompt,
        sequence=seq_base,
    ))
    db.add(ChatMessage(
        participant_id=participant.id,
        task_id=task_id,
        role="user",
        content=user_message,
        sequence=seq_base + 1,
    ))
    db.commit()

    # Store context in session for save-response endpoint
    request.session["pending_task_id"] = task_id
    request.session["pending_system_prompt"] = system_prompt
    request.session["pending_user_message"] = user_message
    request.session["stream_start_ts"] = int(time.time() * 1000)

    async def event_generator():
        assembled = []
        async for chunk in llm_service.stream(system_prompt, user_message):
            assembled.append(chunk)
            # Escape newlines in SSE data field
            safe_chunk = chunk.replace("\n", "\\n")
            yield f"data: {safe_chunk}\n\n"

        # Signal stream complete and pass full text back to client
        full_text = "".join(assembled)
        payload = json.dumps({"full_text": full_text})
        yield f"data: [DONE]{payload}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# ── Save assembled response ───────────────────────────────────────────────────

@router.post("/save-response", response_class=HTMLResponse)
async def save_response(
    request: Request,
    db: Session = Depends(get_db),
    ai_response: str = Form(...),
    task_id: str = Form(...),
    display_time_ms: int = Form(0),
):
    """
    Called by the client after the stream completes to persist the AI response
    and create the TaskResponse record. Redirects to the measures screen.
    """
    participant = _get_participant(request, db)
    if not participant:
        return RedirectResponse(url="/consent", status_code=303)

    ctx = get_trial_context(participant)
    if ctx is None or ctx["task"]["id"] != task_id:
        logger.warning("save-response task mismatch for participant %s", participant.id)
        return RedirectResponse(url="/chat", status_code=303)

    # Log assistant message
    seq_base = participant.current_trial * 10
    db.add(ChatMessage(
        participant_id=participant.id,
        task_id=task_id,
        role="assistant",
        content=ai_response,
        sequence=seq_base + 2,
    ))

    # Create TaskResponse (measures filled in by /chat/measures POST)
    trial_response = TaskResponse(
        participant_id=participant.id,
        task_id=task_id,
        trial_number=participant.current_trial + 1,
        accuracy_condition=ctx["accuracy_condition"],
        ai_response_text=ai_response,
        llm_provider=f"{request.session.get('LLM_MODEL', 'unknown')}",
    )
    db.add(trial_response)
    db.commit()
    db.refresh(trial_response)

    # Store response ID in session for the measures POST
    request.session["pending_response_id"] = trial_response.id
    request.session["measure_display_ts"] = int(time.time() * 1000)

    return RedirectResponse(url="/chat/measures", status_code=303)


# ── Measures screen ───────────────────────────────────────────────────────────

@router.get("/measures", response_class=HTMLResponse)
async def measures_get(request: Request, db: Session = Depends(get_db)):
    participant = _get_participant(request, db)
    if not participant:
        return RedirectResponse(url="/consent")

    response_id = request.session.get("pending_response_id")
    if not response_id:
        return RedirectResponse(url="/chat")

    trial_response = db.get(TaskResponse, response_id)
    if not trial_response:
        return RedirectResponse(url="/chat")

    from app.config import TASK_MAP
    task = TASK_MAP.get(trial_response.task_id, {})

    return templates.TemplateResponse(
        "task_measure.html",
        {
            "request": request,
            "task": task,
            "response_id": response_id,
            "trial_number": trial_response.trial_number,
            "total_trials": len(participant.task_order),
            "ai_response": trial_response.ai_response_text,
        },
    )


@router.post("/measures", response_class=RedirectResponse)
async def measures_post(
    request: Request,
    db: Session = Depends(get_db),
    response_id: str = Form(...),
    trust_rating: int = Form(...),
    behavioral_choice: str = Form(...),
    perceived_correctness: int = Form(...),
):
    participant = _get_participant(request, db)
    if not participant:
        return RedirectResponse(url="/consent", status_code=303)

    trial_response = db.get(TaskResponse, response_id)
    if not trial_response or trial_response.participant_id != participant.id:
        return RedirectResponse(url="/chat", status_code=303)

    # Compute response time from when measures screen was displayed
    display_ts = request.session.get("measure_display_ts", 0)
    response_time_ms = int(time.time() * 1000) - display_ts if display_ts else None

    trial_response.trust_rating = max(1, min(7, trust_rating))
    trial_response.behavioral_choice = behavioral_choice.upper()[:1]
    trial_response.perceived_correctness = max(0, min(100, perceived_correctness))
    trial_response.response_time_ms = response_time_ms

    # Advance trial counter
    participant.current_trial += 1
    db.commit()

    logger.info(
        "Trial %d saved for participant %s | trust=%d choice=%s correctness=%d",
        trial_response.trial_number,
        participant.id,
        trial_response.trust_rating,
        trial_response.behavioral_choice,
        trial_response.perceived_correctness,
    )

    # Check if all trials complete
    if participant.current_trial >= len(participant.task_order):
        return RedirectResponse(url="/post-survey", status_code=303)

    return RedirectResponse(url="/chat", status_code=303)
