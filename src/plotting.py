"""Chart helpers so every figure in the project looks consistent."""
import matplotlib

matplotlib.use("Agg")  # draw to files only, no pop-up windows
import matplotlib.pyplot as plt

import config

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Segoe UI", "Helvetica", "Arial", "DejaVu Sans"],
        "axes.edgecolor": config.BASELINE,
        "axes.labelcolor": config.INK_2,
        "xtick.color": config.INK_2,
        "ytick.color": config.INK_2,
        "text.color": config.INK,
    }
)


def new_figure(title, subtitle=None, figsize=(8, 4.6)):
    """Return (fig, ax) with a left-aligned title and a quiet, minimal style."""
    fig, ax = plt.subplots(figsize=figsize)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(config.BASELINE)
    ax.tick_params(length=0)
    fig.subplots_adjust(top=0.80 if subtitle else 0.86)
    fig.text(0.01, 0.965, title, fontsize=13, fontweight="bold", color=config.INK, va="top")
    if subtitle:
        fig.text(0.01, 0.905, subtitle, fontsize=9.5, color=config.INK_2, va="top")
    return fig, ax


def grid(ax, axis="y"):
    ax.grid(axis=axis, color=config.GRID, linewidth=1)
    ax.set_axisbelow(True)


def save(fig, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  saved {path.relative_to(config.ROOT)}")
