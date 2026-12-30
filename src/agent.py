import argparse
import json
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types

# Allow importing from project root whether run as `py .\src\agent.py` or `py -m src.agent`
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from main import (  # noqa: E402
    OUTPUT_DIR,
    load_league_epi,
    load_matchup_defense,
    load_on_off,
    slugify,
)

MODEL_NAME = "gemini-helium"

SYSTEM_INSTRUCTION = """
You are an NBA Front-Office Analytics Director writing concise, high-signal scouting briefs.
Rules:
1. Rely ONLY on the JSON metrics provided. Never invent games, stats, or contract details.
2. Explain WHY the numbers matter in basketball terms (extra possessions, defensive gravity, lineup impact).
3. Keep the tone sharp, analytical, and executive-ready—no fluff or generic clichés.
4. Format the output cleanly in Markdown with these exact sections:
   - # Scouting Brief: <Player Name> (<Team>) — <Season>
   - ## Archetype Verdict (2-3 sentences)
   - ## Possession-Swing Breakdown (bullet points interpreting EPI, STL, OREB, Deflections)
   - ## Defensive Gravity & On/Off Impact (bullet points interpreting Net/Def Rating swings and Diff%)
   - ## Front-Office Takeaway (1 punchy closing paragraph)
"""


def build_player_payload(player_name: str, season: str, force_refresh: bool = False) -> dict:
    df = load_league_epi(season, force_refresh=force_refresh)
    matches = df[df["PLAYER_NAME"].str.lower() == player_name.lower()]
    if matches.empty:
        raise ValueError(f"'{player_name}' not found among qualifying players for {season}.")

    target = matches.iloc[0]
    player_id = int(target["PLAYER_ID"])
    team_id = int(target["TEAM_ID"])

    on_off = load_on_off(team_id, player_id, season, force_refresh=force_refresh)
    defense = load_matchup_defense(player_id, season, force_refresh=force_refresh)

    return {
        "player": target["PLAYER_NAME"],
        "team": target["TEAM_ABBREVIATION"],
        "season": season,
        "league_context": {
            "qualifying_players": int(len(df)),
            "nba_avg_ppg": round(float(df["PTS"].mean()), 1),
            "nba_avg_epi": round(float(df["EXTRA_POSS_INDEX"].mean()), 2),
        },
        "possession_metrics": {
            "extra_possession_index": float(target["EXTRA_POSS_INDEX"]),
            "nba_epi_rank": int(target["EPI_RANK"]),
            "ppg": float(target["PTS"]),
            "steals_pg": float(target["STL"]),
            "offensive_rebounds_pg": float(target["OREB"]),
            "deflections_pg": float(target["DEFLECTIONS"]),
            "loose_balls_recovered_pg": float(target["LOOSE_BALLS_RECOVERED"]),
        },
        "on_off_impact": on_off,
        "matchup_defense": defense,
    }


def generate_scouting_report(payload: dict, model: str = MODEL_NAME) -> Path:
    load_dotenv(ROOT_DIR / ".env")
    if not os.getenv("GEMINI_API_KEY"):
        raise EnvironmentError("Missing GEMINI_API_KEY in .env file.")

    client = genai.Client()
    prompt = (
        "Generate an NBA front-office scouting brief using the following verified tracking data:\n\n"
        f"```json\n{json.dumps(payload, indent=2)}\n```"
    )

    print(f"[AI] Generating scouting report with {model}...")
    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.3,
        ),
    )

    player_slug = slugify(payload["player"])
    season_slug = payload["season"].replace("-", "_")
    report_path = OUTPUT_DIR / f"{player_slug}_scouting_report_{season_slug}.md"
    report_path.write_text(response.text, encoding="utf-8")
    return report_path


def main():
    parser = argparse.ArgumentParser(description="Generate an AI NBA Scouting Brief from live tracking data")
    parser.add_argument("--player", type=str, default="Dyson Daniels", help="Full player name")
    parser.add_argument("--season", type=str, default="2026-27", help="NBA season")
    parser.add_argument("--model", type=str, default=MODEL_NAME, help="Gemini model ID")
    parser.add_argument("--refresh", action="store_true", help="Force fresh NBA API calls")
    args = parser.parse_args()

    payload = build_player_payload(args.player, args.season, force_refresh=args.refresh)
    report_path = generate_scouting_report(payload, model=args.model)

    print(f"\n[OK] Scouting report saved to {report_path}\n")
    print(report_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
