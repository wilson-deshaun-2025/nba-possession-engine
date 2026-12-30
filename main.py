import argparse
import re
import time
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from nba_api.stats.endpoints import (
    LeagueDashPlayerStats,
    LeagueHustleStatsPlayer,
    TeamPlayerOnOffSummary,
    LeagueDashPtDefend,
)

DATA_DIR = Path("data")
OUTPUT_DIR = Path("outputs")
DATA_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

ACCENT_RED = "#C8102E"
ACCENT_GOLD = "#FDB927"
MUTED_GRAY = "#B8C0CC"
DARK_TEXT = "#1A1D23"
SUBTLE_TEXT = "#5A6270"


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def load_league_epi(season: str, force_refresh: bool = False) -> pd.DataFrame:
    cache_file = DATA_DIR / f"league_impact_{season}.csv"
    if cache_file.exists() and not force_refresh:
        return pd.read_csv(cache_file)

    print(f"[API] Fetching {season} league base stats...")
    base = LeagueDashPlayerStats(
        season=season,
        per_mode_detailed="PerGame",
        timeout=30,
    ).get_data_frames()[0]

    time.sleep(1.2)

    print(f"[API] Fetching {season} league hustle stats...")
    hustle = LeagueHustleStatsPlayer(
        season=season,
        per_mode_time="PerGame",
        timeout=30,
    ).get_data_frames()[0]

    df = pd.merge(
        base[["PLAYER_ID", "PLAYER_NAME", "TEAM_ID", "TEAM_ABBREVIATION", "GP", "MIN", "PTS", "OREB", "STL"]],
        hustle[["PLAYER_ID", "DEFLECTIONS", "LOOSE_BALLS_RECOVERED"]],
        on="PLAYER_ID",
        how="inner",
    )

    df = df[(df["GP"] >= 10) & (df["MIN"] >= 20.0)].copy()
    df["EXTRA_POSS_INDEX"] = (
        df["STL"] * 1.0
        + df["OREB"] * 1.0
        + df["LOOSE_BALLS_RECOVERED"] * 0.5
        + df["DEFLECTIONS"] * 0.25
    ).round(2)

    df["EPI_RANK"] = df["EXTRA_POSS_INDEX"].rank(ascending=False, method="min").astype(int)
    df.to_csv(cache_file, index=False)
    return df


def load_on_off(team_id: int, player_id: int, season: str, force_refresh: bool = False) -> dict:
    on_file = DATA_DIR / f"on_court_{team_id}_{season}.csv"
    off_file = DATA_DIR / f"off_court_{team_id}_{season}.csv"

    if on_file.exists() and off_file.exists() and not force_refresh:
        on_court = pd.read_csv(on_file)
        off_court = pd.read_csv(off_file)
    else:
        print(f"[API] Fetching {season} Advanced On/Off splits for team {team_id}...")
        time.sleep(1.2)
        dfs = TeamPlayerOnOffSummary(
            team_id=team_id,
            season=season,
            measure_type_detailed_defense="Advanced",
            per_mode_detailed="PerGame",
            timeout=30,
        ).get_data_frames()
        on_court, off_court = dfs[1], dfs[2]
        on_court.to_csv(on_file, index=False)
        off_court.to_csv(off_file, index=False)

    p_on = on_court[on_court["VS_PLAYER_ID"] == player_id].iloc[0]
    p_off = off_court[off_court["VS_PLAYER_ID"] == player_id].iloc[0]

    return {
        "On_Net_Rating": round(float(p_on["NET_RATING"]), 1),
        "Off_Net_Rating": round(float(p_off["NET_RATING"]), 1),
        "Net_Rating_Swing": round(float(p_on["NET_RATING"] - p_off["NET_RATING"]), 1),
        "On_Def_Rating": round(float(p_on["DEF_RATING"]), 1),
        "Off_Def_Rating": round(float(p_off["DEF_RATING"]), 1),
        "Def_Rating_Swing": round(float(p_on["DEF_RATING"] - p_off["DEF_RATING"]), 1),
    }


def load_matchup_defense(player_id: int, season: str, force_refresh: bool = False) -> dict:
    cache_file = DATA_DIR / f"league_pt_defend_{season}.csv"
    if cache_file.exists() and not force_refresh:
        df = pd.read_csv(cache_file)
    else:
        print(f"[API] Fetching {season} league tracking defense (Diff%)...")
        time.sleep(1.2)
        df = LeagueDashPtDefend(
            season=season,
            defense_category="Overall",
            per_mode_simple="PerGame",
            timeout=30,
        ).get_data_frames()[0]
        df.to_csv(cache_file, index=False)

    matches = df[df["CLOSE_DEF_PERSON_ID"] == player_id]
    if matches.empty:
        return {"Defended_FGA_PG": 0.0, "Opponent_FG_Pct": 0.0, "Normal_FG_Pct": 0.0, "Diff_Pct": 0.0}

    row = matches.iloc[0]
    return {
        "Defended_FGA_PG": round(float(row["D_FGA"]), 1),
        "Opponent_FG_Pct": round(float(row["D_FG_PCT"]) * 100, 1),
        "Normal_FG_Pct": round(float(row["NORMAL_FG_PCT"]) * 100, 1),
        "Diff_Pct": round(float(row["PCT_PLUSMINUS"]) * 100, 1),
    }


def generate_chart(df: pd.DataFrame, target: pd.Series, season: str) -> Path:
    player_name = target["PLAYER_NAME"]
    team_abbr = target["TEAM_ABBREVIATION"]
    output_file = OUTPUT_DIR / f"{slugify(player_name)}_epi_{season.replace('-', '_')}.png"

    others = df[df["PLAYER_ID"] != target["PLAYER_ID"]]

    plt.rcParams["font.sans-serif"] = ["Segoe UI", "DejaVu Sans", "Arial"]
    fig, ax = plt.subplots(figsize=(11, 7.2), dpi=300)
    fig.patch.set_facecolor("#FAFAFA")
    ax.set_facecolor("#FAFAFA")

    y_max = df["EXTRA_POSS_INDEX"].max() + 1.35
    x_min = max(0, df["PTS"].min() - 1.5)
    x_max = df["PTS"].max() + 1.5
    ax.set_ylim(0.5, y_max)
    ax.set_xlim(x_min, x_max)

    avg_pts = df["PTS"].mean()
    avg_epi = df["EXTRA_POSS_INDEX"].mean()
    ax.axvline(avg_pts, color="#D0D7DE", linestyle="--", linewidth=1.2, zorder=1)
    ax.axhline(avg_epi, color="#D0D7DE", linestyle="--", linewidth=1.2, zorder=1)

    ax.scatter(
        others["PTS"],
        others["EXTRA_POSS_INDEX"],
        color=MUTED_GRAY,
        alpha=0.65,
        s=55,
        edgecolors="white",
        linewidth=0.6,
        zorder=2,
    )

    top_others = others.sort_values("EXTRA_POSS_INDEX", ascending=False).head(4)
    for _, row in top_others.iterrows():
        ax.scatter(row["PTS"], row["EXTRA_POSS_INDEX"], color="#4B5563", s=65, edgecolors="white", linewidth=0.8, zorder=3)
        if row["PTS"] < 10.5 and row["EXTRA_POSS_INDEX"] < 6.5:
            xytext, ha = (-8, 2), "right"
        else:
            xytext, ha = (8, 2), "left"
        ax.annotate(
            f"{row['PLAYER_NAME']} ({row['TEAM_ABBREVIATION']})",
            (row["PTS"], row["EXTRA_POSS_INDEX"]),
            xytext=xytext,
            textcoords="offset points",
            ha=ha,
            va="center",
            fontsize=8.5,
            color="#374151",
            fontweight="medium",
            zorder=4,
        )

    ax.scatter(
        target["PTS"],
        target["EXTRA_POSS_INDEX"],
        color=ACCENT_RED,
        s=220,
        edgecolors=ACCENT_GOLD,
        linewidth=2.5,
        zorder=5,
    )

    # Flip callout box to the left for high-volume scorers so it never clips off-screen
    if target["PTS"] > 22.0:
        xy_anchor = (target["PTS"] - 0.35, target["EXTRA_POSS_INDEX"])
        xy_text = (target["PTS"] - 11.5, target["EXTRA_POSS_INDEX"] + 0.15)
        rad = 0.1
    else:
        xy_anchor = (target["PTS"] + 0.35, target["EXTRA_POSS_INDEX"])
        xy_text = (target["PTS"] + 5.2, target["EXTRA_POSS_INDEX"] + 0.15)
        rad = -0.1

    callout_text = (
        f"{player_name} ({team_abbr}) — #{int(target['EPI_RANK'])} in NBA\n"
        f"EPI: {target['EXTRA_POSS_INDEX']:.2f}  |  {target['PTS']:.1f} PPG\n"
        f"{target['STL']:.1f} STL  |  {target['OREB']:.1f} OREB  |  {target['DEFLECTIONS']:.1f} DEFL"
    )
    ax.annotate(
        callout_text,
        xy=xy_anchor,
        xytext=xy_text,
        fontsize=9.5,
        fontweight="bold",
        color=DARK_TEXT,
        va="center",
        bbox=dict(boxstyle="round,pad=0.55", facecolor="white", edgecolor=ACCENT_RED, linewidth=1.5),
        arrowprops=dict(arrowstyle="->", color=ACCENT_RED, lw=1.8, connectionstyle=f"arc3,rad={rad}"),
        zorder=6,
    )

    ax.text(
        x_min + 0.6,
        y_max - 0.25,
        "ELITE POSSESSION ENGINE\n(Low Scoring Volume, High Disruption)",
        fontsize=8.5,
        fontweight="bold",
        color=ACCENT_RED,
        alpha=0.9,
        va="top",
        ha="left",
    )

    ax.text(avg_pts + 0.35, 0.75, f"NBA Avg: {avg_pts:.1f} PPG", fontsize=8, color=SUBTLE_TEXT)
    ax.text(x_max - 0.5, avg_epi + 0.15, f"NBA Avg EPI: {avg_epi:.2f}", fontsize=8, color=SUBTLE_TEXT, ha="right")

    fig.suptitle(
        f"Possession-Swing Profile: {player_name} vs. The NBA ({season})",
        fontsize=16,
        fontweight="bold",
        color=DARK_TEXT,
        x=0.075,
        y=0.955,
        ha="left",
    )
    fig.text(
        0.075,
        0.905,
        "Points Per Game vs. Extra Possession Index (STL + OREB + 0.5×Loose Balls + 0.25×Deflections)",
        fontsize=10.5,
        color=SUBTLE_TEXT,
        ha="left",
    )

    ax.set_xlabel("Points Per Game (PPG)", fontsize=11, fontweight="bold", color=DARK_TEXT, labelpad=10)
    ax.set_ylabel("Extra Possession Index (EPI)", fontsize=11, fontweight="bold", color=DARK_TEXT, labelpad=10)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.grid(True, linestyle=":", alpha=0.45, color="#CBD5E1", zorder=0)

    fig.text(
        0.075,
        0.025,
        f"Source: stats.nba.com via nba_api ({season}) | Min. 10 GP & 20 MPG | Built in Python",
        fontsize=8.5,
        color=SUBTLE_TEXT,
    )

    plt.subplots_adjust(left=0.075, right=0.96, top=0.85, bottom=0.12)
    plt.savefig(output_file, dpi=300, facecolor=fig.get_facecolor())
    plt.close()
    return output_file


def main():
    parser = argparse.ArgumentParser(description="NBA Possession-Swing & Defensive Gravity Engine")
    parser.add_argument("--player", type=str, default="Dyson Daniels", help="Full player name (e.g., 'Dyson Daniels')")
    parser.add_argument("--season", type=str, default="2026-27", help="NBA season (e.g., '2026-27')")
    parser.add_argument("--refresh", action="store_true", help="Force fresh API calls instead of using local cache")
    parser.add_argument("--no-chart", action="store_true", help="Skip generating the PNG scatter plot")
    args = parser.parse_args()

    df = load_league_epi(args.season, force_refresh=args.refresh)
    matches = df[df["PLAYER_NAME"].str.lower() == args.player.lower()]

    if matches.empty:
        print(f"[ERROR] '{args.player}' not found among qualifying players (10+ GP, 20+ MPG) for {args.season}.")
        return

    target = matches.iloc[0]
    player_id = int(target["PLAYER_ID"])
    team_id = int(target["TEAM_ID"])

    on_off = load_on_off(team_id, player_id, args.season, force_refresh=args.refresh)
    defense = load_matchup_defense(player_id, args.season, force_refresh=args.refresh)

    print("\n" + "=" * 58)
    print(f"  {target['PLAYER_NAME']} ({target['TEAM_ABBREVIATION']}) — {args.season} Impact Profile")
    print("=" * 58)
    print(f"  Extra Possession Index : {target['EXTRA_POSS_INDEX']:.2f} (#{int(target['EPI_RANK'])} in NBA)")
    print(f"  Box / Hustle Splits    : {target['PTS']:.1f} PPG | {target['STL']:.1f} STL | {target['OREB']:.1f} OREB | {target['DEFLECTIONS']:.1f} DEFL")
    print(f"  On/Off Net Rating      : {on_off['On_Net_Rating']:+.1f} ON vs {on_off['Off_Net_Rating']:+.1f} OFF ({on_off['Net_Rating_Swing']:+.1f} swing)")
    print(f"  On/Off Def Rating      : {on_off['On_Def_Rating']:.1f} ON vs {on_off['Off_Def_Rating']:.1f} OFF ({on_off['Def_Rating_Swing']:+.1f} swing)")
    print(f"  Matchup Defense (Diff%): {defense['Opponent_FG_Pct']:.1f}% vs {defense['Normal_FG_Pct']:.1f}% normal ({defense['Diff_Pct']:+.1f}% Diff)")
    print("=" * 58)

    if not args.no_chart:
        chart_path = generate_chart(df, target, args.season)
        print(f"[OK] Chart saved to {chart_path}\n")


if __name__ == "__main__":
    main()
