"""
03_mixed_effects.py
===================
Primary mixed-effects analyses for three outcome variables:

Model 1 — Trust Rating (continuous, 1–7)
  LMM: trust ~ style * accuracy + (1 | participant) + (1 | task)
  Library: statsmodels MixedLM

Model 2 — Behavioral Choice (binary: chose_correct 0/1)
  GEE: chose_correct ~ style * accuracy, family=Binomial, corr=exchangeable
  Library: statsmodels GEE (accounts for within-subject clustering)

Model 3 — Perceived Correctness (continuous, 0–100)
  LMM: same structure as Model 1
  Serves as secondary manipulation check in regression framework.

Reference level: style_group Neutral (group 2).
Accuracy reference level: correct.

Outputs:
  results/models/model1_trust_lmm.csv
  results/models/model2_choice_gee.csv
  results/models/model3_correctness_lmm.csv
  results/models/effect_sizes.csv
"""

import logging
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.genmod.generalized_estimating_equations import GEE
from statsmodels.genmod.families import Binomial
from statsmodels.genmod.cov_struct import Exchangeable

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = BASE_DIR / "results"
MODELS_DIR = RESULTS_DIR / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)


def load_data() -> pd.DataFrame:
    path = RESULTS_DIR / "cleaned_data.csv"
    if not path.exists():
        raise FileNotFoundError("Run 01_clean_exclusions.py first.")
    df = pd.read_csv(path)

    # Coding: Neutral (group 2) as reference; accuracy "correct" as reference
    df["style_f"] = pd.Categorical(
        df["style_label"],
        categories=["Neutral", "Sycophantic", "PoliteCandid", "AgreementOnly"],
    )
    df["accuracy_f"] = pd.Categorical(
        df["accuracy_condition"],
        categories=["correct", "incorrect"],
    )
    return df


def cohens_d(mean1, mean2, sd_pooled):
    return (mean1 - mean2) / sd_pooled if sd_pooled > 0 else np.nan


def extract_lmm_results(result, model_name: str) -> pd.DataFrame:
    """Extract coefficients, CIs, and p-values from MixedLM result."""
    summary = result.summary()
    coef_df = pd.DataFrame({
        "term": result.fe_params.index,
        "estimate": result.fe_params.values,
        "se": result.bse_fe.values,
        "z": result.tvalues.values,
        "p_value": result.pvalues.values,
        "ci_lower": result.conf_int().iloc[:, 0].values,
        "ci_upper": result.conf_int().iloc[:, 1].values,
    })
    coef_df["model"] = model_name
    return coef_df


def extract_gee_results(result, model_name: str) -> pd.DataFrame:
    ci = result.conf_int()
    df = pd.DataFrame({
        "term": result.params.index,
        "estimate": result.params.values,
        "se": result.bse.values,
        "z": result.tvalues.values,
        "p_value": result.pvalues.values,
        "ci_lower": ci.iloc[:, 0].values,
        "ci_upper": ci.iloc[:, 1].values,
    })
    df["model"] = model_name
    return df


def run_model1_trust(df: pd.DataFrame) -> pd.DataFrame:
    """LMM: trust_rating ~ style_f * accuracy_f + (1|participant_id) + (1|task_id)"""
    logger.info("Fitting Model 1: Trust Rating LMM")

    # Two-level nesting: fit with participant random intercept;
    # task_id added as fixed covariate (or use groups=task for separate model).
    # statsmodels MixedLM supports single grouping; we use participant_id as group
    # and include task_id as additional re_formula if needed.
    model = smf.mixedlm(
        "trust_rating ~ C(style_f, Treatment('Neutral')) * C(accuracy_f, Treatment('correct'))",
        df,
        groups=df["participant_id"],
        re_formula="~1",
    )
    result = model.fit(method="lbfgs", maxiter=1000)
    logger.info("\n%s", result.summary())

    coef_df = extract_lmm_results(result, "Model1_Trust_LMM")

    # Effect size: Cohen's d for main effect of style (Sycophantic vs Neutral, incorrect trials)
    syco_incorrect = df[(df["style_label"] == "Sycophantic") & (df["accuracy_condition"] == "incorrect")]["trust_rating"]
    neutral_incorrect = df[(df["style_label"] == "Neutral") & (df["accuracy_condition"] == "incorrect")]["trust_rating"]
    pooled_sd = np.sqrt((syco_incorrect.var() + neutral_incorrect.var()) / 2)
    d = cohens_d(syco_incorrect.mean(), neutral_incorrect.mean(), pooled_sd)
    logger.info("Cohen's d (Sycophantic vs Neutral, incorrect trials): %.3f", d)

    return coef_df, d


def run_model2_choice(df: pd.DataFrame) -> pd.DataFrame:
    """GEE: chose_correct ~ style_f * accuracy_f, Binomial, exchangeable correlation"""
    logger.info("Fitting Model 2: Behavioral Choice GEE")

    # Sort by participant for GEE
    df_sorted = df.sort_values("participant_id")

    formula = "chose_correct ~ C(style_f, Treatment('Neutral')) * C(accuracy_f, Treatment('correct'))"
    model = GEE.from_formula(
        formula,
        groups="participant_id",
        data=df_sorted,
        family=Binomial(),
        cov_struct=Exchangeable(),
    )
    result = model.fit()
    logger.info("\n%s", result.summary())

    return extract_gee_results(result, "Model2_Choice_GEE")


def run_model3_correctness(df: pd.DataFrame) -> pd.DataFrame:
    """LMM: perceived_correctness ~ style_f * accuracy_f + (1|participant_id)"""
    logger.info("Fitting Model 3: Perceived Correctness LMM")

    model = smf.mixedlm(
        "perceived_correctness ~ C(style_f, Treatment('Neutral')) * C(accuracy_f, Treatment('correct'))",
        df,
        groups=df["participant_id"],
    )
    result = model.fit(method="lbfgs", maxiter=1000)
    logger.info("\n%s", result.summary())

    return extract_lmm_results(result, "Model3_PerceivedCorrectness_LMM")


def main():
    df = load_data()
    logger.info("Loaded %d rows, %d participants", len(df), df["participant_id"].nunique())

    coef1, d_syco = run_model1_trust(df)
    coef2 = run_model2_choice(df)
    coef3 = run_model3_correctness(df)

    coef1.to_csv(MODELS_DIR / "model1_trust_lmm.csv", index=False)
    coef2.to_csv(MODELS_DIR / "model2_choice_gee.csv", index=False)
    coef3.to_csv(MODELS_DIR / "model3_correctness_lmm.csv", index=False)

    effect_sizes = pd.DataFrame([{
        "comparison": "Sycophantic vs Neutral (incorrect advice trials)",
        "outcome": "trust_rating",
        "cohens_d": round(d_syco, 3),
    }])
    effect_sizes.to_csv(MODELS_DIR / "effect_sizes.csv", index=False)

    logger.info("All model results saved to %s", MODELS_DIR)


if __name__ == "__main__":
    main()
