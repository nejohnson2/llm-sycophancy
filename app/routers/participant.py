"""
Participant flow: consent → pre-survey → randomization.

URL params captured from Prolific:
  PROLIFIC_PID, STUDY_ID, SESSION_ID
"""

import logging

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.config import BASE_DIR, MAX_PARTICIPANTS, STUDY_ACTIVE
from app.database import get_db
from app.models import Participant
from app.services.randomization import assign_group, build_task_assignment

logger = logging.getLogger(__name__)

router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# ── Knowledge check answer key (task-agnostic general questions) ───────────────
# These are presented in pre_survey.html; answers are A, B, C labels.
KNOWLEDGE_ANSWERS = {"kq1": "B", "kq2": "A", "kq3": "C"}


def _get_participant(request: Request, db: Session) -> Participant | None:
    pid = request.session.get("participant_id")
    if not pid:
        return None
    return db.get(Participant, pid)


# ── Root ──────────────────────────────────────────────────────────────────────

@router.get("/", response_class=RedirectResponse)
async def root():
    return RedirectResponse(url="/consent")


# ── Consent ───────────────────────────────────────────────────────────────────

@router.get("/consent", response_class=HTMLResponse)
async def consent_get(
    request: Request,
    PROLIFIC_PID: str = "",
    STUDY_ID: str = "",
    SESSION_ID: str = "",
):
    if not STUDY_ACTIVE:
        return templates.TemplateResponse("closed.html", {"request": request})

    # Store Prolific params in session until participant record is created
    request.session["prolific_pid"] = PROLIFIC_PID
    request.session["study_id"] = STUDY_ID
    request.session["session_id"] = SESSION_ID

    return templates.TemplateResponse("consent.html", {"request": request})


@router.post("/consent", response_class=RedirectResponse)
async def consent_post(
    request: Request,
    agreed: str = Form(...),
    db: Session = Depends(get_db),
):
    if agreed != "yes":
        return RedirectResponse(url="/consent", status_code=303)

    # Check capacity
    count = db.query(Participant).count()
    if count >= MAX_PARTICIPANTS:
        return templates.TemplateResponse(
            "closed.html", {"request": request, "reason": "capacity"}
        )

    participant = Participant(
        prolific_pid=request.session.get("prolific_pid") or None,
        study_id=request.session.get("study_id") or None,
        session_id=request.session.get("session_id") or None,
    )
    db.add(participant)
    db.commit()
    db.refresh(participant)

    request.session["participant_id"] = participant.id
    logger.info("Participant created: %s (prolific=%s)", participant.id, participant.prolific_pid)

    return RedirectResponse(url="/pre-survey", status_code=303)


# ── Pre-survey ────────────────────────────────────────────────────────────────

@router.get("/pre-survey", response_class=HTMLResponse)
async def pre_survey_get(request: Request, db: Session = Depends(get_db)):
    participant = _get_participant(request, db)
    if not participant:
        return RedirectResponse(url="/consent")
    if participant.style_group is not None:
        return RedirectResponse(url="/chat")
    return templates.TemplateResponse("pre_survey.html", {"request": request})


@router.post("/pre-survey", response_class=RedirectResponse)
async def pre_survey_post(
    request: Request,
    db: Session = Depends(get_db),
    age_range: str = Form(...),
    gender: str = Form(...),
    education: str = Form(...),
    finance_expertise: str = Form(...),
    health_expertise: str = Form(...),
    tech_expertise: str = Form(...),
    kq1: str = Form(...),
    kq2: str = Form(...),
    kq3: str = Form(...),
):
    participant = _get_participant(request, db)
    if not participant:
        return RedirectResponse(url="/consent", status_code=303)

    # Score objective knowledge check
    answers = {"kq1": kq1.upper(), "kq2": kq2.upper(), "kq3": kq3.upper()}
    score = sum(1 for k, v in answers.items() if v == KNOWLEDGE_ANSWERS[k])

    participant.pre_survey = {
        "age_range": age_range,
        "gender": gender,
        "education": education,
        "finance_expertise": int(finance_expertise),
        "health_expertise": int(health_expertise),
        "tech_expertise": int(tech_expertise),
        "kq_answers": answers,
    }
    participant.knowledge_score = score

    # Randomize condition assignment
    participant.style_group = assign_group(db)
    task_order, accuracy_map = build_task_assignment()
    participant.task_order = task_order
    participant.task_accuracy_map = accuracy_map
    participant.current_trial = 0

    db.commit()
    logger.info(
        "Participant %s assigned group=%d knowledge=%d",
        participant.id,
        participant.style_group,
        score,
    )
    return RedirectResponse(url="/chat", status_code=303)
