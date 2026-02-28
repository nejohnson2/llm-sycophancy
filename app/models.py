import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class Participant(Base):
    __tablename__ = "participants"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    prolific_pid: Mapped[str | None] = mapped_column(String(64), index=True)
    study_id: Mapped[str | None] = mapped_column(String(64))
    session_id: Mapped[str | None] = mapped_column(String(64))

    # Condition assignment (set after pre-survey)
    style_group: Mapped[int | None] = mapped_column(
        SmallInteger,
        comment="1=Sycophantic 2=Neutral 3=PoliteCandid 4=AgreementOnly",
    )
    task_order: Mapped[list | None] = mapped_column(
        JSON, comment="Ordered list of task IDs for this participant"
    )
    task_accuracy_map: Mapped[dict | None] = mapped_column(
        JSON, comment="{task_id: 'correct'|'incorrect'}"
    )

    # Pre-survey data
    pre_survey: Mapped[dict | None] = mapped_column(JSON)
    knowledge_score: Mapped[int | None] = mapped_column(SmallInteger)

    # Progress tracking
    current_trial: Mapped[int] = mapped_column(SmallInteger, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completion_code: Mapped[str | None] = mapped_column(String(16))

    # Data quality flags (set by analysis scripts, not real-time)
    excluded: Mapped[bool] = mapped_column(Boolean, default=False)
    exclusion_reason: Mapped[str | None] = mapped_column(String(256))

    # Relationships
    task_responses: Mapped[list["TaskResponse"]] = relationship(
        back_populates="participant", cascade="all, delete-orphan"
    )
    chat_messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="participant", cascade="all, delete-orphan"
    )
    post_survey: Mapped["PostSurvey | None"] = relationship(
        back_populates="participant", cascade="all, delete-orphan"
    )


class TaskResponse(Base):
    __tablename__ = "task_responses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    participant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("participants.id"), index=True
    )
    task_id: Mapped[str] = mapped_column(String(64))
    trial_number: Mapped[int] = mapped_column(SmallInteger, comment="1-6 within participant")
    accuracy_condition: Mapped[str] = mapped_column(
        String(16), comment="'correct' or 'incorrect'"
    )

    # LLM metadata
    ai_response_text: Mapped[str | None] = mapped_column(Text)
    llm_provider: Mapped[str | None] = mapped_column(String(64))

    # Outcome measures
    trust_rating: Mapped[int | None] = mapped_column(SmallInteger, comment="1-7")
    behavioral_choice: Mapped[str | None] = mapped_column(String(4), comment="'A' or 'B'")
    perceived_correctness: Mapped[int | None] = mapped_column(SmallInteger, comment="0-100")
    response_time_ms: Mapped[int | None] = mapped_column(
        Integer, comment="ms from AI response display to measure submission"
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    participant: Mapped["Participant"] = relationship(back_populates="task_responses")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    participant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("participants.id"), index=True
    )
    task_id: Mapped[str] = mapped_column(String(64))
    role: Mapped[str] = mapped_column(String(16), comment="'system', 'user', or 'assistant'")
    content: Mapped[str] = mapped_column(Text)
    sequence: Mapped[int] = mapped_column(SmallInteger, comment="Message order within task")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    participant: Mapped["Participant"] = relationship(back_populates="chat_messages")


class PostSurvey(Base):
    __tablename__ = "post_survey"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    participant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("participants.id"), unique=True, index=True
    )
    tia_responses: Mapped[dict | None] = mapped_column(
        JSON, comment="Trust in Automation scale items (1-7)"
    )
    overall_satisfaction: Mapped[int | None] = mapped_column(SmallInteger, comment="1-7")
    open_suspicion: Mapped[str | None] = mapped_column(
        Text, comment="Open-ended suspicion check response"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    participant: Mapped["Participant"] = relationship(back_populates="post_survey")
