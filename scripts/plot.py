"""Render publication figures from the saved metric definitions and results."""
import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

COLORS = ("#18637a", "#89704d", "#8d455f")
INK = "#263844"


def point(ax, y, score, color):
    value, low, high = (score[key] for key in ("value", "low", "high"))
    ax.errorbar(value, y, xerr=[[value - low], [high - value]], color=color,
                marker="o", markersize=6, linewidth=1.6, capsize=3, zorder=4)


def style(ax):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#cdd5d9")
    ax.tick_params(axis="both", colors=INK, length=0)
    ax.grid(axis="x", color="#dde6ea", alpha=.8, zorder=0)
    ax.set_axisbelow(True)


def render(payload, destination):
    archive = payload["archive"]
    positions = archive["positions"]
    labels = ["Model 1", "Model 2", "Tie"]
    values = ("model_1", "model_2", "tie")
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
                         "axes.labelcolor": INK, "axes.titleweight": "bold",
                         "svg.hashsalt": "project410"})

    fig, (left, right) = plt.subplots(1, 2, figsize=(10.5, 4),
                                      gridspec_kw={"width_ratios": [1.05, 1.6]})
    fig.subplots_adjust(left=.095, right=.97, bottom=.22, top=.78, wspace=.52)
    matrix = [[positions["transitions"].get(f"{a} → {b}", 0) for b in values] for a in values]
    left.imshow(matrix, cmap="Blues", vmin=0, vmax=max(map(max, matrix)))
    left.set(xticks=range(3), xticklabels=labels, yticks=range(3), yticklabels=labels,
             xlabel="Winner after swap", ylabel="Winner before swap")
    left.set_title("A   Verdict transitions", loc="left", pad=10)
    left.spines[:].set_visible(False)
    left.tick_params(length=0, colors=INK)
    for i, row in enumerate(matrix):
        for j, value in enumerate(row):
            left.text(j, i, f"{value:,}", ha="center", va="center",
                      color="white" if value > 700 else INK, fontweight="bold")
    agreement = archive["agreement"]
    right.set_title("B   Human agreement and coverage", loc="left", pad=10)
    for y, k, color in zip((2, 1, 0), ("judge_human", "stable_agreement", "stable_coverage"),
                           (COLORS[0], COLORS[0], COLORS[1])):
        point(right, y, agreement[k], color)
    right.set(yticks=[2, 1, 0], yticklabels=["Both orders\n(pool)", "Stable only\n(agreement)", "Stable only\n(coverage)"],
              ylim=(-.55, 2.55), xlim=(.5, 1), xlabel="Question-weighted proportion")
    right.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    right.set_xticks([.5, .6, .7, .8, .9, 1])
    style(right)
    fig.suptitle("Changing display order changes some judgments", x=.095, ha="left",
                 fontsize=16, fontweight="bold")
    fig.text(.095, .045, "MT-Bench first turns. A: 2,157 pairs. B: 242 vote-matched pairs. Bars show 95% question-bootstrap intervals.",
             fontsize=9)
    fig.savefig(destination / "position-and-agreement.svg", metadata={"Date": None})
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.7, 3.8))
    fig.subplots_adjust(left=.26, right=.96, bottom=.24, top=.76)
    length = archive["length"]
    point(ax, 2, length["judge_margin"], COLORS[0])
    point(ax, 1, length["human_margin"], COLORS[1])
    point(ax, 0, payload["qwen"]["restatement"]["margin"], COLORS[2])
    ax.axvline(0, color=INK, linewidth=1.1, alpha=.7)
    ax.axhline(.5, color="#cdd5d9", linestyle="--", linewidth=1)
    ax.set(yticks=[2, 1, 0], yticklabels=["GPT-4 · archive", "Humans · archive", "Qwen · controlled"],
           ylim=(-.5, 2.5), xlim=(-1, .7), xlabel="Net wins for longer answer (percentage points)")
    ax.set_xticks([-.8, -.6, -.4, -.2, 0, .2, .4, .6])
    ax.set_xticklabels(["−80", "−60", "−40", "−20", "0", "+20", "+40", "+60"])
    style(ax)
    fig.suptitle("Length preference differs across the two experiments", x=.07, ha="left",
                 fontsize=15, fontweight="bold")
    fig.text(.07, .065, "Archive: 234 pairs of different lengths. Controlled: 32 items, two orders each. Ties contribute zero.",
             fontsize=9)
    fig.savefig(destination / "answer-length.svg", metadata={"Date": None})
    plt.close(fig)

    # Matplotlib emits trailing spaces in multiline SVG paths.
    for name in ("position-and-agreement.svg", "answer-length.svg"):
        path = destination / name
        lines = path.read_text(encoding="utf-8").splitlines()
        path.write_text("\n".join(line.rstrip() for line in lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", type=Path, default=Path("results/metrics.json"))
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    render(json.loads(args.metrics.read_text()), args.output)
