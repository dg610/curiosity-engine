import pandas as pd
from datetime import date
from sports_api import fetch_team_sport_scoreboard, fetch_pga_leaderboard

import streamlit as st
import yfinance as yf
from datetime import datetime
from engine_core import run_topic

st.set_page_config(page_title="Curiosity Engine", layout="wide")

st.title("Curiosity Engine")
st.caption("Bloomberg-lite: live markets + briefings for markets, sports, and curiosity.")

# -----------------------------
# Sidebar (controls)
# -----------------------------
with st.sidebar:
    st.header("Dashboard Controls")
    max_articles = st.slider("Max articles", 5, 15, 8, 1)
    briefing_style = st.selectbox("Briefing style", ["Concise", "Analytical", "Deep Dive"])
    st.divider()
    st.caption("These controls now affect all tabs.")

# -----------------------------
# Live market snapshot helpers
# -----------------------------
@st.cache_data(ttl=60)
def get_index_snapshot(ticker: str):
    data = yf.Ticker(ticker).history(period="5d")
    if data is None or data.empty or "Close" not in data:
        return None
    close = data["Close"].dropna()
    if len(close) < 1:
        return None
    last = float(close.iloc[-1])
    prev = float(close.iloc[-2]) if len(close) >= 2 else last
    chg = last - prev
    chg_pct = (chg / prev * 100.0) if prev != 0 else 0.0
    return last, chg, chg_pct

def fmt_num(x: float) -> str:
    return f"{x:,.2f}"

# -----------------------------
# Tabs
# -----------------------------
tab_live, tab_markets, tab_sports, tab_curiosity = st.tabs(
    ["📊 Live Markets", "📈 Markets Briefing", "🏈 Sports", "🧠 Curiosity"]
)

# -----------------------------
# Live Markets tab
# -----------------------------
with tab_live:
    st.subheader("Live Market Snapshot")

    colr1, colr2 = st.columns([1, 4])
    with colr1:
        if st.button("Refresh now"):
            st.cache_data.clear()
    with colr2:
        st.caption("Auto-refresh ~60s (cached). Use Refresh if you want an instant update.")

    col_a, col_b, col_c = st.columns([1, 1, 2])

    spx = get_index_snapshot("^GSPC")
    ixic = get_index_snapshot("^IXIC")

    with col_a:
        if spx:
            last, chg, chg_pct = spx
            st.metric("S&P 500", fmt_num(last), f"{chg:+.2f} ({chg_pct:+.2f}%)")
        else:
            st.metric("S&P 500", "—", "data unavailable")

    with col_b:
        if ixic:
            last, chg, chg_pct = ixic
            st.metric("Nasdaq", fmt_num(last), f"{chg:+.2f} ({chg_pct:+.2f}%)")
        else:
            st.metric("Nasdaq", "—", "data unavailable")

    with col_c:
        st.caption(f"Last refreshed: {datetime.now().strftime('%Y-%m-%d %I:%M:%S %p')}")

# -----------------------------
# Markets tab
# -----------------------------
with tab_markets:
    st.subheader("Markets Briefing")

    if "markets_last_result" not in st.session_state:
        st.session_state.markets_last_result = None
    if "markets_last_topic" not in st.session_state:
        st.session_state.markets_last_topic = ""

    topic = st.text_input(
        "Enter a markets topic (e.g., NVIDIA earnings, Fed rates, private credit):",
        value=st.session_state.markets_last_topic,
        key="markets_topic_input",
    )

    c1, c2, c3 = st.columns([1, 1, 3])
    with c1:
        run = st.button("Generate", key="run_markets")
    with c2:
        clear = st.button("Clear", key="clear_markets")
    with c3:
        st.caption("Tip: specific searches perform best (e.g., “NVDA guidance GTC”).")

    if clear:
        st.session_state.markets_last_result = None
        st.session_state.markets_last_topic = ""
        st.rerun()

    if run:
        if not topic.strip():
            st.warning("Please enter a topic.")
        else:
            st.session_state.markets_last_topic = topic.strip()
            with st.spinner("Fetching sources + generating briefing..."):
                result = run_topic(topic.strip(), mode="markets", max_articles=max_articles, style=briefing_style)
                st.session_state.markets_last_result = result

    if st.session_state.markets_last_result:
        st.divider()
        st.markdown(st.session_state.markets_last_result)

# -----------------------------
# Sports tab
# -----------------------------
with tab_sports:
    st.subheader("Sports Terminal")

    league = st.selectbox("League", ["NBA", "NFL", "MLB", "NHL", "PGA"], index=0)

    if league != "PGA":
        d = st.date_input("Date", value=date.today())
        if st.button("Load Scores / Schedule", key="load_scores"):
            with st.spinner("Fetching scoreboard..."):
                games = fetch_team_sport_scoreboard(league, d)

            if not games:
                st.info("No games found for that date.")
            else:
                df = pd.DataFrame(games)
                # Friendly column order
                df = df[["status", "away", "away_score", "home", "home_score"]]
                st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        if st.button("Load PGA Leaderboard", key="load_pga"):
            with st.spinner("Fetching leaderboard..."):
                rows = fetch_pga_leaderboard()

            if not rows:
                st.info("No leaderboard data found right now.")
            else:
                df = pd.DataFrame(rows).head(25)
                st.dataframe(df, use_container_width=True, hide_index=True)
                st.caption("Top 25 shown.")

# -----------------------------
# Curiosity tab
# -----------------------------
with tab_curiosity:
    st.subheader("Curiosity Briefing")

    if "curiosity_last_result" not in st.session_state:
        st.session_state.curiosity_last_result = None
    if "curiosity_last_topic" not in st.session_state:
        st.session_state.curiosity_last_topic = ""

    topic = st.text_input(
        "Enter a question or topic (e.g., How do tariffs affect inflation?):",
        value=st.session_state.curiosity_last_topic,
        key="curiosity_topic_input",
    )

    c1, c2, c3 = st.columns([1, 1, 3])
    with c1:
        run = st.button("Generate", key="run_curiosity")
    with c2:
        clear = st.button("Clear", key="clear_curiosity")
    with c3:
        st.caption("Tip: questions work great (e.g., “Why do bond yields rise?”).")

    if clear:
        st.session_state.curiosity_last_result = None
        st.session_state.curiosity_last_topic = ""
        st.rerun()

    if run:
        if not topic.strip():
            st.warning("Please enter a topic.")
        else:
            st.session_state.curiosity_last_topic = topic.strip()
            with st.spinner("Fetching sources + generating curiosity briefing..."):
                result = run_topic(topic.strip(), mode="curiosity", max_articles=max_articles, style=briefing_style)
                st.session_state.curiosity_last_result = result

    if st.session_state.curiosity_last_result:
        st.divider()
        st.markdown(st.session_state.curiosity_last_result)