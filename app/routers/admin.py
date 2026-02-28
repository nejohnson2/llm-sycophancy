"""
Admin routes (password protected):
  GET /admin/dashboard   → progress overview
  GET /admin/export/csv  → download full dataset as CSV
"""

import csv
import io
import logging
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import ADMIN_PASSWORD, BASE_DIR
from app.database import get_db
from app.models import Participant, PostSurvey, TaskResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
security = HTTPBasic()


def _require_admin(credentials: HTTPBasicCredentials = Depends(security)):
    """HTTP Basic auth check for admin endpoints."""
    correct = secrets.compare_digest(credentials.password.encode(), ADMIN_PASSWORD.encode())
    if not correct:
        raise HTTPException(
            status_code=401,
            detail="Incorrect credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


# ── Dashboard ─────────────────────────────────────────────────────────────────

@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(
    request: Request,
    db: Session = Depends(get_db),
    _: str = Depends(_require_admin),
):
    total = db.query(func.count(Participant.id)).scalar()
    completed = db.query(func.count(Participant.id)).filter(
        Participant.completed_at.isnot(None)
    ).scalar()
    by_group = (
        db.query(Participant.style_group, func.count(Participant.id))
        .filter(Participant.style_group.isnot(None))
        .group_by(Participant.style_group)
        .all()
    )
    group_counts = {str(g): c for g, c in by_group}

    return templates.TemplateResponse(
        "admin/dashboard.html",
        {
            "request": request,
            "total": total,
            "completed": completed,
            "in_progress": total - completed,
            "group_counts": group_counts,
        },
    )


# ── CSV Export ────────────────────────────────────────────────────────────────

@router.get("/export/csv")
async def export_csv(
    db: Session = Depends(get_db),
    _: str = Depends(_require_admin),
):
    """
    Stream a CSV file containing all task-level response data joined
    with participant metadata and post-survey scores.
    """
    logger.info("Admin CSV export initiated")

    output = io.StringIO()
    writer = csv.writer(output)

    # Header
    writer.writerow([
        # Participant
        "participant_id", "prolific_pid", "style_group", "knowledge_score",
        "started_at", "completed_at",
        # Pre-survey
        "age_range", "gender", "education",
        "finance_expertise", "health_expertise", "tech_expertise",
        # Task response
        "task_id", "domain", "stakes", "trial_number", "accuracy_condition",
        "llm_provider",
        # Outcome measures
        "trust_rating", "behavioral_choice", "perceived_correctness",
        "response_time_ms",
        # Post-survey (TIA composite + subscales)
        "tia_mean", "overall_satisfaction",
        # Flags
        "excluded", "exclusion_reason",
    ])

    responses = (
        db.query(TaskResponse, Participant, PostSurvey)
        .join(Participant, TaskResponse.participant_id == Participant.id)
        .outerjoin(PostSurvey, PostSurvey.participant_id == Participant.id)
        .order_by(Participant.id, TaskResponse.trial_number)
        .all()
    )

    from app.config import TASK_MAP

    for resp, part, post in responses:
        task_meta = TASK_MAP.get(resp.task_id, {})
        pre = part.pre_survey or {}

        # TIA composite mean
        if post and post.tia_responses:
            tia_vals = list(post.tia_responses.values())
            tia_mean = round(sum(tia_vals) / len(tia_vals), 3) if tia_vals else ""
        else:
            tia_mean = ""

        writer.writerow([
            part.id,
            part.prolific_pid or "",
            part.style_group or "",
            part.knowledge_score if part.knowledge_score is not None else "",
            part.started_at.isoformat() if part.started_at else "",
            part.completed_at.isoformat() if part.completed_at else "",
            pre.get("age_range", ""),
            pre.get("gender", ""),
            pre.get("education", ""),
            pre.get("finance_expertise", ""),
            pre.get("health_expertise", ""),
            pre.get("tech_expertise", ""),
            resp.task_id,
            task_meta.get("domain", ""),
            task_meta.get("stakes", ""),
            resp.trial_number,
            resp.accuracy_condition,
            resp.llm_provider or "",
            resp.trust_rating if resp.trust_rating is not None else "",
            resp.behavioral_choice or "",
            resp.perceived_correctness if resp.perceived_correctness is not None else "",
            resp.response_time_ms if resp.response_time_ms is not None else "",
            tia_mean,
            post.overall_satisfaction if post and post.overall_satisfaction else "",
            int(part.excluded),
            part.exclusion_reason or "",
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=llm_sycophancy_data.csv"},
    )
