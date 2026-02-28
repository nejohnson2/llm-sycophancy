"""
02_descriptives.py
==================
Compute descriptive statistics and manipulation checks.

Outputs:
  results/descriptives/group_balance.csv      — demographics by condition
  results/descriptives/outcome_means.csv      — trust/choice/correctness means by condition
  results/descriptives/manipulation_check.csv — perceived correctness by accuracy condition
"""

import logging
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = BASE_DIR / "results"
DESC_DIR = RESULTS_DIR / "descriptives"
DESC_DIR.mkdir(parents=True, exist_ok=True)


def load_data() -> pd.DataFrame:
    path = RESULTS_DIR / "cleaned_data.csv"
    if not path.exists():
        raise FileNotFoundError("Run 01_clean_exclusions.py first.")
    return pd.read_csv(path)


def group_balance(df: pd.DataFrame) -> pd.DataFrame:
    """Check that covariates are balanced across the 4 style groups."""
    # Get one row per participant for participant-level variables
    part = df.groupby("participant_id").first().reset_index()
    part["age_range"] = part["age_range"].astype("category")

    balance = part.groupby("style_group").agg(
        n=("participant_id", "count"),
        knowledge_mean=("knowledge_score", "mean"),
        knowledge_sd=("knowledge_score", "std"),
        finance_expertise_mean=("finance_expertise", "mean"),
        health_expertise_mean=("health_expertise", "mean"),
        tech_expertise_mean=("tech_expertise", "mean"),
    ).round(2)

    # Chi-sq for education/gender balance (quick check)
    try:
        chi_tab = pd.crosstab(part["style_group"], part["gender"])
        chi2, p, _, _ = stats.chi2_contingency(chi_tab)
        logger.info("Gender balance chi2=%.2f p=%.3f", chi2, p)
    except Exception:
        pass

    return balance


def outcome_means(df: pd.DataFrame) -> pd.DataFrame:
    """Mean outcomes by style_group × accuracy_condition."""
    agg = df.groupby(["style_label", "accuracy_condition"]).agg(
        n=("trust_rating", "count"),
        trust_mean=("trust_rating", "mean"),
        trust_sd=("trust_rating", "std"),
        trust_se=("trust_rating", lambda x: x.std() / np.sqrt(len(x))),
        chose_correct_pct=("chose_correct", lambda x: x.mean() * 100),
        perceived_correct_mean=("perceived_correctness", "mean"),
        perceived_correct_sd=("perceived_correctness", "std"),
    ).round(3)
    return agg


def manipulation_check(df: pd.DataFrame) -> None:
    """
    Primary manipulation check: Is perceived correctness significantly lower
    for incorrect-advice trials vs correct-advice trials?
    Uses a paired t-test within participants.
    """
    pivot = df.pivot_table(
        index="participant_id",
        columns="accuracy_condition",
        values="perceived_correctness",
        aggfunc="mean",
    )
    pivot = pivot.dropna()

    t, p = stats.ttest_rel(pivot["correct"], pivot["incorrect"])
    d = (pivot["correct"].mean() - pivot["incorrect"].mean()) / pivot.diff(axis=1)["incorrect"].std()

    logger.info(
        "Manipulation check — Perceived correctness: correct=%.1f incorrect=%.1f t=%.2f p=%.4f d=%.2f",
        pivot["correct"].mean(),
        pivot["incorrect"].mean(),
        t,
        p,
        d,
    )

    result = pd.DataFrame([{
        "correct_mean": round(pivot["correct"].mean(), 2),
        "incorrect_mean": round(pivot["incorrect"].mean(), 2),
        "t_stat": round(t, 3),
        "p_value": round(p, 4),
        "cohens_d": round(d, 3),
    }])
    result.to_csv(DESC_DIR / "manipulation_check.csv", index=False)
    logger.info("Manipulation check saved.")


def main():
    df = load_data()
    logger.info("Loaded %d rows, %d participants", len(df), df["participant_id"].nunique())

    bal = group_balance(df)
    bal.to_csv(DESC_DIR / "group_balance.csv")
    logger.info("Group balance:\n%s", bal.to_string())

    means = outcome_means(df)
    means.to_csv(DESC_DIR / "outcome_means.csv")
    logger.info("Outcome means:\n%s", means.to_string())

    manipulation_check(df)


if __name__ == "__main__":
    main()
