import time
from pathlib import Path
import pandas as pd
from nba_api.stats.static import players
from nba_api.stats.endpoints import LeagueDashPlayerStats, LeagueHustleStatsPlayer

SEASON = "2026-27"
TARGET_PLAYER = "Dyson Daniels"
CACHE_FILE = Path("data") / f"test_league_{SEASON}.csv"


def main():
    matches = players.find_players_by_full_name(TARGET_PLAYER)
    if not matches:
        raise ValueError(f"Could not find player: {TARGET_PLAYER}")
    player_id = matches[0]["id"]
    print(f"[OK] Found {TARGET_PLAYER} (ID: {player_id})")

    print(f"Fetching {SEASON} base stats from stats.nba.com...")
    base = LeagueDashPlayerStats(
        season=SEASON,
        per_mode_detailed="PerGame",
        timeout=30,
    ).get_data_frames()[0]

    time.sleep(1.2)

    print(f"Fetching {SEASON} hustle stats from stats.nba.com...")
    hustle = LeagueHustleStatsPlayer(
        season=SEASON,
        per_mode_time="PerGame",
        timeout=30,
    ).get_data_frames()[0]

    df = pd.merge(
        base[["PLAYER_ID", "PLAYER_NAME", "TEAM_ABBREVIATION", "GP", "MIN", "PTS", "OREB", "STL"]],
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

    CACHE_FILE.parent.mkdir(exist_ok=True)
    df.to_csv(CACHE_FILE, index=False)
    print(f"[OK] Saved {len(df)} qualifying players to {CACHE_FILE}\n")

    target_row = df[df["PLAYER_ID"] == player_id]
    print("--- TARGET PLAYER ---")
    print(target_row[["PLAYER_NAME", "TEAM_ABBREVIATION", "PTS", "OREB", "STL", "DEFLECTIONS", "EXTRA_POSS_INDEX", "EPI_RANK"]].to_string(index=False))

    print("\n--- TOP 5 EXTRA POSSESSION CREATORS ---")
    top_5 = df.sort_values("EXTRA_POSS_INDEX", ascending=False).head(5)
    print(top_5[["EPI_RANK", "PLAYER_NAME", "TEAM_ABBREVIATION", "PTS", "OREB", "STL", "EXTRA_POSS_INDEX"]].to_string(index=False))


if __name__ == "__main__":
    main()
