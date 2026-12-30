from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

SEASON = "2026-27"
TARGET_PLAYER = "Dyson Daniels"
DATA_FILE = Path("data") / f"test_league_{SEASON}.csv"
OUTPUT_DIR = Path("outputs")
OUTPUT_DIR.mkdir(exist_ok=True)
OUTPUT_FILE = OUTPUT_DIR / f"dyson_daniels_epi_{SEASON.replace('-', '_')}.png"

# Official Atlanta Hawks brand colors
HAWKS_RED = "#C8102E"
HAWKS_YELLOW = "#FDB927"
MUTED_GRAY = "#B8C0CC"
DARK_TEXT = "#1A1D23"
SUBTLE_TEXT = "#5A6270"


def build_scatter_plot():
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Missing {DATA_FILE}. Run test_setup.py first.")

    df = pd.read_csv(DATA_FILE)
    target = df[df["PLAYER_NAME"] == TARGET_PLAYER].iloc[0]
    others = df[df["PLAYER_NAME"] != TARGET_PLAYER]

    # Set up high-res canvas
    plt.rcParams["font.sans-serif"] = ["Segoe UI", "DejaVu Sans", "Arial"]
    fig, ax = plt.subplots(figsize=(11, 7), dpi=300)
    fig.patch.set_facecolor("#FAFAFA")
    ax.set_facecolor("#FAFAFA")

    # League-average reference lines
    avg_pts = df["PTS"].mean()
    avg_epi = df["EXTRA_POSS_INDEX"].mean()
    ax.axvline(avg_pts, color="#D0D7DE", linestyle="--", linewidth=1.2, zorder=1)
    ax.axhline(avg_epi, color="#D0D7DE", linestyle="--", linewidth=1.2, zorder=1)

    # Plot rest of the league
    ax.scatter(
        others["PTS"],
        others["EXTRA_POSS_INDEX"],
        color=MUTED_GRAY,
        alpha=0.65,
        s=55,
        edgecolors="white",
        linewidth=0.6,
        zorder=2,
        label="Qualifying NBA Players (10+ GP, 20+ MPG)",
    )

    # Label other Top 5 EPI leaders for context
    top_others = others.sort_values("EXTRA_POSS_INDEX", ascending=False).head(4)
    for _, row in top_others.iterrows():
        ax.scatter(
            row["PTS"],
            row["EXTRA_POSS_INDEX"],
            color="#4B5563",
            s=65,
            edgecolors="white",
            linewidth=0.8,
            zorder=3,
        )
        ax.annotate(
            f"{row['PLAYER_NAME']} ({row['TEAM_ABBREVIATION']})",
            (row["PTS"], row["EXTRA_POSS_INDEX"]),
            xytext=(6, 4),
            textcoords="offset points",
            fontsize=8.5,
            color="#374151",
            fontweight="medium",
            zorder=4,
        )

    # Highlight Dyson Daniels
    ax.scatter(
        target["PTS"],
        target["EXTRA_POSS_INDEX"],
        color=HAWKS_RED,
        s=220,
        edgecolors=HAWKS_YELLOW,
        linewidth=2.5,
        zorder=5,
    )

    # Callout annotation for Dyson Daniels
    callout_text = (
        f"Dyson Daniels (ATL) — #{int(target['EPI_RANK'])} in NBA\n"
        f"EPI: {target['EXTRA_POSS_INDEX']:.2f}  |  {target['PTS']:.1f} PPG\n"
        f"{target['STL']:.1f} STL  |  {target['OREB']:.1f} OREB  |  {target['DEFLECTIONS']:.1f} DEFL"
    )
    ax.annotate(
        callout_text,
        xy=(target["PTS"], target["EXTRA_POSS_INDEX"]),
        xytext=(target["PTS"] + 3.2, target["EXTRA_POSS_INDEX"] + 0.35),
        fontsize=9.5,
        fontweight="bold",
        color=DARK_TEXT,
        bbox=dict(
            boxstyle="round,pad=0.5",
            facecolor="white",
            edgecolor=HAWKS_RED,
            linewidth=1.5,
        ),
        arrowprops=dict(
            arrowstyle="->",
            color=HAWKS_RED,
            lw=1.8,
            connectionstyle="arc3,rad=-0.15",
        ),
        zorder=6,
    )

    # Quadrant label (Top-Left: Low Volume Scorer, Elite Possession Engine)
    ax.text(
        df["PTS"].min() + 0.4,
        df["EXTRA_POSS_INDEX"].max() + 0.25,
        "ELITE POSSESSION ENGINE\n(Low Scoring Volume, High Disruption)",
        fontsize=8.5,
        fontweight="bold",
        color=HAWKS_RED,
        alpha=0.85,
        va="top",
    )

    # League average labels
    ax.text(avg_pts + 0.3, df["EXTRA_POSS_INDEX"].min(), f"NBA Avg: {avg_pts:.1f} PPG", fontsize=8, color=SUBTLE_TEXT)
    ax.text(df["PTS"].max() - 4.5, avg_epi + 0.12, f"NBA Avg EPI: {avg_epi:.2f}", fontsize=8, color=SUBTLE_TEXT)

    # Titles & Axis Styling
    ax.set_title(
        f"The 1-of-1 Archetype: Dyson Daniels vs. The NBA ({SEASON})",
        fontsize=16,
        fontweight="bold",
        color=DARK_TEXT,
        loc="left",
        pad=24,
    )
    fig.text(
        0.125,
        0.905,
        "Points Per Game vs. Extra Possession Index (STL + OREB + 0.5×Loose Balls + 0.25×Deflections)",
        fontsize=10.5,
        color=SUBTLE_TEXT,
    )
    ax.set_xlabel("Points Per Game (PPG)", fontsize=11, fontweight="bold", color=DARK_TEXT, labelpad=10)
    ax.set_ylabel("Extra Possession Index (EPI)", fontsize=11, fontweight="bold", color=DARK_TEXT, labelpad=10)

    # Clean up borders and grid
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.grid(True, linestyle=":", alpha=0.45, color="#CBD5E1", zorder=0)

    # Footer credit
    fig.text(
        0.125,
        0.02,
        f"Source: stats.nba.com via nba_api ({SEASON}) | Min. 10 GP & 20 MPG | Built in Python",
        fontsize=8.5,
        color=SUBTLE_TEXT,
    )

    plt.tight_layout(rect=[0, 0.04, 1, 0.90])
    plt.savefig(OUTPUT_FILE, dpi=300, facecolor=fig.get_facecolor())
    plt.close()
    print(f"[OK] Chart saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    build_scatter_plot()
