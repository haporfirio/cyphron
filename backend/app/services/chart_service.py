"""Server-side SVG chart generation using matplotlib.

Generates inline SVG strings for embedding in PDF templates.
All charts use Agg backend (headless) and output via BytesIO.

Charts:
  - Sparkline: time series line chart (uptime, response time)
  - Gauge: circular score gauge with level coloring
  - Severity bars: horizontal bar chart for category scores

matplotlib/numpy are lazy-imported so the module can be imported
without them installed (prevents router load failure).
"""
from io import BytesIO


def _get_plt():
    """Lazy-load matplotlib with Agg backend."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patches as patches
    import numpy as np
    return plt, patches, np


def _svg_to_inline(buf: BytesIO) -> str:
    """Convert BytesIO SVG buffer to inline string, stripping XML declaration."""
    buf.seek(0)
    svg_string = buf.getvalue().decode("utf-8")
    if "?>" in svg_string:
        svg_string = svg_string.split("?>", 1)[1]
    return svg_string.strip()


def render_sparkline_svg(
    data_points: list[dict],
    width: int = 200,
    height: int = 40,
    color: str = "#0066FF",
) -> str:
    """Generate an inline SVG sparkline from time series data.

    Args:
        data_points: List of dicts with "time" and "ms" keys.
        width: Chart width in pixels.
        height: Chart height in pixels.
        color: Line color.

    Returns:
        Inline SVG string (no XML declaration).
    """
    plt, patches, np = _get_plt()

    fig, ax = plt.subplots(figsize=(width / 72, height / 72), dpi=72)

    if data_points:
        x = list(range(len(data_points)))
        y = [p.get("ms", 0) for p in data_points]
        ax.plot(x, y, color=color, linewidth=1.5, solid_capstyle="round")
        ax.fill_between(x, y, alpha=0.1, color=color)

    ax.set_axis_off()
    ax.margins(x=0.02, y=0.1)
    fig.patch.set_alpha(0)
    ax.patch.set_alpha(0)

    buf = BytesIO()
    fig.savefig(buf, format="svg", bbox_inches="tight", transparent=True)
    plt.close(fig)

    return _svg_to_inline(buf)


def render_gauge_svg(
    score: int,
    level_color: str,
    size: int = 120,
) -> str:
    """Generate a circular gauge SVG showing a score value.

    Uses a donut-style arc filled proportionally to score/100.
    Score number is centered inside the gauge.

    Args:
        score: Score value (0-100).
        level_color: Color for the filled arc portion.
        size: Gauge diameter in pixels.

    Returns:
        Inline SVG string (no XML declaration).
    """
    plt, patches, np = _get_plt()

    fig, ax = plt.subplots(figsize=(size / 72, size / 72), dpi=72)

    # Background arc (full circle)
    bg_color = "#e2e8f0"
    theta_bg = np.linspace(0, 2 * np.pi, 100)
    r_outer = 1.0
    r_inner = 0.72

    # Draw background ring
    ax.fill_between(
        theta_bg,
        r_inner,
        r_outer,
        alpha=1.0,
        color=bg_color,
        transform=ax.transData,
    )

    # Use wedge patches for cleaner rendering
    ax.clear()
    ax.set_xlim(-1.3, 1.3)
    ax.set_ylim(-1.3, 1.3)
    ax.set_aspect("equal")
    ax.set_axis_off()
    fig.patch.set_alpha(0)
    ax.patch.set_alpha(0)

    # Background donut
    bg_wedge = patches.Wedge(
        center=(0, 0),
        r=r_outer,
        theta1=0,
        theta2=360,
        width=r_outer - r_inner,
        facecolor=bg_color,
        edgecolor="none",
    )
    ax.add_patch(bg_wedge)

    # Score arc (clockwise from top: 90 degrees offset)
    if score > 0:
        angle = score / 100 * 360
        score_wedge = patches.Wedge(
            center=(0, 0),
            r=r_outer,
            theta1=90 - angle,
            theta2=90,
            width=r_outer - r_inner,
            facecolor=level_color,
            edgecolor="none",
        )
        ax.add_patch(score_wedge)

    # Score number centered
    ax.text(
        0,
        0.05,
        str(score),
        ha="center",
        va="center",
        fontsize=size / 4,
        fontweight="bold",
        color="#0A1024",
    )

    buf = BytesIO()
    fig.savefig(buf, format="svg", bbox_inches="tight", transparent=True)
    plt.close(fig)

    return _svg_to_inline(buf)


def render_severity_bars_svg(
    categories: list[dict],
    width: int = 300,
    height: int = 150,
) -> str:
    """Generate horizontal bar chart showing category scores.

    Each bar is colored based on score value:
      >= 90: green (#22c55e)
      >= 70: blue (#0066FF)
      >= 50: amber (#f59e0b)
      < 50:  red (#ef4444)

    Args:
        categories: List of dicts with "name" (str) and "score" (int) keys.
        width: Chart width in pixels.
        height: Chart height in pixels.

    Returns:
        Inline SVG string (no XML declaration).
    """
    plt, patches, np = _get_plt()

    fig, ax = plt.subplots(figsize=(width / 72, height / 72), dpi=72)

    if not categories:
        ax.set_axis_off()
        buf = BytesIO()
        fig.savefig(buf, format="svg", bbox_inches="tight", transparent=True)
        plt.close(fig)
        return _svg_to_inline(buf)

    names = [c["name"] for c in categories]
    scores = [c["score"] for c in categories]

    def _bar_color(score: int) -> str:
        if score >= 90:
            return "#22c55e"
        if score >= 70:
            return "#0066FF"
        if score >= 50:
            return "#f59e0b"
        return "#ef4444"

    colors = [_bar_color(s) for s in scores]
    y_pos = range(len(names))

    ax.barh(y_pos, scores, color=colors, height=0.6, edgecolor="none")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(names, fontsize=8, color="#0A1024")
    ax.set_xlim(0, 105)
    ax.invert_yaxis()

    # Add score labels at end of bars
    for i, (score, name) in enumerate(zip(scores, names)):
        ax.text(
            score + 2,
            i,
            str(score),
            va="center",
            fontsize=8,
            fontweight="bold",
            color="#0A1024",
        )

    # Clean up axes
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(bottom=False, labelbottom=False)
    ax.tick_params(left=False)
    fig.patch.set_alpha(0)
    ax.patch.set_alpha(0)

    buf = BytesIO()
    fig.savefig(buf, format="svg", bbox_inches="tight", transparent=True)
    plt.close(fig)

    return _svg_to_inline(buf)


def render_score_trend_svg(
    scores: list[dict],
    width: int = 400,
    height: int = 150,
    line_color: str = "#0066FF",
    point_color: str = "#0A1024",
) -> str:
    """Generate a score trend line chart with data points.

    Args:
        scores: List of dicts with "date" (str like "01/03") and "score" (int 0-100) keys.
        width: Chart width in pixels.
        height: Chart height in pixels.
        line_color: Line color.
        point_color: Data point marker color.

    Returns:
        Inline SVG string (no XML declaration).
    """
    plt, patches, np = _get_plt()

    fig, ax = plt.subplots(figsize=(width / 72, height / 72), dpi=72)

    if scores:
        x = list(range(len(scores)))
        y = [s["score"] for s in scores]
        ax.plot(
            x, y, color=line_color, linewidth=2,
            marker="o", markersize=4, markerfacecolor=point_color,
        )
        ax.fill_between(x, y, alpha=0.05, color=line_color)
        ax.set_ylim(0, 105)

        # Horizontal reference lines
        ax.axhline(y=90, color="#22c55e", linestyle="--", alpha=0.3, linewidth=1)
        ax.axhline(y=50, color="#f59e0b", linestyle="--", alpha=0.3, linewidth=1)

        # Date labels on x-axis (sparse for readability)
        labels = [s["date"] for s in scores]
        if len(labels) > 10:
            tick_positions = list(range(0, len(labels), 5))
            ax.set_xticks(tick_positions)
            ax.set_xticklabels(
                [labels[i] for i in tick_positions],
                fontsize=7, rotation=45, ha="right",
            )
        else:
            ax.set_xticks(x)
            ax.set_xticklabels(labels, fontsize=7, rotation=45, ha="right")

        ax.tick_params(axis="y", labelsize=7)
    else:
        ax.set_axis_off()

    # Clean up
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.patch.set_alpha(0)
    ax.patch.set_alpha(0)
    fig.tight_layout()

    buf = BytesIO()
    fig.savefig(buf, format="svg", bbox_inches="tight", transparent=True)
    plt.close(fig)

    return _svg_to_inline(buf)
