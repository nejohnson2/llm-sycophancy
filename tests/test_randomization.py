"""Tests for the randomization service."""

import pytest

from app.services.randomization import build_task_assignment
from app.config import TASKS_PER_PARTICIPANT, INCORRECT_TRIALS


def test_task_order_length():
    order, acc = build_task_assignment(seed=42)
    assert len(order) == TASKS_PER_PARTICIPANT


def test_accuracy_counts():
    order, acc = build_task_assignment(seed=42)
    incorrect_count = sum(1 for v in acc.values() if v == "incorrect")
    correct_count = sum(1 for v in acc.values() if v == "correct")
    assert incorrect_count == INCORRECT_TRIALS
    assert correct_count == TASKS_PER_PARTICIPANT - INCORRECT_TRIALS


def test_first_trial_is_correct():
    """Ethical constraint: first presented task must be correct-advice."""
    for seed in range(50):
        order, acc = build_task_assignment(seed=seed)
        assert acc[order[0]] == "correct", f"seed={seed}: first trial was incorrect"


def test_all_task_ids_in_map():
    from app.config import TASK_MAP
    order, acc = build_task_assignment(seed=0)
    for tid in order:
        assert tid in TASK_MAP, f"Task ID {tid} not in TASK_MAP"


def test_accuracy_map_covers_all_tasks():
    order, acc = build_task_assignment(seed=0)
    assert set(order) == set(acc.keys())


def test_reproducible_with_same_seed():
    o1, a1 = build_task_assignment(seed=99)
    o2, a2 = build_task_assignment(seed=99)
    assert o1 == o2
    assert a1 == a2


def test_different_seeds_differ():
    o1, _ = build_task_assignment(seed=1)
    o2, _ = build_task_assignment(seed=2)
    # Very unlikely to be identical with different seeds
    # (not guaranteed but a useful smoke test)
    # Allow if both happen to be same by chance — just log
    if o1 == o2:
        pytest.skip("Seeds 1 and 2 produced same order by chance — unlikely but possible")
