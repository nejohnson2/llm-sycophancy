"""
Task service: assembles the system prompt for a given participant's current trial
and provides helper functions for task progress tracking.
"""

import logging

from app.models import Participant
from app.prompts.system_prompts import build_system_prompt
from app.services.randomization import get_current_accuracy, get_current_task

logger = logging.getLogger(__name__)


def get_trial_context(participant: Participant) -> dict | None:
    """
    Return all context needed to render the chat screen for the current trial.

    Returns None if participant has completed all tasks.

    Returns dict with keys:
        task: task dict from tasks.yaml
        accuracy_condition: "correct" | "incorrect"
        system_prompt: assembled system prompt string
        trial_number: 1-based trial number
        total_trials: total tasks per participant
    """
    task = get_current_task(participant)
    if task is None:
        return None

    accuracy = get_current_accuracy(participant)
    if accuracy is None:
        logger.error("No accuracy condition found for participant %s", participant.id)
        return None

    system_prompt = build_system_prompt(
        style_group=participant.style_group,
        accuracy_condition=accuracy,
        task=task,
    )

    return {
        "task": task,
        "accuracy_condition": accuracy,
        "system_prompt": system_prompt,
        "trial_number": participant.current_trial + 1,
        "total_trials": len(participant.task_order),
    }
