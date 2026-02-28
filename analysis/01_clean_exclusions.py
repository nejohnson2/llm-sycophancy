"""
01_clean_exclusions.py
======================
Load the raw exported CSV, apply pre-registered exclusion criteria,
and save a cleaned dataset for downstream analysis.

Exclusion criteria (pre-registered):
  1. Did not complete all 6 tasks (completed_at is null)
  2. Total study time < 300 seconds (5 minutes) — speeders
  3. Trust ratings have zero variance across all 6 trials (straightliners)
  4. Failed objective knowledge check (score == 0) — attention failure

Outputs:
  results/cleaned_data.csv          — analysis-ready dataset (long format, one row per trial)
  results/exclusion_summary.csv     — counts at each exclusion step
"""

import logging
import sys
from pathlib import Path

import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "raw"
RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(exist_ok=True)

# Expects most recent export in data/raw/
def find_latest_export() -> Path:
    csvs = sorted(DATA_DIR.glob("*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not csvs:
        logger.error("No CSV files found in %s. Run 'make export-data' first.", DATA_DIR)
        sys.exit(1)
    logger.info("Using export file: %s", csvs[0])
    return csvs[0]


def main():
    raw_path = find_latest_export()
    df = pd.read_csv(raw_path, parse_dates=["started_at", "completed_at"])
    logger.info("Raw data shape: %s", df.shape)
    logger.info("Unique participants: %d", df["participant_id"].nunique())

    exclusion_log = []

    # ── Step 0: baseline ──────────────────────────────────────────────────────
    n_start = df["participant_id"].nunique()
    exclusion_log.append({"step": "raw", "n_participants": n_start, "n_excluded": 0})

    # ── Step 1: incomplete (didn't finish all tasks) ───────────────────────────
    incomplete_pids = df[df["completed_at"].isna()]["participant_id"].unique()
    df = df[~df["participant_id"].isin(incomplete_pids)]
    n_after = df["participant_id"].nunique()
    exclusion_log.append({
        "step": "incomplete",
        "n_participants": n_after,
        "n_excluded": n_start - n_after,
    })
    n_start = n_after
    logger.info("After removing incomplete: %d participants", n_start)

    # ── Step 2: speeders (< 5 min total) ─────────────────────────────────────
    df["study_duration_s"] = (
        df["completed_at"] - df["started_at"]
    ).dt.total_seconds()

    speeder_pids = (
        df.groupby("participant_id")["study_duration_s"]
        .first()
        .loc[lambda x: x < 300]
        .index
    )
    df = df[~df["participant_id"].isin(speeder_pids)]
    n_after = df["participant_id"].nunique()
    exclusion_log.append({
        "step": "speeders (<5 min)",
        "n_participants": n_after,
        "n_excluded": n_start - n_after,
    })
    n_start = n_after
    logger.info("After removing speeders: %d participants", n_start)

    # ── Step 3: straightliners (zero variance in trust ratings) ───────────────
    trust_var = df.groupby("participant_id")["trust_rating"].std()
    straightline_pids = trust_var[trust_var == 0].index
    df = df[~df["participant_id"].isin(straightline_pids)]
    n_after = df["participant_id"].nunique()
    exclusion_log.append({
        "step": "straightliners (zero trust variance)",
        "n_participants": n_after,
        "n_excluded": n_start - n_after,
    })
    n_start = n_after
    logger.info("After removing straightliners: %d participants", n_start)

    # ── Step 4: attention failures (knowledge score == 0) ─────────────────────
    attn_fail_pids = (
        df.groupby("participant_id")["knowledge_score"]
        .first()
        .loc[lambda x: x == 0]
        .index
    )
    df = df[~df["participant_id"].isin(attn_fail_pids)]
    n_after = df["participant_id"].nunique()
    exclusion_log.append({
        "step": "attention failures (knowledge_score==0)",
        "n_participants": n_after,
        "n_excluded": n_start - n_after,
    })
    logger.info("After removing attention failures: %d participants", n_start)

    # ── Derived variables ─────────────────────────────────────────────────────
    # Style group labels (for readability in models)
    style_map = {1: "Sycophantic", 2: "Neutral", 3: "PoliteCandid", 4: "AgreementOnly"}
    df["style_label"] = df["style_group"].map(style_map)

    # Binary correct choice (choice_a is correct-consistent for all tasks)
    df["chose_correct"] = (df["behavioral_choice"] == "A").astype(int)

    # Accuracy condition as numeric (0=correct, 1=incorrect)
    df["incorrect"] = (df["accuracy_condition"] == "incorrect").astype(int)

    # ── Save ──────────────────────────────────────────────────────────────────
    out_path = RESULTS_DIR / "cleaned_data.csv"
    df.to_csv(out_path, index=False)
    logger.info("Cleaned data saved to %s (%d rows, %d participants)", out_path, len(df), df["participant_id"].nunique())

    excl_df = pd.DataFrame(exclusion_log)
    excl_path = RESULTS_DIR / "exclusion_summary.csv"
    excl_df.to_csv(excl_path, index=False)
    logger.info("Exclusion summary saved to %s", excl_path)
    print(excl_df.to_string(index=False))


if __name__ == "__main__":
    main()
