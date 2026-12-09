from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

import analysis

BASE = Path(__file__).parent
DATA = BASE / "data"
USERS_FILE = BASE / "users.json"
TEAMS = ["Chennai Super Kings", "Mumbai Indians", "Royal Challengers Bengaluru", "Kolkata Knight Riders", "Rajasthan Royals", "Sunrisers Hyderabad", "Delhi Capitals", "Punjab Kings", "Gujarat Titans", "Lucknow Super Giants"]
COLORS = ["#00D4B4", "#FFB84D", "#FF6688", "#8B7CFF", "#54A8FF", "#FF8B54", "#41D39E", "#E7E65B", "#B57BFF", "#52D1E8"]

st.set_page_config(page_title="Boundary | IPL Stats", page_icon="🏏", layout="wide", initial_sidebar_state="expanded")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
:root{--bg:#080e1b;--panel:#111a2b;--line:#243148;--muted:#91a0b8;--mint:#00d4b4;--orange:#ffb84d}
.stApp{background:radial-gradient(ellipse at 85% -10%,#16313c 0,transparent 34%),var(--bg);color:#eef3fa;font-family:'DM Sans',sans-serif}
h1,h2,h3,.brand{font-family:'Space Grotesk',sans-serif!important;letter-spacing:-.04em}
[data-testid="stSidebar"]{background:#0c1423;border-right:1px solid var(--line)}
[data-testid="stMetric"]{background:linear-gradient(145deg,#141f31,#101827);border:1px solid var(--line);border-radius:16px;padding:18px 20px}
[data-testid="stMetricLabel"]{color:#91a0b8}
[data-testid="stMetricValue"]{font-family:'Space Grotesk',sans-serif;color:#f3f6fc}
.hero{padding:27px 32px;border:1px solid #294153;border-radius:22px;background:linear-gradient(115deg,rgba(0,212,180,.12),rgba(17,26,43,.92) 47%,rgba(255,184,77,.08));margin:0 0 23px;position:relative;overflow:hidden}
.hero:after{content:'🏏';position:absolute;right:42px;top:9px;font-size:72px;opacity:.14;transform:rotate(-16deg)}
.eyebrow{font-size:12px;text-transform:uppercase;letter-spacing:.17em;color:var(--mint);font-weight:700}
.hero h1{font-size:40px;margin:8px 0 4px}.hero p{color:#aab7ca;margin:0}
.section-title{font:600 20px 'Space Grotesk';margin:10px 0 4px}
.auth-wrap{max-width:470px;margin:7vh auto 0;background:linear-gradient(145deg,#142235,#0f1727);border:1px solid #2a3d52;border-radius:24px;padding:34px 38px}
.auth-logo{font:700 23px 'Space Grotesk';color:#f2f6ff}.auth-logo span{color:var(--mint)}
div.stButton>button{border-radius:10px;font-weight:700}
.stTabs [data-baseweb="tab-list"]{gap:12px;border-bottom:1px solid var(--line)}
.stTabs [data-baseweb="tab"]{height:46px}
</style>""", unsafe_allow_html=True)

def read_users():
    if not USERS_FILE.exists(): return {}
    try: return json.loads(USERS_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError): return {}

def save_users(users):
    USERS_FILE.write_text(json.dumps(users, indent=2), encoding="utf-8")

def pw_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 240_000).hex()
    return {"salt": salt, "hash": digest}

def check_password(password, record):
    return hmac.compare_digest(pw_hash(password, record["salt"])["hash"], record["hash"])

def auth_page():
    _, center, _ = st.columns([1, 2.15, 1])
    with center:
        st.markdown('<div class="auth-wrap"><div class="auth-logo">BOUNDARY<span>.</span></div><div class="eyebrow" style="margin-top:25px">YOUR IPL, IN NUMBERS</div><h1 style="font-size:34px;margin:8px 0">Welcome to the pavilion</h1><p style="color:#aab7ca">Sign in to explore every season, player and turning point.</p></div>', unsafe_allow_html=True)
        tab_in, tab_up = st.tabs(["Sign in", "Create account"])
        with tab_in:
            with st.form("login"):
                email = st.text_input("Email address", placeholder="you@example.com")
                password = st.text_input("Password", type="password", placeholder="Your password")
                submit = st.form_submit_button("Enter the pavilion  →", use_container_width=True, type="primary")
            if submit:
                record = read_users().get(email.strip().lower())
                if record and check_password(password, record):
                    st.session_state.update(authenticated=True, user=record["name"]); st.rerun()
                st.error("Those details didn’t match. Try again or create an account.")
            st.caption("Demo mode: create an account with any email to get started.")
        with tab_up:
            with st.form("register"):
                name = st.text_input("Your name", placeholder="Alex Morgan")
                email = st.text_input("Email address", placeholder="you@example.com", key="reg_email")
                password = st.text_input("Create a password", type="password", key="reg_pw", help="Use at least 8 characters.")
                confirm = st.text_input("Confirm password", type="password")
                submit = st.form_submit_button("Create your free account  →", use_container_width=True, type="primary")
            if submit:
                users = read_users(); key = email.strip().lower()
                if not name.strip() or "@" not in key: st.error("Enter your name and a valid email address.")
                elif len(password) < 8: st.error("Choose a password with at least 8 characters.")
                elif password != confirm: st.error("The passwords don’t match.")
                elif key in users: st.error("An account with that email already exists.")
                else:
                    users[key] = {"name": name.strip(), **pw_hash(password)}; save_users(users)
                    st.session_state.update(authenticated=True, user=name.strip()); st.rerun()

def load_data():
    uploaded = st.session_state.get("uploaded_matches")
    if uploaded is not None:
        return pd.read_csv(uploaded), True
    return pd.read_csv(DATA / "matches.csv"), False

def style_chart(fig, height=350):
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return fig

def teams_view(matches, team_filter):
    table = analysis.team_table(matches)
    if table.empty:
        st.info("No matches for this season."); return
    fig = px.bar(table, x="Win %", y="Team", orientation="h", color_discrete_sequence=["#00d4b4"], template="plotly_dark")
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(style_chart(fig), use_container_width=True)
    if team_filter != "All teams": table = table[table.Team == team_filter]
    st.dataframe(table, use_container_width=True, hide_index=True)
    st.caption("Win % counts decided matches only.")

def head_to_head_view(matches):
    teams = sorted(set(matches.team1.dropna()) | set(matches.team2.dropna()))
    if len(teams) < 2:
        st.info("At least two teams are needed."); return
    c1, c2 = st.columns(2)
    a = c1.selectbox("First team", teams, key="h2h_a")
    b = c2.selectbox("Second team", [t for t in teams if t != a], key="h2h_b")
    games = analysis.head_to_head(matches, a, b)
    if games.empty:
        st.info("These teams have no matches in this selection."); return
    m1, m2, m3 = st.columns(3)
    m1.metric(f"{a} wins", int((games.winner == a).sum()))
    m2.metric(f"{b} wins", int((games.winner == b).sum()))
    m3.metric("Matches", len(games))
    st.dataframe(games[["date", "venue", "winner"]], use_container_width=True, hide_index=True)

def players_view(balls_file, matches, season, team_filter):
    if balls_file is None:
        st.info("Upload a ball-by-ball CSV in the sidebar to see top run-scorers and best economy bowlers."); return
    try:
        balls_file.seek(0)
        balls = analysis.prepare_deliveries(pd.read_csv(balls_file))
    except ValueError as error:
        st.error(str(error)); return
    if season != "All seasons":
        id_col = next((c for c in ("id", "match_id") if c in matches.columns), None)
        if id_col is None:
            st.warning("Your matches CSV has no id / match_id column, so player stats can’t be filtered by season. Choose “All seasons”."); return
        balls = balls[balls.match_id.isin(matches.loc[matches.season == season, id_col])]
    batting, bowling = balls, balls
    if team_filter != "All teams":
        if {"batting_team", "bowling_team"} <= set(balls.columns):
            batting, bowling = balls[balls.batting_team == team_filter], balls[balls.bowling_team == team_filter]
        else:
            st.caption("No batting_team / bowling_team columns, so the team filter is not applied here.")
    if balls.empty:
        st.info("No deliveries for these filters."); return
    min_overs = st.slider("Minimum overs for economy ranking", 1, 50, 10)
    left, right = st.columns(2)
    with left:
        st.markdown('<div class="section-title">🧡 Top run-scorers</div>', unsafe_allow_html=True)
        st.dataframe(analysis.top_batters(batting), use_container_width=True, hide_index=True)
    with right:
        st.markdown('<div class="section-title">💜 Best economy bowlers</div>', unsafe_allow_html=True)
        st.dataframe(analysis.best_economy(bowling, min_overs), use_container_width=True, hide_index=True)

def predictor_view(matches):
    teams = sorted(set(matches.team1.dropna()) | set(matches.team2.dropna()))
    if len(teams) < 2:
        st.info("At least two teams are needed."); return
    c1, c2 = st.columns(2)
    a = c1.selectbox("Team A", teams, key="pred_a")
    b = c2.selectbox("Team B", [t for t in teams if t != a], key="pred_b")
    chance = analysis.win_probability(matches, a, b)
    if chance is None:
        st.info("At least 20 decided matches are needed to train the model."); return
    m1, m2 = st.columns(2)
    m1.metric(a, f"{chance:.0%}")
    m2.metric(b, f"{1 - chance:.0%}")
    st.progress(chance)
    result = analysis.backtest(matches)
    if result:
        accuracy, count, last = result
        st.caption(f"Backtest: {accuracy:.0%} correct on {count} matches from {last}, trained on the other seasons. A coin toss scores about 50%.")
    st.caption("Logistic regression on past results across all seasons. A learning demo, not a betting guide.")

def dashboard():
    with st.sidebar:
        st.markdown('<div class="auth-logo">BOUNDARY<span>.</span></div>', unsafe_allow_html=True)
        st.caption("IPL STATS ANALYSER")
        st.markdown("---")
        st.write(f"👋  **{st.session_state.get('user','Fan')}**")
        if st.button("Sign out", use_container_width=True):
            st.session_state.clear(); st.rerun()
        st.markdown("---")
        st.markdown("**DATA SOURCE**")
        up = st.file_uploader("Upload matches CSV", type="csv", help="Expected columns: season, team1, team2, winner, venue, date")
        if up: st.session_state.uploaded_matches = up
        elif "uploaded_matches" in st.session_state: del st.session_state.uploaded_matches
        if up: st.success("Custom data loaded")
        else: st.caption("Showing the included sample dataset.")
        balls_file = st.file_uploader("Upload ball-by-ball CSV", type="csv", help="Needed for player stats: match_id, batter, bowler, batsman_runs, total_runs")

    matches, custom = load_data()
    required = {"season", "team1", "team2", "winner", "venue", "date"}
    missing = required - set(matches.columns)
    if missing:
        st.error("CSV is missing required columns: " + ", ".join(sorted(missing))); return
    matches["season"] = matches["season"].astype(str)
    seasons = sorted(matches.season.unique(), reverse=True)
    st.markdown('<div class="hero"><div class="eyebrow">THE IPL, THROUGH THE NUMBERS</div><h1>Every over tells a story.</h1><p>Your front-row seat to the stats, streaks and standout performances.</p></div>', unsafe_allow_html=True)
    c1,c2,c3 = st.columns([1.5,1.5,2])
    with c1: season = st.selectbox("SEASON", ["All seasons"] + seasons)
    with c2: team_filter = st.selectbox("TEAM", ["All teams"] + sorted(set(matches.team1.dropna()) | set(matches.team2.dropna())))
    df = matches.copy()
    if season != "All seasons": df = df[df.season == season]
    if team_filter != "All teams": df = df[(df.team1 == team_filter) | (df.team2 == team_filter)]
    wins = df[df.winner.notna() & (df.winner != "")]
    total = len(df); played = len(wins); venues = df.venue.nunique()
    with c3: st.markdown(f"<div style='text-align:right;color:#91a0b8;padding-top:27px'>📡  {'Your uploaded data' if custom else 'Curated sample dataset'}  ·  {total} matches</div>", unsafe_allow_html=True)
    overview, teams_tab, h2h_tab, players_tab, predict_tab = st.tabs(["📊 Overview", "🏆 Team win %", "⚔️ Head to head", "🏏 Players", "🔮 Predictor"])
    with overview:
        m1,m2,m3,m4 = st.columns(4)
        m1.metric("MATCHES", f"{total:,}", "in your selection")
        m2.metric("DECIDED", f"{played:,}", f"{(played/max(total,1)*100):.0f}% with a result")
        m3.metric("TEAMS", f"{len(set(df.team1.dropna())|set(df.team2.dropna()))}", "on the field")
        m4.metric("VENUES", f"{venues}", "across the league")
        left,right=st.columns([1.25,1])
        with left:
            st.markdown('<div class="section-title">🏆 Wins by team</div>',unsafe_allow_html=True)
            if played:
                counts=wins.winner.value_counts().rename_axis("Team").reset_index(name="Wins")
                fig=px.bar(counts,x="Wins",y="Team",orientation="h",color="Wins",color_continuous_scale=["#254957","#00d4b4"],template="plotly_dark")
                fig.update_layout(height=350,margin=dict(l=0,r=0,t=10,b=0),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",coloraxis_showscale=False,yaxis={"categoryorder":"total ascending"})
                st.plotly_chart(fig,use_container_width=True)
            else: st.info("No decided matches for these filters.")
        with right:
            st.markdown('<div class="section-title">📍 Matches by venue</div>',unsafe_allow_html=True)
            vc=df.venue.value_counts().head(7).rename_axis("Venue").reset_index(name="Matches")
            if not vc.empty:
                fig=px.pie(vc,values="Matches",names="Venue",hole=.68,color_discrete_sequence=COLORS,template="plotly_dark")
                fig.update_layout(height=350,margin=dict(l=0,r=0,t=10,b=0),paper_bgcolor="rgba(0,0,0,0)",legend=dict(font=dict(size=10)))
                st.plotly_chart(fig,use_container_width=True)
        st.markdown('<div class="section-title">📈 Season by season</div>',unsafe_allow_html=True)
        trend=matches.groupby("season").size().rename("Matches").reset_index()
        fig=px.area(trend,x="season",y="Matches",markers=True,color_discrete_sequence=["#00d4b4"],template="plotly_dark")
        fig.update_traces(line_width=3,fillcolor="rgba(0,212,180,.12)",marker_size=7)
        fig.update_layout(height=270,margin=dict(l=0,r=0,t=10,b=0),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",xaxis_title="Season",yaxis_title="Matches played")
        st.plotly_chart(fig,use_container_width=True)
        a,b=st.columns(2)
        with a:
            st.markdown('<div class="section-title">🔥 The form table</div>',unsafe_allow_html=True)
            table=wins.winner.value_counts().head(8).rename_axis("Team").reset_index(name="Wins")
            table.index=table.index+1; st.dataframe(table,use_container_width=True,hide_index=True)
        with b:
            st.markdown('<div class="section-title">🗓️ Latest fixtures</div>',unsafe_allow_html=True)
            recent=df.sort_values("date",ascending=False).head(6)[["date","team1","team2","winner"]].copy()
            recent.columns=["Date","Home","Away","Winner"]; st.dataframe(recent,use_container_width=True,hide_index=True)
        st.download_button("⬇️ Download these matches", df.to_csv(index=False), "filtered_matches.csv", "text/csv")
    season_matches = matches if season == "All seasons" else matches[matches.season == season]
    with teams_tab: teams_view(season_matches, team_filter)
    with h2h_tab: head_to_head_view(season_matches)
    with players_tab: players_view(balls_file, matches, season, team_filter)
    with predict_tab: predictor_view(matches)
    st.caption("Boundary · IPL Stats Analyser  |  Sample results are illustrative and included for exploration.")

if "authenticated" not in st.session_state: st.session_state.authenticated=False
if st.session_state.authenticated: dashboard()
else: auth_page()
