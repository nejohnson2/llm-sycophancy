"""
04_mediation.py
===============
Test whether perceived correctness mediates the effect of AI style on trust.

Mediation path:
  style_group (X) → perceived_correctness (M) → trust_rating (Y)

Uses pingouin.mediation_analysis with bootstrapped indirect effects (1000 samples).
Run separately for each pairwise style comparison vs. Neutral.

Outputs:
  results/models/mediation_results.csv
"""

import logging
from pathlib import Path

import pandas as pd
import pingouin as pg

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = BASE_DIR / "results"
MODELS_DIR = RESULTS_DIR / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)

# Comparisons to run
COMPARISONS = [
    ("Sycophantic", 1),
    ("PoliteCandid", 3),
    ("AgreementOnly", 4),
]


def load_data() -> pd.DataFrame:
    path = RESULTS_DIR / "cleaned_data.csv"
    if not path.exists():
        raise FileNotFoundError("Run 01_clean_exclusions.py first.")
    return pd.read_csv(path)


def run_mediation(df: pd.DataFrame, style_label: str, style_code: int) -> pd.DataFrame:
    """
    Compare style_label vs Neutral on incorrect-advice trials only
    (where we expect the strongest style effects on perceived correctness).
    """
    subset = df[
        (df["accuracy_condition"] == "incorrect") &
        (df["style_label"].isin([style_label, "Neutral"]))
    ].copy()

    # Binary X: 1 = target style, 0 = Neutral
    subset["X"] = (subset["style_label"] == style_label).astype(int)

    logger.info(
        "Mediation: %s vs Neutral | n=%d | incorrect trials only",
        style_label, len(subset)
    )

    med = pg.mediation_analysis(
        data=subset,
        x="X",
        m="perceived_correctness",
        y="trust_rating",
        n_boot=1000,
        seed=42,
    )
    med["comparison"] = f"{style_label} vs Neutral"
    med["accuracy_condition"] = "incorrect"
    return med


def main():
    df = load_data()
    logger.info("Loaded %d rows", len(df))

    all_results = []
    for label, code in COMPARISONS:
        result = run_mediation(df, label, code)
        all_results.append(result)
        logger.info("\n%s", result.to_string(index=False))

    combined = pd.concat(all_results, ignore_index=True)
    out_path = MODELS_DIR / "mediation_results.csv"
    combined.to_csv(out_path, index=False)
    logger.info("Mediation results saved to %s", out_path)


if __name__ == "__main__":
    main()
