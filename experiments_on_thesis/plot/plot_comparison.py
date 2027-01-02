#!/usr/bin/env python3
"""Draw Figures 5.6 to 5.11 of the thesis (Groups 3 to 7)."""
import csv

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from theme import (ALGORITHMS, BEST, DATA, GRID, INK, SLATE, SPINE, STYLES,
                   apply_thesis_theme, save_figure, style_axis)

METRICS = [("WT", "Avg. Waiting Time"), ("RT", "Avg. Response Time"), ("TAT", "Avg. Turnaround Time"),
           ("CS", "Context Switches / Cycle"), ("DMR", "Deadline Miss Rate"), ("MissTime", "Avg. Miss Time"),
           ("RelTard", "Mean Relative Tardiness"), ("MaxTard", "Maximum Tardiness")]


def read_results():
    """Return the metrics of each (scenario, algorithm, switch cost)."""
    with open(DATA / "group3_to_7.csv", encoding="utf-8") as f:
        return {(r["scenario"], r["algorithm"], int(r["switch_cost"])):
                {key: float(value) for key, value in r.items() if key not in ("scenario", "algorithm")}
                for r in csv.DictReader(f)}


def legend(fig, x, algos=ALGORITHMS, extra=(), **kw):
    fig.legend(handles=[Patch(facecolor=STYLES[a]["color"], label=a) for a in algos] + list(extra),
               loc="upper center", ncol=len(algos) + len(extra), frameon=False,
               **{"bbox_to_anchor": (x, 0.99), "columnspacing": 1.1, "handlelength": 1.3, "fontsize": 9.4, **kw})


def improvement_panel(ax, group, xlim, ticks, size):
    n = len(METRICS)
    ax.set_xlim(*xlim)
    ax.set_ylim(n - 0.5, -0.5)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(SPINE)
    ax.set_xticks(ticks, [f"{t:+d}%" if t else "0" for t in ticks], fontsize=8.8)
    ax.tick_params(axis="y", length=0, pad=6)
    ax.tick_params(axis="x", length=3, width=0.7, color=SPINE, pad=3)
    ax.grid(axis="x", color=GRID, linewidth=0.7, zorder=0)
    ax.set_axisbelow(True)
    for r in range(0, n, 2):
        ax.axhspan(r - 0.5, r + 0.5, color="#F8FAFC", lw=0, zorder=0)
    ax.axvline(0, color=SLATE, lw=1.05, zorder=2)
    ax.text(xlim[0] / 2, -0.60, r"$\leftarrow$ Worse", ha="center", va="bottom", fontsize=8.5, color="#64748B", style="italic")
    ax.text(xlim[1] / 2, -0.60, r"Better $\rightarrow$", ha="center", va="bottom", fontsize=8.5, color="#047857", style="italic")
    for r, (key, _) in enumerate(METRICS):
        for i, a in enumerate(ALGORITHMS[1:]):
            val = 100 * (group["RR"][key] - group[a][key]) / group["RR"][key]
            y = r + (i - 1.5) * 0.215
            ax.barh(y, val, height=0.19, color=STYLES[a]["color"], zorder=3)
            text = "0%" if abs(val) < 0.05 else f"{val:+.0f}%" if abs(val) >= 10 else f"{val:+.1f}%"
            if val < xlim[0]:  # the bar leaves the panel: break mark at the edge, value inside the bar
                for shift in (0.055, 0.085):
                    x = xlim[0] + shift * (xlim[1] - xlim[0])
                    ax.plot([x - 2.5, x + 2.5], [y + 0.13, y - 0.13], color="white", lw=1.6, zorder=5)
                ax.annotate(text, (xlim[0] * 0.5, y), va="center", ha="center", fontsize=size, color="white", zorder=6)
                continue
            ax.annotate(text, (val, y), xytext=(3 if val >= 0 else -3, 0), textcoords="offset points", va="center",
                        ha="left" if val >= 0 else "right", fontsize=size, color=INK,
                        weight="bold" if a == BEST else "normal")


def improvement_figure(data, scenes, name):
    """Improvement over RR in every metric, one panel per (scenario, title)."""
    fig, axes = plt.subplots(1, len(scenes), figsize=(8.0, 6.3), sharey=True)
    fig.subplots_adjust(wspace=0.07, left=0.225, right=0.995, top=0.865, bottom=0.085)
    for ax, (scene, title), letter in zip(axes, scenes, "abc"):
        improvement_panel(ax, {a: data[scene, a, 0] for a in ALGORITHMS}, (-182, 146), [-100, 0, 100], 8.2)
        ax.set_title(f"({letter}) {title}", pad=20, fontsize=11, weight="bold")
    axes[0].set_yticks(range(len(METRICS)), [m for _, m in METRICS], fontsize=9.4, weight="bold")
    axes[len(scenes) // 2].set_xlabel("Improvement over RR (%)", labelpad=7, fontsize=10.4)
    legend(fig, 0.61, ALGORITHMS[1:], fontsize=10)
    save_figure(fig, name)


def bars(ax, data, scenes, key, title, fmt, width, centers, size=None, rotation=0):
    style_axis(ax)
    ax.set_title(title, pad=7, fontsize=10.3, weight="bold")
    for i, a in enumerate(ALGORITHMS):
        for c, s in zip(centers, scenes):
            x, v = c + (i - 2) * width, data[s, a, 0][key]
            ax.bar(x, v, width=width * 0.9, color=STYLES[a]["color"], edgecolor="white", linewidth=0.45, zorder=3)
            if size:
                ax.annotate(fmt.format(v), (x, v), xytext=(0, 3), textcoords="offset points", ha="center", va="bottom",
                            fontsize=size, rotation=rotation, color=INK, weight="bold" if a == BEST else "normal")


def processor_load(data):
    """Figure 5.6: improvement over RR at 75%, 100%, and 125% load."""
    improvement_figure(data, [(f"util{x}_fixed", f"{x}% Load") for x in (75, 100, 125)], "load_improvement")


def variability(data):
    """Figure 5.7: results with different amounts of variation."""
    levels = [f"jitter{j}" for j in (0, 10, 20, 30)]
    panels = [("DMR", "(a) Deadline Miss Rate (%)", "{:.1f}"), ("RelTard", "(b) Mean Relative Tardiness (periods)", "{:.3f}"),
              ("MaxTard", "(c) Maximum Tardiness (time units)", "{:,.0f}"), ("WT", "(d) Average Waiting Time (time units)", "{:.1f}")]
    fig, axes = plt.subplots(2, 2, figsize=(8.0, 5.9))
    fig.subplots_adjust(hspace=0.33, wspace=0.16, left=0.06, right=0.995, top=0.88, bottom=0.095)
    for ax, (key, title, fmt) in zip(axes.flat, panels):
        bars(ax, data, levels, key, title, fmt, 0.178, range(4), 7.8, 90)
        ax.set_xticks(range(4), ["0%", "±10%", "±20%", "±30%"])
        ax.set_xlim(-0.5, 3.5)
        ax.margins(y=0.26)
        ax.set_ylim(bottom=0)
    fig.supxlabel("Execution-time deviation limit", y=0.02, fontsize=10.4)
    legend(fig, 0.53)
    save_figure(fig, "variability_bars")


def overload():
    """Figure 5.8: results over time under transient overload."""
    panels = [("deadline_miss_rate", "(a) Deadline Miss Rate (%)"), ("mean_relative_tardiness", "(b) Mean Relative Tardiness (periods)"),
              ("maximum_tardiness", "(c) Maximum Tardiness (time units)"), ("average_waiting_time", "(d) Average Waiting Time (time units)")]
    with open(DATA / "group5_intervals.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    fig, axes = plt.subplots(2, 2, figsize=(8.0, 5.9))
    fig.subplots_adjust(hspace=0.33, wspace=0.16, left=0.065, right=0.985, top=0.88, bottom=0.11)
    for ax, (key, title) in zip(axes.flat, panels):
        style_axis(ax)
        ax.axvspan(1400, 3500, color="#FEF3C7", alpha=0.85, zorder=0)
        for x in (1400, 3500):
            ax.axvline(x, color="#D97706", ls=":", lw=0.9, zorder=1)
        for a in ALGORITHMS:
            st, series = STYLES[a], [r for r in rows if r["scheduler"] == a]
            ax.plot([(int(r["start"]) + int(r["end_exclusive"])) / 2 for r in series],
                    [float(r[key]) for r in series],
                    color=st["color"], marker=st["marker"], linestyle=st["ls"], linewidth=2.0 if a == BEST else 1.6,
                    markersize=4.4, markeredgecolor="white", markeredgewidth=0.5, label=a, zorder=4 if a == BEST else 3)
        ax.set_title(title, pad=6, fontsize=10.3, weight="bold")
        ax.set_xlim(0, 7000)
        ax.set_xticks([0, 1400, 2800, 3500, 4900, 7000], ["0", "1,400", "2,800", "3,500", "4,900", "7,000"], fontsize=8.8)
        ax.margins(y=0.12)
        ax.set_ylim(bottom=0)
    fig.supxlabel("Release time (intervals of 350 time units)", y=0.02, fontsize=9.8)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="upper center", ncol=5, frameon=False,
               bbox_to_anchor=(0.53, 0.99), columnspacing=1.1, handlelength=2.2, fontsize=9.4)
    save_figure(fig, "overload_timeline")


def release_times(data):
    """Figure 5.9: results with synchronous and asynchronous releases."""
    panels = [("DMR", "(a) Deadline Miss Rate (%)", "{:.2f}"), ("RelTard", "(b) Mean Relative Tardiness (periods)", "{:.4f}"),
              ("MaxTard", "(c) Maximum Tardiness (time units)", "{:,.0f}"), ("WT", "(d) Average Waiting Time (time units)", "{:.1f}")]
    fig, axes = plt.subplots(2, 2, figsize=(8.0, 5.5))
    fig.subplots_adjust(hspace=0.33, wspace=0.16, left=0.06, right=0.995, top=0.87, bottom=0.055)
    for ax, (key, title, fmt) in zip(axes.flat, panels):
        bars(ax, data, ("sync", "async"), key, title, fmt, 0.17, range(2), 8.4, 90 if key == "RelTard" else 0)
        ax.set_xticks(range(2), ["Synchronous (Sync)", "Asynchronous (Async)"])
        ax.set_xlim(-0.5, 1.5)
        ax.margins(y=0.26 if key == "RelTard" else 0.14)
        ax.set_ylim(bottom=0)
    legend(fig, 0.53)
    save_figure(fig, "release_times_bars")


def task_mix(data):
    """Figure 5.10: improvement over RR with different shares of short tasks."""
    scenes = [("short_dominated", "75% Short"), ("balanced", "50% Short"), ("long_dominated", "25% Short")]
    improvement_figure(data, scenes, "task_mix_improvement")


def switch_cost_arrows(data):
    """Figure 5.11: change from s = 0 to s = 1, relative to RR with s = 0 at the same load."""
    panels = [("WT", "Average Waiting Time"), ("DMR", "Deadline Miss Rate"),
              ("RelTard", "Mean Relative Tardiness"), ("MaxTard", "Maximum Tardiness")]
    fig, axes = plt.subplots(4, 2, figsize=(8.0, 7.3), sharey=True)
    fig.subplots_adjust(hspace=0.50, wspace=0.05, left=0.11, right=0.99, top=0.91, bottom=0.075)
    for r, (key, title) in enumerate(panels):
        for c, load in enumerate((100, 125)):
            ax = axes[r, c]
            unit = data[f"util{load}_fixed", "RR", 0][key]
            top = max(data[f"util{load}_fixed", a, 1][key] for a in ALGORITHMS) / unit
            for i, a in enumerate(ALGORITHMS):
                free, cost = (data[f"util{load}_fixed", a, s][key] / unit for s in (0, 1))
                color, back = STYLES[a]["color"], "#F8FAFC" if i % 2 == 0 else "white"
                ax.axhspan(i - 0.5, i + 0.5, color=back, lw=0, zorder=0)
                ax.plot([free, cost], [i, i], color=color, lw=3, zorder=3)
                ax.plot(cost, i, "o", ms=8, color=color, zorder=4)
                ax.plot(free, i, "o", ms=7, mfc="white", mec=color, mew=1.8, zorder=5)
                ax.annotate(rf"{free:.2f} $\rightarrow$ {cost:.2f}", (cost, i), xytext=(8, 0), textcoords="offset points", va="center",
                            bbox=dict(boxstyle="square,pad=0.08", fc=back, ec="none"), zorder=3, fontsize=9, color=INK,
                            weight="bold" if a == BEST else "normal")
            ax.axvline(1, color=INK, lw=1, ls=(0, (3, 2)), zorder=2)
            ax.set_ylim(4.5, -0.5)
            low = -0.03 * top if load == 100 else 0.4
            ax.set_xlim(low, low + (top - low) * 1.36)
            ax.set_title(f"({'abcdefgh'[2 * r + c]}) {title}, {load}% load", pad=6, fontsize=10.2, weight="bold")
            for side in ("top", "right", "left"):
                ax.spines[side].set_visible(False)
            ax.spines["bottom"].set_color(SPINE)
            ax.grid(axis="x", color=GRID, linewidth=0.7, zorder=0)
            ax.set_axisbelow(True)
            ax.tick_params(axis="y", length=0, pad=5)
            ax.tick_params(axis="x", labelsize=8.4, length=3)
            ax.locator_params(axis="x", nbins=6)
        axes[r, 0].set_yticks(range(5), [a.replace("Enhanced ", "E-") for a in ALGORITHMS], fontsize=9.6)
    fig.legend(handles=[Line2D([], [], marker="o", ls="", ms=7, mfc="white", mec="#475569", mew=1.8, label="Without the cost (s = 0)"),
                        Line2D([], [], marker="o", ls="", ms=8, color="#475569", label="With the cost (s = 1)"),
                        Line2D([], [], color=INK, lw=1, ls=(0, (3, 2)), label="RR without the cost (= 1)")],
               loc="upper center", bbox_to_anchor=(0.55, 1.0), ncol=3, frameon=False, fontsize=9.8)
    fig.supxlabel("Normalized value (RR without the cost = 1)", y=0.008, x=0.55, fontsize=10)
    save_figure(fig, "switch_cost_arrows")


if __name__ == "__main__":
    apply_thesis_theme()
    results = read_results()
    processor_load(results)
    variability(results)
    overload()
    release_times(results)
    task_mix(results)
    switch_cost_arrows(results)
