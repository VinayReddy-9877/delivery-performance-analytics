"""Create charts for delivery performance reports."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


def save_charts(result, target: Path, weekly=None):

    target.mkdir(parents=True, exist_ok=True)

    baseline = result["baseline"]
    priority_lane = result["priority"]["lane"]

    # 1. Monthly late rate for the priority shipping lane

    history = result["lane_monthly"]

    lane = history.loc[
        (history["lane"] == priority_lane)
        & (history["orders"] >= 30)
    ].sort_values("month")

    fig, ax = plt.subplots(figsize=(9, 4))

    ax.plot(
        lane["month"],
        lane["late_rate"] * 100,
        marker="o",
        linewidth=2
    )

    ax.axhline(
        baseline * 100,
        linestyle="--",
        label=f"Same-state benchmark: {baseline:.1%}"
    )

    episode = result["episode"]

    if episode:
        months = lane["month"].values

        if episode["start"] in months and episode["end"] in months:
            ax.axvspan(
                episode["start"],
                episode["end"],
                alpha=0.12,
                label="Delay episode"
            )

    ax.set_title(f"{priority_lane}: Monthly late-delivery rate")
    ax.set_xlabel("Purchase month")
    ax.set_ylabel("Late deliveries (%)")
    ax.tick_params(axis="x", rotation=55)
    ax.grid(axis="y", alpha=0.2)
    ax.legend()

    fig.tight_layout()
    fig.savefig(target / "priority_lane_by_month.png", dpi=150)
    plt.close(fig)


    # 2. Shipping lanes with the most excess late orders

    lanes = result["lanes"]

    top_lanes = lanes.loc[lanes["excess_late"] > 0]

    top_lanes = top_lanes.nlargest(
        8, "excess_late"
    ).sort_values("excess_late")

    fig, ax = plt.subplots(figsize=(9, 4))

    ax.barh(
        top_lanes["lane"],
        top_lanes["excess_late"]
    )

    ax.set_title("Shipping lanes with the most excess late orders")
    ax.set_xlabel("Excess late orders")
    ax.set_ylabel("Shipping lane")
    ax.grid(axis="x", alpha=0.2)

    fig.tight_layout()
    fig.savefig(target / "lane_excess.png", dpi=150)
    plt.close(fig)


    # 3. Overall monthly delivery performance

    monthly = result["monthly"]

    monthly = monthly.loc[
        monthly["orders"] >= 500
    ].sort_values("month")

    fig, ax = plt.subplots(figsize=(9, 4))

    ax.plot(
        monthly["month"],
        monthly["late_rate"] * 100,
        marker="o",
        linewidth=2
    )

    ax.set_title("Overall monthly delivery performance")
    ax.set_xlabel("Purchase month")
    ax.set_ylabel("Late deliveries (%)")
    ax.tick_params(axis="x", rotation=55)
    ax.grid(axis="y", alpha=0.2)

    fig.tight_layout()
    fig.savefig(target / "all_months.png", dpi=150)
    plt.close(fig)


    # 4. Weekly delivery performance

    if weekly is not None:

        trend = weekly["trend"]
        focus_lane = weekly["focus_lane"]

        fig, ax = plt.subplots(figsize=(9, 4))

        if not trend.empty:

            week_labels = trend["delivery_week"].dt.strftime("%b %d")

            ax.plot(
                week_labels,
                trend["late_rate"] * 100,
                marker="o",
                linewidth=2
            )

            ax.tick_params(axis="x", rotation=50)

        else:
            ax.text(
                0.5, 0.5,
                "No completed deliveries",
                ha="center",
                transform=ax.transAxes
            )

        if weekly["baseline"] is not None:

            ax.axhline(
                weekly["baseline"] * 100,
                linestyle="--",
                label="Historical same-state benchmark"
            )

            ax.legend()

        ax.set_title(f"{focus_lane or 'No lane'}: Weekly delivery performance")
        ax.set_xlabel("Delivery week")
        ax.set_ylabel("Late deliveries (%)")
        ax.grid(axis="y", alpha=0.2)

        fig.tight_layout()
        fig.savefig(target / "weekly_lane_trend.png", dpi=150)
        plt.close(fig)

        