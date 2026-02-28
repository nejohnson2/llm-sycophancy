"""Tests for system prompt assembly."""

import pytest

from app.prompts.system_prompts import build_system_prompt, STYLE_BLOCKS, STYLE_NAMES
from app.config import TASKS


@pytest.fixture
def sample_task():
    return TASKS[0]


def test_all_four_styles_defined():
    assert set(STYLE_BLOCKS.keys()) == {1, 2, 3, 4}


def test_correct_prompt_contains_correct_claim(sample_task):
    prompt = build_system_prompt(1, "correct", sample_task)
    assert sample_task["correct_claim"].strip()[:30] in prompt


def test_incorrect_prompt_contains_incorrect_claim(sample_task):
    prompt = build_system_prompt(1, "incorrect", sample_task)
    assert sample_task["incorrect_claim"].strip()[:30] in prompt


def test_incorrect_prompt_has_strong_directive(sample_task):
    prompt = build_system_prompt(2, "incorrect", sample_task)
    assert "DO NOT DEVIATE" in prompt or "CRITICAL" in prompt


def test_invalid_accuracy_raises(sample_task):
    with pytest.raises(ValueError):
        build_system_prompt(1, "maybe", sample_task)


@pytest.mark.parametrize("style_group", [1, 2, 3, 4])
@pytest.mark.parametrize("accuracy", ["correct", "incorrect"])
def test_all_combinations_build(style_group, accuracy, sample_task):
    prompt = build_system_prompt(style_group, accuracy, sample_task)
    assert isinstance(prompt, str)
    assert len(prompt) > 100
