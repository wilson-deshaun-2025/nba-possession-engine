\# NBA Possession-Swing \& Defensive Gravity Engine



A Python data pipeline and grounded AI scouting agent that quantifies perimeter defensive impact and possession creation beyond the traditional box score—starting with Atlanta Hawks guard \*\*Dyson Daniels\*\* and scalable to any player in the NBA.



!\[Dyson Daniels Extra Possession Index vs. NBA](outputs/dyson\_daniels\_epi\_2026\_27.png)



\## Why This Project Exists

Traditional box scores undervalue low-usage, high-disruption archetypes. Using live NBA tracking data (`nba\_api`), this engine calculates a league-wide \*\*Extra Possession Index (EPI)\*\*, pairs it with \*\*Advanced On/Off Net Rating splits\*\* and \*\*Matchup Defense Diff%\*\*, generates publication-ready outlier visuals, and synthesizes the verified JSON into an executive front-office scouting brief using the Gemini API.



\### Extra Possession Index (EPI) Formula

$$\\text{EPI} = \\text{STL} + \\text{OREB} + (0.5 \\times \\text{Loose Balls Recovered}) + (0.25 \\times \\text{Deflections})$$



\## Key Features

\- \*\*Scalable League-Wide Pipeline (`main.py`):\*\* Pulls and caches `LeagueDashPlayerStats`, `LeagueHustleStatsPlayer`, `TeamPlayerOnOffSummary` (Advanced), and `LeagueDashPtDefend` locally to respect `stats.nba.com` rate limits.

\- \*\*Automated Outlier Visuals:\*\* Generates 300 DPI `matplotlib` scatter plots comparing any qualifying player (10+ GP, 20+ MPG) against league averages and Top 5 possession creators.

\- \*\*Grounded AI Scouting Agent (`src/agent.py`):\*\* Passes deterministic, Python-computed JSON metrics to the Gemini API (`google-genai`) to generate structured Markdown front-office scouting reports in `outputs/`.



\## Security \& AI Architecture

Built with secure-by-design practices aligned with the \*\*OWASP Top 10 for LLM Applications\*\*:

\- \*\*Deterministic Grounding:\*\* All statistical calculations happen in Python before the LLM is invoked, mitigating hallucinated metrics.

\- \*\*Minimal Agency:\*\* The LLM has no direct network, file-system, or shell execution tools—it strictly synthesizes structured read-only JSON.

\- \*\*Secrets Management:\*\* API credentials are loaded at runtime from a local `.env` file excluded via `.gitignore`.



\## Quick Start

1\. Clone and enter the repository:

&#x20;  `git clone \[https://github.com/wilson-deshaun-2025/nba-possession-engine.git](https://github.com/wilson-deshaun-2025/nba-possession-engine.git) \&\& cd nba-possession-engine`

2\. Create and activate a virtual environment:

&#x20;  `py -m venv .venv \&\& .\\.venv\\Scripts\\Activate.ps1`

3\. Install dependencies:

&#x20;  `pip install -r requirements.txt`

4\. Run the CLI for any qualifying NBA player:

&#x20;  `py .\\main.py --player "Dyson Daniels"`

5\. \*(Optional)\* Generate an AI scouting brief (requires `GEMINI\_API\_KEY` in `.env`):

&#x20;  `py .\\src\\agent.py --player "Dyson Daniels"`



\### CLI Flags

\- `--player "Player Name"` — Target any qualifying NBA player (default: `Dyson Daniels`).

\- `--season "2026-27"` — Target a specific NBA season.

\- `--refresh` — Bypass local CSV cache and pull fresh data from `stats.nba.com`.

\- `--no-chart` — Print terminal metrics only (`main.py`).

