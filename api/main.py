import os
import sqlite3
from contextlib import closing

from fastapi import FastAPI, HTTPException, Query

DB_PATH = os.path.join(os.path.dirname(__file__), 'acc.db')
app = FastAPI(title='ACC Reality Check API',
              description='ACC men\'s basketball: Torvik ratings joined to ESPN results.')

def query(sql, params=()):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(sql, params).fetchall()]

# one row per ACC team: newest full Torvik rating plus our own record from team_games
SUMMARY = """
    WITH latest AS (
        SELECT * FROM ratings
        WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM ratings WHERE adjoe IS NOT NULL)
    ),
    rec AS (
        SELECT team_id, COUNT(*) AS games, SUM(margin > 0) AS wins,
               SUM(margin < 0) AS losses, ROUND(AVG(margin), 1) AS avg_margin
        FROM team_games GROUP BY team_id
    )
    SELECT t.torvik_name AS team,
           l.record AS torvik_record,
           ROUND(l.adjoe, 1) AS adj_offense,
           ROUND(l.adjde, 1) AS adj_defense,
           ROUND(l.adjoe - l.adjde, 1) AS efficiency_margin,
           ROUND(l.barthag, 4) AS barthag,
           rec.games AS games_in_database,
           rec.wins, rec.losses,
           ROUND(1.0 * rec.wins / rec.games, 3) AS win_pct,
           rec.avg_margin
    FROM teams t
    JOIN latest l ON l.team = t.torvik_name
    LEFT JOIN rec ON rec.team_id = t.espn_id
    WHERE t.is_acc = 1
"""

# allowed sort columns for /leaders: name -> (column, SQL direction)
LEADER_STATS = {
    'barthag': ('barthag', 'DESC'),
    'efficiency_margin': ('efficiency_margin', 'DESC'),
    'adj_offense': ('adj_offense', 'DESC'),
    'adj_defense': ('adj_defense', 'ASC'),      # lower is better
    'win_pct': ('win_pct', 'DESC'),
    'avg_margin': ('avg_margin', 'DESC'),
}

def find_team(name):
    rows = query('SELECT espn_id, torvik_name FROM teams WHERE lower(torvik_name) = lower(?) AND is_acc = 1', (name,))
    if not rows:
        raise HTTPException(status_code=404, detail=f'no ACC team named {name}')
    return rows[0]

@app.get('/')
def root():
    return {'routes': ['/teams', '/teams/{name}', '/teams/{name}/games',
                       '/leaders?stat=barthag&limit=10', '/scorers']}

@app.get('/teams')
def list_teams():
    return query(SUMMARY + ' ORDER BY barthag DESC')

@app.get('/teams/{name}')
def one_team(name: str):
    team = find_team(name)
    return query(SUMMARY + ' AND t.espn_id = ?', (team['espn_id'],))[0]

@app.get('/teams/{name}/games')
def team_games(name: str):
    team = find_team(name)
    return query("""
        SELECT g.game_date_et AS date,
               CASE WHEN g.home_id = tg.team_id THEN 'home' ELSE 'away' END AS location,
               g.neutral_site,
               o.espn_name AS opponent,
               tg.points_for, tg.points_against, tg.margin
        FROM team_games tg
        JOIN games g ON g.game_id = tg.game_id
        JOIN teams o ON o.espn_id = tg.opp_id
        WHERE tg.team_id = ?
        ORDER BY g.game_date_et, g.game_id
    """, (team['espn_id'],))

@app.get('/leaders')
def leaders(stat: str = 'barthag', limit: int = Query(10, ge=1, le=18)):
    if stat not in LEADER_STATS:
        raise HTTPException(status_code=400,
                            detail=f'stat must be one of {sorted(LEADER_STATS)}')
    column, direction = LEADER_STATS[stat]          # safe: taken from the dictionary, not from the caller
    return query(f'SELECT * FROM ({SUMMARY}) ORDER BY {column} {direction} LIMIT ?', (limit,))

@app.get('/scorers')
def scorers():
    return query("""
        WITH pts AS (
            SELECT team_id, player_name, SUM(points) AS points, COUNT(*) AS games_played
            FROM player_games GROUP BY team_id, player_name
        ),
        tot AS (
            SELECT team_id, SUM(points_for) AS team_points
            FROM team_games
            WHERE game_id IN (SELECT DISTINCT game_id FROM player_games)
            GROUP BY team_id
        ),
        ranked AS (
            SELECT *, ROW_NUMBER() OVER (PARTITION BY team_id ORDER BY points DESC) AS rn FROM pts
        )
        SELECT t.torvik_name AS team, r.player_name AS leading_scorer, r.games_played,
               r.points, ROUND(1.0 * r.points / r.games_played, 1) AS points_per_game,
               ROUND(100.0 * r.points / tot.team_points, 1) AS share_of_team_points
        FROM ranked r
        JOIN tot ON tot.team_id = r.team_id
        JOIN teams t ON t.espn_id = r.team_id
        WHERE r.rn = 1 AND t.is_acc = 1
        ORDER BY share_of_team_points DESC
    """)
