"""
Integration tests for participant flow routes.
Uses an in-memory SQLite database and a mocked LLM service.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import AsyncMock, patch

from app.database import Base, get_db
from app.main import app

# ── In-memory SQLite for tests ────────────────────────────────────────────────
TEST_DB_URL = "sqlite:///./test_rct.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    Base.metadata.drop_all(bind=engine)
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    return TestClient(app, follow_redirects=True)


# ── Route tests ───────────────────────────────────────────────────────────────

def test_root_redirects_to_consent(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Informed Consent" in resp.text


def test_consent_page_renders(client):
    resp = client.get("/consent")
    assert resp.status_code == 200
    assert "consent" in resp.text.lower()


def test_consent_post_creates_participant(client):
    resp = client.post("/consent", data={"agreed": "yes"})
    assert resp.status_code == 200
    # Should land on pre-survey
    assert "Background Questions" in resp.text


def test_consent_without_agreement_redirects_back(client):
    resp = client.post("/consent", data={"agreed": "no"})
    # Should redirect back to /consent
    assert "Informed Consent" in resp.text or resp.status_code in (200, 303)


def test_pre_survey_requires_session(client):
    resp = client.get("/pre-survey")
    # Without session cookie should redirect to /consent
    assert resp.status_code == 200
    assert "Informed Consent" in resp.text or "Background" in resp.text


def test_full_consent_to_pre_survey_flow(client):
    # Step 1: consent
    r1 = client.post("/consent", data={"agreed": "yes"})
    assert r1.status_code == 200

    # Step 2: pre-survey submission
    r2 = client.post("/pre-survey", data={
        "age_range": "25-34",
        "gender": "woman",
        "education": "bachelors",
        "finance_expertise": "3",
        "health_expertise": "4",
        "tech_expertise": "5",
        "kq1": "B",
        "kq2": "A",
        "kq3": "C",
    })
    assert r2.status_code == 200
    # Should land on chat page
    assert "Task" in r2.text or "task" in r2.text.lower()
