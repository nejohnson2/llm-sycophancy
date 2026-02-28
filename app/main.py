"""
FastAPI application entry point.
Registers routers and configures middleware.
"""

import logging
import logging.config

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.config import BASE_DIR, SECRET_KEY
from app.routers import admin, chat, participant, survey

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="LLM Sycophancy RCT",
    docs_url=None,  # disable OpenAPI docs in production
    redoc_url=None,
)

app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    session_cookie="rct_session",
    max_age=7200,  # 2 hours; more than enough for one study session
    https_only=False,  # set True on Heroku (handled by Heroku's TLS termination)
)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(participant.router)
app.include_router(chat.router)
app.include_router(survey.router)
app.include_router(admin.router)

logger.info("LLM Sycophancy RCT app started.")
