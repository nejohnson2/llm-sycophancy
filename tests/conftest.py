"""
Shared test configuration.
Sets required environment variables before any app module is imported.
"""

import os

# These must be set before importing app modules
os.environ.setdefault("LLM_PROVIDER", "anthropic")
os.environ.setdefault("LLM_MODEL", "claude-sonnet-4-6")
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_rct.db")
os.environ.setdefault("SECRET_KEY", "test-secret-key-not-for-production")
os.environ.setdefault("ADMIN_PASSWORD", "test-admin")
os.environ.setdefault("PROLIFIC_COMPLETION_CODE", "TESTCODE")
os.environ.setdefault("ANTHROPIC_API_KEY", "test-key-not-real")
