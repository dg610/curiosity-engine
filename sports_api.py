import requests
from datetime import date

# ESPN public endpoints (no key)
# Scoreboards: site.api.espn.com/apis/site/v2/sports/{sport}/{league}/scoreboard
# Golf leaderboard: site.web.api.espn.com/apis/site/v2/sports/golf/leaderboard?league=pga
# Sources: ESPN hidden endpoints lists + examples.  :contentReference[oaicite:2]{index=2}

LEAGUE_MAP = {
    "NBA": ("basketball", "nba"),
    "NFL": ("football", "nfl"),
    "MLB": ("baseball", "mlb"),
    "NHL": ("hockey", "nhl"),
}

def _yyyymmdd(d: date) -> str:
    return d.strftime("%Y%m%d")

def fetch_team_sport_scoreboard(league_name: str, d: date):
    """
    Returns a list of games with status, teams, and scores for a given league/date.
    """
    sport, league = LEAGUE_MAP[league_name]
    url = f"https://site.api.espn.com/apis/site/v2/sports/{sport}/{league}/scoreboard"
    params = {"dates": _yyyymmdd(d)}
    r = requests.get(url, params=params, timeout=20)
    r.raise_for_status()
    data = r.json()

    games = []
    for ev in data.get("events", []):
        comp = (ev.get("competitions") or [{}])[0]
        status = ((comp.get("status") or {}).get("type") or {})
        status_text = status.get("shortDetail") or status.get("detail") or status.get("name") or ""

        competitors = comp.get("competitors", [])
        # ESPN typically provides 2 competitors: home/away
        away = next((c for c in competitors if c.get("homeAway") == "away"), None)
        home = next((c for c in competitors if c.get("homeAway") == "home"), None)

        def team_name(c):
            if not c:
                return ""
            t = c.get("team") or {}
            return t.get("displayName") or t.get("name") or ""

        def score(c):
            if not c:
                return ""
            return c.get("score") or ""

        games.append({
            "status": status_text,
            "away": team_name(away),
            "home": team_name(home),
            "away_score": score(away),
            "home_score": score(home),
        })

    return games

def fetch_pga_leaderboard():
    """
    Returns top leaderboard rows (player, score, thru) from ESPN PGA endpoint.
    Endpoint example: https://site.web.api.espn.com/apis/site/v2/sports/golf/leaderboard?league=pga :contentReference[oaicite:3]{index=3}
    """
    url = "https://site.web.api.espn.com/apis/site/v2/sports/golf/leaderboard"
    params = {"league": "pga"}
    r = requests.get(url, params=params, timeout=20)
    r.raise_for_status()
    data = r.json()

    # Structure can vary; try common paths
    athletes = []
    # Many responses contain "leaders" or "leaderboard"
    lb = data.get("leaderboard") or data
    entries = lb.get("leaders") or lb.get("entries") or lb.get("athletes") or []

    for e in entries:
        athlete = e.get("athlete") or {}
        name = athlete.get("displayName") or athlete.get("shortName") or ""
        score = e.get("score") or e.get("total") or e.get("displayValue") or ""
        thru = e.get("thru") or e.get("holesCompleted") or e.get("currentRound") or ""
        athletes.append({
            "player": name,
            "score": score,
            "thru": thru
        })

    return athletes