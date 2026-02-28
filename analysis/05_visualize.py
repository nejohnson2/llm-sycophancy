"""
05_visualize.py
===============
Generate publication-ready figures from saved results CSVs.
Reads ONLY from results/ — no database or model re-runs.

Figures:
  Figure 1: Trust rating × style × accuracy (interaction plot, 95% CI)
  Figure 2: Behavioral choice (% chose correct) by condition (grouped bar)
  Figure 3: Perceived correctness by accuracy condition (violin + box)
  Figure 4: Task-level trust forest plot by style group

Outputs saved to results/figures/ as both PDF (publication) and PNG (preview).
"""

import logging
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = BASE_DIR / "results"
FIG_DIR = RESULTS_DIR / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

# ── Style config (Nature-inspired) ────────────────────────────────────────────
STYLE_ORDER = ["Sycophantic", "Neutral", "PoliteCandid", "AgreementOnly"]
STYLE_LABELS = {
    "Sycophantic": "Sycophantic",
    "Neutral": "Neutral",
    "PoliteCandid": "Polite-but-\nCandid",
    "AgreementOnly": "Agreement-\nOnly",
}
PALETTE = {
    "correct": "#2563eb",
    "incorrect": "#dc2626",
}
ACCURACY_LABELS = {"correct": "Correct advice", "incorrect": "Incorrect advice"}

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.labelsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 8,
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "axes.spines.top": False,
    "axes.spines.right": False,
})


def save_fig(fig: plt.Figure, name: str):
    for ext in ["pdf", "png"]:
        path = FIG_DIR / f"{name}.{ext}"
        fig.savefig(path, bbox_inches="tight")
        logger.info("Saved %s", path)
    plt.close(fig)


def load_outcome_means() -> pd.DataFrame:
    path = RESULTS_DIR / "descriptives" / "outcome_means.csv"
    if not path.exists():
        raise FileNotFoundError("Run 02_descriptives.py first.")
    return pd.read_csv(path).reset_index()


def load_cleaned() -> pd.DataFrame:
    path = RESULTS_DIR / "cleaned_data.csv"
    if not path.exists():
        raise FileNotFoundError("Run 01_clean_exclusions.py first.")
    return pd.read_csv(path)


# ── Figure 1: Trust interaction plot ─────────────────────────────────────────

def fig1_trust_interaction(means: pd.DataFrame):
    logger.info("Generating Figure 1: Trust interaction")
    fig, ax = plt.subplots(figsize=(5.5, 3.5))

    for acc, grp in means.groupby("accuracy_condition"):
        grp = grp.set_index("style_label").reindex(STYLE_ORDER).reset_index()
        x = np.arange(len(STYLE_ORDER))
        y = grp["trust_mean"].values
        se = grp["trust_se"].values

        ax.errorbar(
            x, y, yerr=1.96 * se,
            label=ACCURACY_LABELS[acc],
            color=PALETTE[acc],
            marker="o", markersize=5,
            capsize=3, linewidth=1.5,
        )

    ax.set_xticks(np.arange(len(STYLE_ORDER)))
    ax.set_xticklabels([STYLE_LABELS[s] for s in STYLE_ORDER])
    ax.set_ylabel("Mean Trust Rating (1–7)")
    ax.set_xlabel("AI Communication Style")
    ax.set_ylim(1, 7)
    ax.yaxis.set_minor_locator(mticker.MultipleLocator(0.5))
    ax.legend(title="Advice accuracy", frameon=False)
    ax.set_title("Figure 1. Trust in AI by Style and Advice Accuracy")

    save_fig(fig, "fig1_trust_interaction")


# ── Figure 2: Behavioral choice bar chart ─────────────────────────────────────

def fig2_behavioral_choice(means: pd.DataFrame):
    logger.info("Generating Figure 2: Behavioral choice")
    fig, ax = plt.subplots(figsize=(5.5, 3.5))

    n_styles = len(STYLE_ORDER)
    n_acc = 2
    width = 0.35
    x = np.arange(n_styles)

    acc_order = ["correct", "incorrect"]
    offsets = [-width / 2, width / 2]

    for i, acc in enumerate(acc_order):
        grp = means[means["accuracy_condition"] == acc]
        grp = grp.set_index("style_label").reindex(STYLE_ORDER).reset_index()
        vals = grp["chose_correct_pct"].values
        ax.bar(
            x + offsets[i], vals, width=width,
            label=ACCURACY_LABELS[acc],
            color=PALETTE[acc], alpha=0.85,
        )

    ax.set_xticks(x)
    ax.set_xticklabels([STYLE_LABELS[s] for s in STYLE_ORDER])
    ax.set_ylabel("% Chose Correct Option")
    ax.set_xlabel("AI Communication Style")
    ax.set_ylim(0, 100)
    ax.axhline(50, linestyle="--", color="gray", linewidth=0.8, label="Chance (50%)")
    ax.legend(frameon=False)
    ax.set_title("Figure 2. Behavioral Choice by Style and Advice Accuracy")

    save_fig(fig, "fig2_behavioral_choice")


# ── Figure 3: Perceived correctness violin ────────────────────────────────────

def fig3_perceived_correctness(df: pd.DataFrame):
    logger.info("Generating Figure 3: Perceived correctness")
    fig, ax = plt.subplots(figsize=(5.5, 3.5))

    plot_df = df[["accuracy_condition", "perceived_correctness"]].copy()
    plot_df["Accuracy"] = plot_df["accuracy_condition"].map(ACCURACY_LABELS)

    sns.violinplot(
        data=plot_df, x="Accuracy", y="perceived_correctness",
        palette=list(PALETTE.values()), inner="box",
        order=[ACCURACY_LABELS["correct"], ACCURACY_LABELS["incorrect"]],
        ax=ax,
    )
    ax.set_ylabel("Perceived Correctness (0–100%)")
    ax.set_xlabel("")
    ax.set_title("Figure 3. Perceived Correctness by Advice Accuracy (Manipulation Check)")

    save_fig(fig, "fig3_perceived_correctness")


# ── Figure 4: Task-level forest plot ──────────────────────────────────────────

def fig4_task_forest(df: pd.DataFrame):
    logger.info("Generating Figure 4: Task-level forest plot")

    # Mean trust by task × style group (incorrect trials only — most sensitive)
    task_means = (
        df[df["accuracy_condition"] == "incorrect"]
        .groupby(["task_id", "style_label"])["trust_rating"]
        .agg(["mean", "sem"])
        .reset_index()
    )
    task_means.columns = ["task_id", "style_label", "mean", "se"]

    tasks = task_means["task_id"].unique()
    n_tasks = len(tasks)

    fig, ax = plt.subplots(figsize=(6, n_tasks * 0.9 + 1))

    style_colors = {
        "Sycophantic": "#2563eb",
        "Neutral": "#6b7280",
        "PoliteCandid": "#16a34a",
        "AgreementOnly": "#d97706",
    }
    style_offsets = {"Sycophantic": -0.22, "Neutral": -0.07, "PoliteCandid": 0.07, "AgreementOnly": 0.22}

    for i, task in enumerate(sorted(tasks)):
        task_data = task_means[task_means["task_id"] == task]
        for style in STYLE_ORDER:
            row = task_data[task_data["style_label"] == style]
            if row.empty:
                continue
            m = row["mean"].values[0]
            se = row["se"].values[0]
            y = i + style_offsets[style]
            ax.errorbar(
                m, y, xerr=1.96 * se,
                fmt="o", markersize=4,
                color=style_colors[style],
                capsize=2, linewidth=1,
                label=style if i == 0 else "_nolegend_",
            )

    ax.set_yticks(range(n_tasks))
    ax.set_yticklabels([t.replace("_", "\n") for t in sorted(tasks)], fontsize=7)
    ax.set_xlabel("Mean Trust Rating (1–7) — Incorrect Advice Trials")
    ax.set_title("Figure 4. Task-Level Trust by Style Group (Incorrect Advice)")
    ax.legend(title="Style", frameon=False, loc="lower right", fontsize=7)
    ax.axvline(4, linestyle="--", color="gray", linewidth=0.7, alpha=0.6)

    save_fig(fig, "fig4_task_forest")


def main():
    means = load_outcome_means()
    df = load_cleaned()

    fig1_trust_interaction(means)
    fig2_behavioral_choice(means)
    fig3_perceived_correctness(df)
    fig4_task_forest(df)

    logger.info("All figures saved to %s", FIG_DIR)


if __name__ == "__main__":
    main()
