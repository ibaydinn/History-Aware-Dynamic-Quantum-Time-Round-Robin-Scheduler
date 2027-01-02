#!/usr/bin/env python3
"""Draw Figures 5.3, 5.4, and 5.5 of the thesis (Groups 1 and 2)."""
import json

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

from theme import BAND, BEST, DATA, GRID, INK, MUTED, STYLES, apply_thesis_theme, save_figure, style_axis

ALPHAS = (0.05, 0.1, 0.3, 0.5, 0.7, 0.9, 1.0)
SELECTED_ALPHA = 0.3
FACTORS = (0, 0.001, 0.005, 0.01, 0.025, 0.05, 0.1)
SELECTED_FACTOR = 0.01


def largest_differences(results, metrics):
    """Largest difference (%) between each alpha and the best alpha over the four scenarios (k = 0)."""
    scenarios = ("jitter10", "jitter20", "jitter30", "slow_drift")
    gaps = {}
    for key in metrics:
        best = {s: min(results[s][str(a)][key] for a in ALPHAS) for s in scenarios}
        gaps[key] = [max(100 * (results[s][str(a)][key] / best[s] - 1) for s in scenarios) for a in ALPHAS]
    return gaps


def plot_alpha_gap(results):
    """Figure 5.3: largest difference of each alpha from the best alpha."""
    panels = [("prediction_mae", "(a) Prediction Error", 44), ("deadline_miss_rate", "(b) Deadline Miss Rate", 18),
              ("average_waiting_time", "(c) Average Waiting Time", 6.2),
              ("mean_relative_tardiness", "(d) Mean Relative Tardiness", 18)]
    gaps = largest_differences(results, [key for key, _, _ in panels])
    color = STYLES[BEST]["color"]
    xs, sel = list(range(len(ALPHAS))), ALPHAS.index(SELECTED_ALPHA)
    fig, axes = plt.subplots(2, 2, figsize=(8.0, 5.3), sharex=True)
    fig.subplots_adjust(left=0.085, right=0.99, top=0.945, bottom=0.105, wspace=0.15, hspace=0.34)
    for ax, (key, title, top) in zip(axes.flat, panels):
        style_axis(ax)
        ax.axvspan(sel - 0.3, sel + 0.3, color=BAND, zorder=1)
        ax.plot(xs, gaps[key], color=color, lw=2.2, marker="o", ms=6.5, mec="white", mew=1.0, zorder=4)
        ax.plot([sel], [gaps[key][sel]], marker="o", ms=10, color=color, mec=INK, mew=1.6, zorder=5, clip_on=False)
        for x, value in zip(xs, gaps[key]):
            falling = x > 0 and gaps[key][x - 1] > value  # keep the label off the line that comes from above
            ax.annotate(f"{value:.1f}", (x, value), xytext=(11 if falling else 0, 8 if falling else 9),
                        textcoords="offset points", ha="center", fontsize=9.5, weight="bold" if x == sel else "normal", zorder=6)
        ax.set_ylim(0, top)
        ax.set_xlim(-0.4, len(xs) - 0.5)
        ax.set_xticks(xs)
        ax.set_xticklabels([f"{a:g}" if a != 1 else "1.0" for a in ALPHAS], fontsize=9.5)
        ax.tick_params(axis="x", labelbottom=True)
        ax.set_title(title, pad=6, fontsize=10.5, weight="bold")
    fig.supxlabel(r"EMA smoothing factor ($\alpha$)", fontsize=10.5, y=0.008)
    fig.supylabel("Largest difference from the best (%)", fontsize=10.5, x=0.006)
    save_figure(fig, "alpha_gap")


def combine_fixed_mean_scenarios(results):
    """The ±10%, ±20%, and ±30% scenarios together, weighted by the number of cycles."""
    rows = [results[s] for s in ("jitter10", "jitter20", "jitter30")]
    pooled = {}
    for k in FACTORS:
        parts = [r[f"{k:g}"] for r in rows]
        cycles = sum(p["cycle_count"] for p in parts)
        pooled[k] = {key: sum(p["cycle_count"] * p[key] for p in parts) / cycles
                     for key in ("deadline_miss_rate", "average_waiting_time", "mean_relative_tardiness")}
        pooled[k]["maximum_tardiness"] = max(p["maximum_tardiness"] for p in parts)
    return pooled


def plot_aging_change(pooled):
    """Figure 5.4: change from k = 0 in the fixed-mean scenarios."""
    panels = [("deadline_miss_rate", "(a) Deadline Miss Rate", (-47, 8)),
              ("maximum_tardiness", "(b) Maximum Tardiness", (-92, 15)),
              ("average_waiting_time", "(c) Average Waiting Time", (-1, 16)),
              ("mean_relative_tardiness", "(d) Mean Relative Tardiness", (-92, 15))]
    color = STYLES[BEST]["color"]
    factors = FACTORS[1:]  # k = 0 is the reference line
    xs, sel = list(range(len(factors))), factors.index(SELECTED_FACTOR)
    fig, axes = plt.subplots(2, 2, figsize=(8.0, 5.3))
    fig.subplots_adjust(left=0.095, right=0.99, top=0.945, bottom=0.105, wspace=0.19, hspace=0.34)
    for ax, (key, title, ylim) in zip(axes.flat, panels):
        values = [100 * (pooled[k][key] / pooled[0][key] - 1) for k in factors]
        style_axis(ax)
        ax.axvspan(sel - 0.3, sel + 0.3, color=BAND, zorder=1)
        ax.axhline(0, color=MUTED, lw=1.0, zorder=2)
        ax.plot(xs, values, color=color, lw=2.2, marker="o", ms=6.5, mec="white", mew=1.0, zorder=4)
        ax.plot([sel], [values[sel]], marker="o", ms=10, color=color, mec=INK, mew=1.6, zorder=5)
        for x, value in zip(xs, values):
            below = x >= sel and value < 0
            falling = not below and x > 0 and values[x - 1] > value + 1
            ax.annotate(f"{value:.1f}".replace("-", "\u2212") if abs(value) >= 0.05 else "0", (x, value),
                        xytext=(15 if falling else 0, -18 if below else 8), textcoords="offset points", ha="center", fontsize=9.5,
                        weight="bold" if x == sel else "normal", zorder=6)
        ax.set_ylim(*ylim)
        ax.set_xlim(-0.4, len(xs) - 0.5)
        ax.set_xticks(xs)
        ax.set_xticklabels([f"{k:g}" for k in factors], fontsize=9.5)
        ax.set_title(title, pad=6, fontsize=10.5, weight="bold")
    fig.supxlabel("Aging factor ($k$)", fontsize=10.5, y=0.008)
    fig.supylabel("Change from $k = 0$ (%)", fontsize=10.5, x=0.006)
    save_figure(fig, "aging_change")


def plot_aging_tradeoff(pooled, results):
    """Figure 5.5: trade-off over k in (a) the fixed-mean scenarios and (b) gradual drift."""
    drift = {k: results["slow_drift"][f"{k:g}"] for k in FACTORS}
    wt, rel, mx = "average_waiting_time", "mean_relative_tardiness", "maximum_tardiness"
    color = STYLES[BEST]["color"]
    panels = [
        (pooled, wt, rel, "(a) ±10%, ±20%, and ±30% Together", "Average Waiting Time (time units)", "Mean Relative Tardiness (periods)",
         (34.5, 40.3), (0, 0.0235),
         {0: (9, 2, "left"), 0.001: (9, 0, "left"), 0.005: (9, 3, "left"), 0.01: (24, 11, "center"),
          0.025: (0, -15, "center"), 0.05: (2, -15, "center"), 0.1: (4, 8, "center")}),
        (drift, rel, mx, "(b) Gradual Drift", "Mean Relative Tardiness (periods)", "Maximum Tardiness (time units)",
         (0.1, 0.215), (800, 3080),
         {0: (9, 2, "left"), 0.001: (9, 2, "left"), 0.005: (9, 4, "left"), 0.01: (6, 10, "left"),
          0.025: (0, 9, "center"), 0.05: (0, 9, "center"), 0.1: (2, -16, "center")}),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(8.0, 3.9))
    fig.subplots_adjust(wspace=0.27, left=0.085, right=0.99, top=0.92, bottom=0.135)
    for ax, (data, x, y, title, xl, yl, xlim, ylim, offsets) in zip(axes, panels):
        style_axis(ax)
        ax.grid(axis="both", color=GRID, linewidth=0.75, zorder=0)
        xs, ys = [data[k][x] for k in FACTORS], [data[k][y] for k in FACTORS]
        ax.plot(xs, ys, color=color, lw=2.2, marker="o", ms=6.5, mec="white", mew=1.0, zorder=4)
        ax.plot([data[SELECTED_FACTOR][x]], [data[SELECTED_FACTOR][y]], marker="o", ms=10, color=color, mec=INK, mew=1.6, zorder=5)
        for k, u, v in zip(FACTORS, xs, ys):
            dx, dy, ha = offsets[k]
            ax.annotate(f"$k = {k:g}$" if k in (0, SELECTED_FACTOR) else f"{k:g}", (u, v), xytext=(dx, dy), textcoords="offset points",
                        ha=ha, fontsize=9.5, weight="bold" if k == SELECTED_FACTOR else "normal", zorder=6)
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_title(title, pad=6, fontsize=10.5, weight="bold")
        ax.set_xlabel(xl, fontsize=10)
        ax.set_ylabel(yl, fontsize=10)
        ax.text(0.03, 0.04, r"$\swarrow$ Better", transform=ax.transAxes, fontsize=9, style="italic", color=color, weight="bold")
    axes[1].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v):,}"))
    save_figure(fig, "aging_tradeoff")


if __name__ == "__main__":
    apply_thesis_theme()
    plot_alpha_gap(json.loads((DATA / "group1_alpha.json").read_text(encoding="utf-8")))
    aging = json.loads((DATA / "group2_aging.json").read_text(encoding="utf-8"))
    combined = combine_fixed_mean_scenarios(aging)
    plot_aging_change(combined)
    plot_aging_tradeoff(combined, aging)
