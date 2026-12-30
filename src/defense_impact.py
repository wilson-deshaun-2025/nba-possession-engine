import time
from pathlib import Path
import pandas as pd
from nba_api.stats.static import players, teams
from nba_api.stats.endpoints import TeamPlayerOnOffSummary, LeagueDashPtDefend

SEASON = "2026-27"
TARGET_PLAYER = "Dyson Daniels"
TARGET_TEAM = "Atlanta Hawks"
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)


def get_ids(player_name: str, team_name: str) -> tuple[int, int]:
    p_match = players.find_players_by_full_name(player_name)
    t_match = teams.find_teams_by_full_name(team_name)
    if not p_match or not t_match:
        raise ValueError(f"Could not resolve IDs for {player_name} / {team_name}")
    return p_match[0]["id"], t_match[0]["id"]


def fetch_on_off_splits(team_id: int, player_id: int, season: str = SEASON) -> dict:
    """Pulls Advanced On/Off Net, Offensive, and Defensive Ratings for a player."""
    on_off = TeamPlayerOnOffSummary(
        team_id=team_id,
        season=season,
        measure_type_detailed_defense="Advanced",
        per_mode_detailed="PerGame",
        timeout=30,
    )
    dfs = on_off.get_data_frames()
    on_court = dfs[1]
    off_court = dfs[2]

    # Cache full team On/Off tables for scaling later
    on_court.to_csv(DATA_DIR / f"on_court_{team_id}_{season}.csv", index=False)
    off_court.to_csv(DATA_DIR / f"off_court_{team_id}_{season}.csv", index=False)

    p_on = on_court[on_court["VS_PLAYER_ID"] == player_id].iloc[0]
    p_off = off_court[off_court["VS_PLAYER_ID"] == player_id].iloc[0]

    return {
        "On_Net_Rating": round(float(p_on["NET_RATING"]), 1),
        "Off_Net_Rating": round(float(p_off["NET_RATING"]), 1),
        "Net_Rating_Swing": round(float(p_on["NET_RATING"] - p_off["NET_RATING"]), 1),
        "On_Def_Rating": round(float(p_on["DEF_RATING"]), 1),
        "Off_Def_Rating": round(float(p_off["DEF_RATING"]), 1),
        "Def_Rating_Swing": round(float(p_on["DEF_RATING"] - p_off["DEF_RATING"]), 1),
        "On_Minutes": round(float(p_on["MIN"]), 1),
    }


def fetch_matchup_defense(player_id: int, season: str = SEASON, force_refresh: bool = False) -> dict:
    """Pulls league-wide opponent shooting Diff% when guarded by the target player."""
    cache_file = DATA_DIR / f"league_pt_defend_{season}.csv"
    if cache_file.exists() and not force_refresh:
        df = pd.read_csv(cache_file)
    else:
        defend = LeagueDashPtDefend(
            season=season,
            defense_category="Overall",
            per_mode_simple="PerGame",
            timeout=30,
        )
        df = defend.get_data_frames()[0]
        df.to_csv(cache_file, index=False)

    row = df[df["CLOSE_DEF_PERSON_ID"] == player_id].iloc[0]
    return {
        "Defended_FGA_PG": round(float(row["D_FGA"]), 1),
        "Opponent_FG_Pct": round(float(row["D_FG_PCT"]) * 100, 1),
        "Normal_FG_Pct": round(float(row["NORMAL_FG_PCT"]) * 100, 1),
        "Diff_Pct": round(float(row["PCT_PLUSMINUS"]) * 100, 1),
    }


def main():
    player_id, team_id = get_ids(TARGET_PLAYER, TARGET_TEAM)
    print(f"[OK] {TARGET_PLAYER} ({player_id}) | {TARGET_TEAM} ({team_id})\n")

    print("Fetching Advanced On/Off splits...")
    on_off_metrics = fetch_on_off_splits(team_id, player_id)

    time.sleep(1.2)  # Pause between NBA API calls

    print("Fetching League Tracking Defense (Diff%)...")
    def_metrics = fetch_matchup_defense(player_id)

    print("\n--- ON / OFF COURT IMPACT ---")
    for k, v in on_off_metrics.items():
        print(f"  {k}: {v}")

    print("\n--- MATCHUP DEFENSE (OVERALL) ---")
    for k, v in def_metrics.items():
        suffix = "%" if "Pct" in k else ""
        print(f"  {k}: {v}{suffix}")


if __name__ == "__main__":
    main()
