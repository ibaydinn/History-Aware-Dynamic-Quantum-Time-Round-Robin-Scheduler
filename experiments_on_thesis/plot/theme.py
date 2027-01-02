"""Colors, fonts, and axis style shared by the result figures of the thesis."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
OUTPUT = HERE / "output"

BAND = "#EFF6FF"  # highlight of the selected parameter value
GRID = "#E2E8F0"
INK = "#0F172A"
MUTED = "#64748B"
SLATE = "#334155"
SPINE = "#94A3B8"

STYLES = {
    "RR": {"color": "#64748B", "marker": "o", "ls": "--"},
    "SARR": {"color": "#C78020", "marker": "s", "ls": "-."},
    "DTSRR": {"color": "#9A6BB0", "marker": "v", "ls": (0, (3, 1, 1, 1))},
    "HADQRR": {"color": "#4B70AB", "marker": "^", "ls": ":"},
    "Enhanced HADQRR": {"color": "#00786F", "marker": "D", "ls": "-"},
}
ALGORITHMS = list(STYLES)
BEST = "Enhanced HADQRR"


def apply_thesis_theme():
    """Set the fonts and colors of the thesis figures."""
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Liberation Sans", "Arial", "Helvetica", "DejaVu Sans"],
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.labelsize": 10.5,
        "axes.edgecolor": SPINE,
        "axes.linewidth": 0.8,
        "text.color": INK,
        "axes.labelcolor": INK,
        "xtick.color": SLATE,
        "ytick.color": SLATE,
        "xtick.labelsize": 9.5,
        "ytick.labelsize": 9.5,
        "legend.frameon": False,
        "legend.fontsize": 9.5,
        "pdf.fonttype": 42,   # TrueType fonts embedded cleanly in PDF
        "ps.fonttype": 42,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    })


def style_axis(ax, grid_axis="y"):
    """Remove the top and right borders and add a light grid."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(SPINE)
    ax.spines["bottom"].set_color(SPINE)
    if grid_axis:
        ax.grid(axis=grid_axis, color=GRID, linewidth=0.75, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(length=3, width=0.7, color=SPINE, pad=4)


def save_figure(fig, name: str) -> None:
    OUTPUT.mkdir(exist_ok=True)
    path = OUTPUT / f"{name}.pdf"
    fig.savefig(path, facecolor="white", bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    print("Saved:", path)
