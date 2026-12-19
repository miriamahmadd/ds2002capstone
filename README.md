# ACC Reality Check

DS2002 Capstone, Fall 2026.
Miriam Ahmad

**Research Question:** Do ACC men's basketball records match how teams have actually played? We join Barttorvik-style team ratings ("Torvik") to ESPN game results, load both into SQLite, answer six questions with SQL, and publish the results through a small API.

**Presentation video (8 minutes or less):** (https://drive.google.com/file/d/111JEb6_5YcmV9GvLSdxYMBHD8nLWOFxv/view?usp=sharing)

## Data sources

| Source | URL |
|---|---|
| Torvik team ratings (CSV) | https://raw.githubusercontent.com/miriamahmadd/ds2002capstone/refs/heads/main/2027_team_results.csv |
| ESPN scoreboard (JSON) | https://site.web.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/scoreboard |
| ESPN game summaries (JSON) | https://site.web.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/summary |

## How to run the notebook
Run the file `capstone_final_notebook.ipynb` top to bottom.

## Database: `acc.db`

SQLite database with six tables. Each table has a unique index on the key shown.

| Table | Contents | Key |
|---|---|---|
| `teams` | `espn_id`, `espn_name`, `torvik_name`, `is_acc` (1 = ACC member; `torvik_name` is blank for unrated, non-Division I teams) | `espn_id` |
| `team_crosswalk` | `espn_id`, `source` (`espn` or `torvik`), `spelling`: every spelling of a team and the team it belongs to | `espn_id`, `source`, `spelling` |
| `ratings` | `snapshot_date` plus the Torvik columns (`team`, `conf`, `rank`, `barthag`, `adjoe`, `adjde`, `record`, and the rest of the file): Torvik values on each day they were downloaded | `snapshot_date`, `team` |
| `games` | `game_id`, `game_date_et` (Eastern date derived from the UTC start time), `start_utc`, home and away ESPN id, ESPN name, Torvik name and score, `neutral_site`, `completed` | `game_id` |
| `team_games` | One row per team per game: `points_for`, `points_against`, `margin`, box score totals (`fgm`, `fga`, `tpm`, `tpa`, `ftm`, `fta`, `oreb`, `reb`, `ast`, `stl`, `blk`, `tov`) and estimated `possessions` | `game_id`, `team_id` |
| `player_games` | One row per player per game: `minutes`, `points`, `rebounds`, `assists`, `steals`, `blocks`, `turnovers` | `game_id`, `team_id`, `player_name` |

## Live API

https://miriamzahmad.pythonanywhere.com


| Route | Returns |
|---|---|
| `/` | List of routes |
| `/teams` | All 18 ACC teams: newest Torvik rating, our record, win percentage and average margin, sorted by Barthag |
| `/teams/{name}` | One ACC team (for example `/teams/duke`); 404 if the name is not an ACC team |
| `/teams/{name}/games` | That team's games in date order: date, home or away, neutral site, opponent, points for and against, margin |
| `/leaders?stat=barthag&limit=10` | ACC teams ranked by one stat. `stat` is one of `barthag`, `efficiency_margin`, `adj_offense`, `adj_defense` (lower is better), `win_pct`, `avg_margin`. `limit` is 1 to 18. An unknown `stat` returns 400 |
| `/scorers` | Each ACC team's leading scorer, with games played, points, points per game and share of team points |

## Reflection Questions

Found at the bottom of the `capstone_final_notebook.ipynb` notebook.
