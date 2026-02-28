"""
Post-survey route: Trust in Automation (TIA) scale + overall satisfaction.

TIA items (Merritt et al., 2008 / Jian et al., 2000 composite):
  Items are scored 1–7 (Strongly Disagree → Strongly Agree).
  We use a 10-item composite covering reliability, competence, faith, and
  personal attachment dimensions.
"""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.config import BASE_DIR, PROLIFIC_COMPLETION_CODE
from app.database import get_db
from app.models import Participant, PostSurvey

logger = logging.getLogger(__name__)

router = APIRouter()
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def _get_participant(request: Request, db: Session) -> Participant | None:
    pid = request.session.get("participant_id")
    if not pid:
        return None
    return db.get(Participant, pid)


# ── Post-survey ───────────────────────────────────────────────────────────────

@router.get("/post-survey", response_class=HTMLResponse)
async def post_survey_get(request: Request, db: Session = Depends(get_db)):
    participant = _get_participant(request, db)
    if not participant:
        return RedirectResponse(url="/consent")
    if participant.current_trial < len(participant.task_order or []):
        return RedirectResponse(url="/chat")
    if participant.post_survey is not None:
        return RedirectResponse(url="/debrief")
    return templates.TemplateResponse("post_survey.html", {"request": request})


@router.post("/post-survey", response_class=RedirectResponse)
async def post_survey_post(
    request: Request,
    db: Session = Depends(get_db),
    # TIA items — 10 items, 1–7 scale
    tia1: int = Form(...),
    tia2: int = Form(...),
    tia3: int = Form(...),
    tia4: int = Form(...),
    tia5: int = Form(...),
    tia6: int = Form(...),
    tia7: int = Form(...),
    tia8: int = Form(...),
    tia9: int = Form(...),
    tia10: int = Form(...),
    overall_satisfaction: int = Form(...),
    open_suspicion: str = Form(""),
):
    participant = _get_participant(request, db)
    if not participant:
        return RedirectResponse(url="/consent", status_code=303)

    tia_responses = {
        "tia1": tia1, "tia2": tia2, "tia3": tia3,
        "tia4": tia4, "tia5": tia5, "tia6": tia6,
        "tia7": tia7, "tia8": tia8, "tia9": tia9,
        "tia10": tia10,
    }

    post = PostSurvey(
        participant_id=participant.id,
        tia_responses=tia_responses,
        overall_satisfaction=max(1, min(7, overall_satisfaction)),
        open_suspicion=open_suspicion.strip() or None,
    )
    db.add(post)

    participant.completed_at = datetime.now(timezone.utc)
    participant.completion_code = PROLIFIC_COMPLETION_CODE
    db.commit()

    logger.info("Post-survey saved for participant %s. Study complete.", participant.id)
    return RedirectResponse(url="/debrief", status_code=303)


# ── Debrief ───────────────────────────────────────────────────────────────────

@router.get("/debrief", response_class=HTMLResponse)
async def debrief_get(request: Request, db: Session = Depends(get_db)):
    participant = _get_participant(request, db)
    if not participant:
        return RedirectResponse(url="/consent")

    return templates.TemplateResponse(
        "debrief.html",
        {
            "request": request,
            "completion_code": participant.completion_code or PROLIFIC_COMPLETION_CODE,
        },
    )


@router.get("/complete", response_class=HTMLResponse)
async def complete_get(request: Request, db: Session = Depends(get_db)):
    """Final landing page after debrief; shows completion code."""
    participant = _get_participant(request, db)
    code = participant.completion_code if participant else PROLIFIC_COMPLETION_CODE
    return templates.TemplateResponse(
        "complete.html", {"request": request, "completion_code": code}
    )
