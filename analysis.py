"""Pure data functions for Boundary (no Streamlit code, so they are easy to test)."""
from __future__ import annotations

import pandas as pd
from sklearn.linear_model import LogisticRegression

NOT_BOWLER_WICKETS = {"run out", "retired hurt", "retired out", "obstructing the field"}


def team_table(matches: pd.DataFrame) -> pd.DataFrame:
    """Played, won, lost, no-result and win % (of decided matches) per team."""
    rows = []
    for team in sorted(set(matches.team1.dropna()) | set(matches.team2.dropna())):
        games = matches[(matches.team1 == team) | (matches.team2 == team)]
        decided = games[games.winner.fillna("") != ""]
        won = int((decided.winner == team).sum())
        rows.append({"Team": team, "Played": len(games), "Won": won,
                     "Lost": len(decided) - won, "No result": len(games) - len(decided),
                     "Win %": round(100 * won / len(decided), 1) if len(decided) else 0.0})
    cols = ["Team", "Played", "Won", "Lost", "No result", "Win %"]
    return pd.DataFrame(rows, columns=cols).sort_values(["Win %", "Won"], ascending=False)


def head_to_head(matches: pd.DataFrame, a: str, b: str) -> pd.DataFrame:
    pair = ((matches.team1 == a) & (matches.team2 == b)) | ((matches.team1 == b) & (matches.team2 == a))
    return matches[pair].sort_values("date", ascending=False)


def prepare_deliveries(raw: pd.DataFrame) -> pd.DataFrame:
    """Accept common ball-by-ball layouts and normalise them. Raises ValueError."""
    d = raw.rename(columns={"batsman": "batter", "id": "match_id"}).copy()
    required = {"match_id", "batter", "bowler", "batsman_runs", "total_runs"}
    missing = required - set(d.columns)
    if missing:
        raise ValueError("Ball-by-ball CSV is missing: " + ", ".join(sorted(missing)))
    if "is_super_over" in d.columns:
        d = d[d.is_super_over.fillna(0) == 0]
    if "inning" in d.columns:
        d = d[d.inning <= 2]
    if "extras_type" in d.columns:
        kind = d.extras_type.fillna("").astype(str).str.lower()
        wide, noball = kind.str.startswith("wide"), kind.str.startswith("noball")
        not_bowler = kind.isin(["byes", "legbyes", "penalty"])
        conceded = d.total_runs.where(~not_bowler, d.batsman_runs)
    else:
        zero = pd.Series(0, index=d.index)
        wide, noball = d.get("wide_runs", zero) > 0, d.get("noball_runs", zero) > 0
        conceded = d.total_runs - d.get("bye_runs", zero) - d.get("legbye_runs", zero) - d.get("penalty_runs", zero)
    if "dismissal_kind" in d.columns:
        kind = d.dismissal_kind.fillna("").astype(str).str.lower()
        wicket = ~kind.isin(NOT_BOWLER_WICKETS | {"", "na"})
    else:
        wicket = pd.Series(False, index=d.index)
    return d.assign(faced=(~wide).astype(int), legal=(~(wide | noball)).astype(int),
                    conceded=conceded, wicket=wicket.astype(int))


def top_batters(d: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    t = d.groupby("batter").agg(Runs=("batsman_runs", "sum"), Balls=("faced", "sum")).reset_index()
    t["Strike rate"] = (100 * t.Runs / t.Balls.where(t.Balls > 0)).round(1)
    return t.rename(columns={"batter": "Batter"}).sort_values("Runs", ascending=False).head(n)


def best_economy(d: pd.DataFrame, min_overs: int = 10, n: int = 10) -> pd.DataFrame:
    t = d.groupby("bowler").agg(balls=("legal", "sum"), Runs=("conceded", "sum"),
                                Wickets=("wicket", "sum")).reset_index()
    t = t[t.balls >= max(min_overs * 6, 1)].copy()
    t["Overs"] = (t.balls // 6).astype(str) + "." + (t.balls % 6).astype(str)
    t["Economy"] = (6 * t.Runs / t.balls).round(2)
    t = t.rename(columns={"bowler": "Bowler"}).sort_values(["Economy", "Wickets"], ascending=[True, False])
    return t[["Bowler", "Overs", "Runs", "Wickets", "Economy"]].head(n)


def _features(frame: pd.DataFrame, columns=None) -> pd.DataFrame:
    # +1 for team1 and -1 for team2, so swapping the teams mirrors the prediction.
    a, b = pd.get_dummies(frame.team1, dtype=int), pd.get_dummies(frame.team2, dtype=int)
    x = a.sub(b, fill_value=0)
    return x if columns is None else x.reindex(columns=columns, fill_value=0)


def _fit(decided: pd.DataFrame):
    mirrored = decided.rename(columns={"team1": "team2", "team2": "team1"})
    both = pd.concat([decided, mirrored], ignore_index=True)
    x = _features(both)
    model = LogisticRegression(fit_intercept=False, max_iter=1000).fit(x, both.winner == both.team1)
    return model, x.columns


def _decided(matches: pd.DataFrame) -> pd.DataFrame:
    return matches[(matches.winner == matches.team1) | (matches.winner == matches.team2)]


def win_probability(matches: pd.DataFrame, a: str, b: str) -> float | None:
    decided = _decided(matches)
    if len(decided) < 20:
        return None
    model, cols = _fit(decided)
    row = _features(pd.DataFrame({"team1": [a], "team2": [b]}), cols)
    return float(model.predict_proba(row)[0, 1])


def backtest(matches: pd.DataFrame) -> tuple[float, int, str] | None:
    """Train on earlier seasons, test on the latest one."""
    decided = _decided(matches)
    if decided.season.nunique() < 2:
        return None
    last = max(decided.season)
    train, test = decided[decided.season != last], decided[decided.season == last]
    if len(train) < 20:
        return None
    model, cols = _fit(train)
    hits = model.predict(_features(test, cols)) == (test.winner == test.team1)
    return float(hits.mean()), len(test), str(last)
