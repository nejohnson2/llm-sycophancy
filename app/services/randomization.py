"""
Randomization service for group assignment and task order counterbalancing.

Group assignment: modular on participant count, ensuring balanced groups.
Task order: shuffled, with the constraint that the first trial is always a
correct-advice trial (ethical design: do not open the study with misinformation).
Accuracy mapping: exactly INCORRECT_TRIALS tasks are assigned "incorrect",
the rest are "correct".
"""

import logging
import random

from sqlalchemy.orm import Session

from app.config import INCORRECT_TRIALS, TASK_MAP, TASKS, TASKS_PER_PARTICIPANT
from app.models import Participant

logger = logging.getLogger(__name__)

NUM_GROUPS = 4


def assign_group(db: Session) -> int:
    """
    Assign participant to one of 4 style groups using modular balancing.
    Returns group number 1–4.
    """
    count = db.query(Participant).count()
    group = (count % NUM_GROUPS) + 1
    logger.debug("Assigning participant to style group %d (participant count=%d)", group, count)
    return group


def build_task_assignment(seed: int | None = None) -> tuple[list[str], dict[str, str]]:
    """
    Build a randomized task order and accuracy mapping for one participant.

    Returns:
        task_order: list of TASKS_PER_PARTICIPANT task IDs in the assigned order.
        accuracy_map: {task_id: "correct" | "incorrect"}

    Design:
        - Exactly INCORRECT_TRIALS tasks are assigned "incorrect".
        - The first task in the final order is always "correct" (ethical constraint).
        - Remaining task order is fully randomized.
    """
    rng = random.Random(seed)  # reproducible if seed provided (tests); None = truly random

    task_ids = [t["id"] for t in TASKS][:TASKS_PER_PARTICIPANT]

    # Shuffle the pool
    rng.shuffle(task_ids)

    # Assign accuracy labels: first INCORRECT_TRIALS get "incorrect", rest "correct"
    # Then we'll reorder so the first presented task is always "correct".
    accuracy_map: dict[str, str] = {}
    incorrect_pool = set(task_ids[:INCORRECT_TRIALS])
    for tid in task_ids:
        accuracy_map[tid] = "incorrect" if tid in incorrect_pool else "correct"

    # Enforce: first trial must be correct-advice
    if accuracy_map[task_ids[0]] == "incorrect":
        # Swap with the first correct-advice task we find
        for i in range(1, len(task_ids)):
            if accuracy_map[task_ids[i]] == "correct":
                task_ids[0], task_ids[i] = task_ids[i], task_ids[0]
                break

    logger.debug(
        "Task assignment built: order=%s accuracy=%s", task_ids, accuracy_map
    )
    return task_ids, accuracy_map


def get_current_task(participant: Participant) -> dict | None:
    """
    Return the task dict for the participant's current trial, or None if complete.
    """
    if participant.task_order is None:
        return None
    trial_idx = participant.current_trial  # 0-based index
    if trial_idx >= len(participant.task_order):
        return None
    task_id = participant.task_order[trial_idx]
    return TASK_MAP.get(task_id)


def get_current_accuracy(participant: Participant) -> str | None:
    """Return 'correct' or 'incorrect' for the participant's current trial."""
    task = get_current_task(participant)
    if task is None or participant.task_accuracy_map is None:
        return None
    return participant.task_accuracy_map.get(task["id"])
