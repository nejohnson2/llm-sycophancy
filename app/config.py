import logging
import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
TASKS_CONFIG_PATH = BASE_DIR / "config" / "tasks.yaml"

# ── LLM ───────────────────────────────────────────────────────────────────────
LLM_PROVIDER: str = os.environ["LLM_PROVIDER"]
LLM_MODEL: str = os.environ["LLM_MODEL"]

# ── Database ──────────────────────────────────────────────────────────────────
DATABASE_URL: str = os.environ["DATABASE_URL"]
# Heroku supplies postgres:// but SQLAlchemy 2.x requires postgresql://
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# ── App ───────────────────────────────────────────────────────────────────────
SECRET_KEY: str = os.environ["SECRET_KEY"]
ADMIN_PASSWORD: str = os.environ["ADMIN_PASSWORD"]

# ── Study ─────────────────────────────────────────────────────────────────────
PROLIFIC_COMPLETION_CODE: str = os.getenv("PROLIFIC_COMPLETION_CODE", "XXXXXXXX")
STUDY_ACTIVE: bool = os.getenv("STUDY_ACTIVE", "true").lower() == "true"
MAX_PARTICIPANTS: int = int(os.getenv("MAX_PARTICIPANTS", "2000"))

# Number of tasks per participant
TASKS_PER_PARTICIPANT: int = 6
# Number of incorrect-advice trials per participant (rest are correct)
INCORRECT_TRIALS: int = 3


def load_tasks() -> list[dict]:
    """Load task stimulus config from YAML."""
    with open(TASKS_CONFIG_PATH) as f:
        data = yaml.safe_load(f)
    tasks = data["tasks"]
    logger.info("Loaded %d tasks from config", len(tasks))
    return tasks


# Loaded once at startup
TASKS: list[dict] = load_tasks()
TASK_MAP: dict[str, dict] = {t["id"]: t for t in TASKS}
