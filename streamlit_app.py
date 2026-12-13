from pathlib import Path

import pandas as pd
import streamlit as st


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
FIRST_YEAR = 1971
LAST_YEAR = 2026

st.set_page_config(page_title="Bird & Zulu ODI Numbers", page_icon="🏏", layout="wide")
st.markdown(
    """
    <style>
    .stApp { background: #f5f7f8; color: #12212b; }
    [data-testid="stHeader"] { background: rgba(245,247,248,.92); }
    [data-testid="stSidebar"] { background: #eef2f3; border-right: 1px solid #dce4e7; }
    .block-container { padding-top: 1.2rem; padding-bottom: 2.5rem; max-width: 1500px; }
    .hero {
        background: linear-gradient(115deg, #102d3a 0%, #194b50 65%, #23745f 100%);
        border-radius: 18px; padding: 1.45rem 1.7rem; margin: 0 0 1.2rem 0;
        color: #f6fbfa; box-shadow: 0 8px 24px rgba(16,45,58,.14);
    }
    .hero-eyebrow { color: #a9d9c8; font-size: .72rem; font-weight: 700; letter-spacing: .14em; }
    .hero-title { font-size: 2rem; line-height: 1.15; font-weight: 750; margin: .25rem 0 .45rem; }
    .hero-copy { color: #d2e3e1; font-size: .98rem; margin: 0; }
    [data-testid="stMetric"] {
        background: #fff; border: 1px solid #e0e7e9; padding: .85rem 1rem;
        border-radius: 14px; box-shadow: 0 2px 8px rgba(15,43,52,.04);
    }
    [data-testid="stMetricLabel"] { color: #63757e; }
    h2, h3 { color: #183641; }
    div[data-testid="stDataFrame"] { border: 1px solid #e0e7e9; border-radius: 12px; overflow: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Loading ODI scorecards…")
def load_data():
    matches = pd.read_csv(DATA / "odi_Matches_Data.csv", low_memory=False)
    batting = pd.read_csv(DATA / "odi_Batting_Card.csv", low_memory=False)
    bowling = pd.read_csv(DATA / "odi_Bowling_Card.csv", low_memory=False)
    players = pd.read_csv(DATA / "players_info.csv", low_memory=False)
    afg_bat = pd.read_csv(DATA / "source_backfill/afghanistan_batting_scorecards.csv")
    afg_bowl = pd.read_csv(DATA / "source_backfill/afghanistan_bowling_scorecards.csv")
    afg_matches = pd.read_csv(DATA / "source_backfill/afghanistan_missing_matches.csv")
    result_only_matches = pd.read_csv(DATA / "source_backfill/official_no_result_matches_2026.csv")

    # Afghanistan backfill rows are already incorporated in the main card CSVs.
    # Read these source copies only for coverage counts; concatenating them again
    # would double-count the same innings and bowling spells.

    matches["Match Date"] = pd.to_datetime(matches["Match Date"], errors="coerce")
    match_ids_in_register = int(matches["Match ID"].nunique())
    matches = matches.dropna(subset=["Match Date"]).copy()
    matches["year"] = matches["Match Date"].dt.year.astype(int)
    matches = matches[["Match ID", "Match Date", "year"]].drop_duplicates("Match ID")

    player_names = players.dropna(subset=["player_id"]).copy()
    player_names["player_id"] = pd.to_numeric(player_names["player_id"], errors="coerce")
    player_names = player_names.dropna(subset=["player_id"])
    player_names["player_id"] = player_names["player_id"].astype("int64")
    name_map = player_names.drop_duplicates("player_id").set_index("player_id")["player_name"]

    batting["player_id"] = pd.to_numeric(batting["batsman"], errors="coerce")
    for col in ["runs", "balls"]:
        batting[col] = pd.to_numeric(batting[col], errors="coerce")
    batting["is_out"] = batting["isOut"].astype(str).str.lower().eq("true").astype(int)
    batting = batting.dropna(subset=["player_id", "runs", "balls"]).copy()
    batting["player_id"] = batting["player_id"].astype("int64")
    batting = batting.merge(matches, on="Match ID", how="inner", validate="many_to_one")
    batting["player"] = batting["player_id"].map(name_map)
    batting["player"] = batting["player"].fillna(batting["player_id"].map(lambda x: f"Player ID {x}"))
    batting["innings_count"] = 1

    bowling["player_id"] = pd.to_numeric(bowling["bowler id"], errors="coerce")
    for col in ["balls", "conceded", "wickets"]:
        bowling[col] = pd.to_numeric(bowling[col], errors="coerce")
    bowling = bowling.dropna(subset=["player_id", "balls", "conceded", "wickets"]).copy()
    bowling["player_id"] = bowling["player_id"].astype("int64")
    bowling = bowling.merge(matches, on="Match ID", how="inner", validate="many_to_one")
    bowling["player"] = bowling["player_id"].map(name_map)
    bowling["player"] = bowling["player"].fillna(bowling["player_id"].map(lambda x: f"Player ID {x}"))
    bowling["team"] = bowling["team"].fillna("Unknown")
    bowling["innings_count"] = 1

    audit = {
        "match_ids_in_register": match_ids_in_register,
        "dated_matches": int(matches["Match ID"].nunique()),
        "blank_match_rows": int(pd.read_csv(DATA / "odi_Matches_Data.csv", usecols=["Match Date"])["Match Date"].isna().sum()),
        "unplayed_batting_rows_removed": int(pd.read_csv(DATA / "odi_Batting_Card.csv", usecols=["runs"])["runs"].isna().sum()),
        "blank_bowling_rows_removed": int(pd.read_csv(DATA / "odi_Bowling_Card.csv", usecols=["bowler id", "balls", "conceded", "wickets"]).isna().any(axis=1).sum()),
        "unmapped_batters": int(batting.loc[batting["player"].str.startswith("Player ID "), "player_id"].nunique()),
        "unmapped_bowlers": int(bowling.loc[bowling["player"].str.startswith("Player ID "), "player_id"].nunique()),
        "batting_boundary_splits_missing": int(batting[["fours", "sixes"]].isna().any(axis=1).sum()),
        "bowling_splits_missing": int(bowling[["dots", "fours", "sixes"]].isna().any(axis=1).sum()),
        "afghanistan_batting_scorecard_rows": int(len(afg_bat)),
        "afghanistan_bowling_scorecard_rows": int(len(afg_bowl)),
        "afghanistan_matches_with_scorecards": int(afg_bat["Match ID"].nunique()),
        "afghanistan_match_rows": int(len(afg_matches)),
        "result_only_matches_added": int(len(result_only_matches)),
        "usable_batting_rows": int(len(batting)),
        "usable_bowling_rows": int(len(bowling)),
        "batters_with_rows": int(batting["player_id"].nunique()),
        "bowlers_with_rows": int(bowling["player_id"].nunique()),
        "matches_with_player_cards": int(pd.concat([batting["Match ID"], bowling["Match ID"]]).nunique()),
    }
    return batting, bowling, audit


def era_key(years, block_size):
    return (years // block_size) * block_size


def make_batting_table(batting, career_years, target_years, block_size):
    base = batting.loc[batting["year"].between(*career_years)].copy()
    target = batting.loc[batting["year"].between(*target_years)]
    target_runs = target["runs"].sum()
    target_outs = target["is_out"].sum()
    target_balls = target["balls"].sum()
    if target_outs <= 0 or target_balls <= 0:
        return pd.DataFrame(), None
    target_avg = target_runs / target_outs
    target_sr = 100 * target_runs / target_balls

    all_bat = batting.copy()
    all_bat["era"] = era_key(all_bat["year"], block_size)
    baselines = all_bat.groupby("era", as_index=False).agg(
        era_runs=("runs", "sum"), era_outs=("is_out", "sum"), era_balls=("balls", "sum")
    )
    baselines["base_avg"] = baselines["era_runs"] / baselines["era_outs"].replace(0, pd.NA)
    baselines["base_sr"] = 100 * baselines["era_runs"] / baselines["era_balls"].replace(0, pd.NA)
    base["era"] = era_key(base["year"], block_size)
    base = base.merge(baselines[["era", "base_avg", "base_sr"]], on="era", how="left")
    base = base.dropna(subset=["base_avg", "base_sr"])
    base["runs_for_avg"] = base["runs"] * target_avg / base["base_avg"]
    base["runs_for_sr"] = base["runs"] * target_sr / base["base_sr"]

    out = base.groupby("player_id", as_index=False).agg(
        Player=("player", "first"),
        Teams=("team", lambda s: ", ".join(sorted(set(s.dropna().astype(str))))),
        Inns=("innings_count", "sum"), Runs=("runs", "sum"), Balls=("balls", "sum"), Outs=("is_out", "sum"),
        Avg_Runs_Adj=("runs_for_avg", "sum"), SR_Runs_Adj=("runs_for_sr", "sum"),
    )
    out["Average"] = out["Runs"] / out["Outs"].replace(0, pd.NA)
    out["Strike Rate"] = 100 * out["Runs"] / out["Balls"].replace(0, pd.NA)
    out["Zulu Avg"] = out["Avg_Runs_Adj"] / out["Outs"].replace(0, pd.NA)
    out["Zulu SR"] = 100 * out["SR_Runs_Adj"] / out["Balls"].replace(0, pd.NA)
    out["Avg vs target %"] = 100 * (out["Zulu Avg"] / target_avg - 1)
    out["SR vs target %"] = 100 * (out["Zulu SR"] / target_sr - 1)
    return out, {"avg": target_avg, "sr": target_sr}


def make_bowling_table(bowling, career_years, target_years, block_size):
    base = bowling.loc[bowling["year"].between(*career_years)].copy()
    target = bowling.loc[bowling["year"].between(*target_years)]
    target_runs = target["conceded"].sum()
    target_wickets = target["wickets"].sum()
    target_balls = target["balls"].sum()
    if target_wickets <= 0 or target_balls <= 0:
        return pd.DataFrame(), None
    target_avg = target_runs / target_wickets
    target_sr = target_balls / target_wickets
    target_econ = 6 * target_runs / target_balls

    all_bowl = bowling.copy()
    all_bowl["era"] = era_key(all_bowl["year"], block_size)
    baselines = all_bowl.groupby("era", as_index=False).agg(
        era_runs=("conceded", "sum"), era_wickets=("wickets", "sum"), era_balls=("balls", "sum")
    )
    baselines["base_avg"] = baselines["era_runs"] / baselines["era_wickets"].replace(0, pd.NA)
    baselines["base_sr"] = baselines["era_balls"] / baselines["era_wickets"].replace(0, pd.NA)
    baselines["base_econ"] = 6 * baselines["era_runs"] / baselines["era_balls"].replace(0, pd.NA)
    base["era"] = era_key(base["year"], block_size)
    base = base.merge(baselines[["era", "base_avg", "base_sr", "base_econ"]], on="era", how="left")
    base = base.dropna(subset=["base_avg", "base_sr", "base_econ"])
    base["runs_for_avg"] = base["conceded"] * target_avg / base["base_avg"]
    base["runs_for_econ"] = base["conceded"] * target_econ / base["base_econ"]
    base["wickets_for_sr"] = base["wickets"] * base["base_sr"] / target_sr

    out = base.groupby("player_id", as_index=False).agg(
        Player=("player", "first"),
        Teams=("team", lambda s: ", ".join(sorted(set(s.dropna().astype(str))))),
        Inns=("innings_count", "sum"), Wickets=("wickets", "sum"), Balls=("balls", "sum"),
        Runs_Conceded=("conceded", "sum"), Runs_Adj=("runs_for_avg", "sum"),
        Runs_Adj_Econ=("runs_for_econ", "sum"),
        Wickets_Adj=("wickets_for_sr", "sum"),
    )
    out["Average"] = out["Runs_Conceded"] / out["Wickets"].replace(0, pd.NA)
    out["Strike Rate"] = out["Balls"] / out["Wickets"].replace(0, pd.NA)
    out["Economy"] = 6 * out["Runs_Conceded"] / out["Balls"].replace(0, pd.NA)
    out["Bird Avg"] = out["Runs_Adj"] / out["Wickets"].replace(0, pd.NA)
    out["Bird SR"] = out["Balls"] / out["Wickets_Adj"].replace(0, pd.NA)
    out["Bird Economy"] = 6 * out["Runs_Adj_Econ"] / out["Balls"].replace(0, pd.NA)
    out["Avg vs target %"] = 100 * (1 - out["Bird Avg"] / target_avg)
    out["SR vs target %"] = 100 * (1 - out["Bird SR"] / target_sr)
    out["Econ vs target %"] = 100 * (1 - out["Bird Economy"] / target_econ)
    return out, {"avg": target_avg, "sr": target_sr, "econ": target_econ}


try:
    batting, bowling, audit = load_data()
except FileNotFoundError as exc:
    st.error(f"Could not find a required source file: {exc.filename}")
    st.stop()

st.sidebar.markdown("### Explore the model")
mode = st.sidebar.radio("Discipline", ["Batting · Zulu Numbers", "Bowling · Bird Numbers"])
st.markdown(
    """
    <section class="hero">
      <div class="hero-eyebrow">ONE-DAY INTERNATIONALS · ERA-ADJUSTED PERFORMANCE</div>
      <div class="hero-title">Bird &amp; Zulu ODI Numbers</div>
      <p class="hero-copy">Compare batting and bowling careers across ODI eras with transparent, adjustable baselines.</p>
    </section>
    """,
    unsafe_allow_html=True,
)
summary = st.columns(4)
summary[0].metric("Registered ODIs", f"{audit['match_ids_in_register']:,}")
summary[1].metric("Matches with player cards", f"{audit['matches_with_player_cards']:,}")
summary[2].metric("Batting innings rows", f"{audit['usable_batting_rows']:,}")
summary[3].metric("Bowling innings rows", f"{audit['usable_bowling_rows']:,}")

career_years = st.sidebar.slider(
    "Career years included", FIRST_YEAR, LAST_YEAR, (FIRST_YEAR, LAST_YEAR),
    help="Select which years of each player's career enter the displayed career figures.",
)
target_years = st.sidebar.slider(
    "Target era baseline", FIRST_YEAR, LAST_YEAR, (2016, LAST_YEAR),
    help="The pooled ODI baseline used to translate each career block.",
)
block_choice = st.sidebar.selectbox(
    "Origin-era baseline grouping", ["5-year blocks", "10-year blocks", "Individual years"], index=0,
    help="Calendar blocks group the years used for the era baseline. A 2005–09 block does not mean a player began in 2005.",
)
block_size = {"5-year blocks": 5, "10-year blocks": 10, "Individual years": 1}[block_choice]

st.caption(
    f"Scorecards currently span {batting['Match Date'].min().date()} to {batting['Match Date'].max().date()}. "
    "Optional boundary and dot-ball splits are incomplete for older scorecards; full historical delivery, line, length, and pace data are not available."
)

if mode.startswith("Batting"):
    table, target_stats = make_batting_table(batting, career_years, target_years, block_size)
    if target_stats is None:
        st.warning("The selected target era does not have enough batting exposure to calculate a baseline.")
        st.stop()
    st.subheader("Batting leaderboard")
    st.caption("Zulu average and strike rate translate each innings to the selected target-era baseline.")
    c1, c2 = st.columns(2)
    c1.metric(f"Target-era batting average · {target_years[0]}–{target_years[1]}", f"{target_stats['avg']:.2f}")
    c2.metric(f"Target-era batting strike rate · {target_years[0]}–{target_years[1]}", f"{target_stats['sr']:.2f}")
    metric = st.selectbox("Rank by", ["Zulu Avg", "Zulu SR", "Runs", "Average", "Strike Rate"], index=0)
    min_runs = st.number_input("Minimum runs", min_value=0, value=1000, step=100)
    min_inns = st.number_input("Minimum innings", min_value=0, value=30, step=5)
    batter_search = st.text_input("Find a batter", placeholder="Type a player name")
    table = table.loc[(table["Runs"] >= min_runs) & (table["Inns"] >= min_inns)].copy()
    if batter_search.strip():
        table = table.loc[table["Player"].str.contains(batter_search.strip(), case=False, na=False)].copy()
    table = table.sort_values(metric, ascending=False, na_position="last")
    table.insert(0, "Rank", range(1, len(table) + 1))
    shown = table[["Rank", "Player", "Teams", "Inns", "Runs", "Balls", "Outs", "Average", "Strike Rate", "Zulu Avg", "Zulu SR", "Avg vs target %", "SR vs target %"]]
    st.dataframe(
        shown,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Rank": st.column_config.NumberColumn("Rank", format="%d"),
            "Average": st.column_config.NumberColumn("Average", format="%.2f"),
            "Strike Rate": st.column_config.NumberColumn("Strike rate", format="%.2f"),
            "Zulu Avg": st.column_config.NumberColumn("Zulu average", format="%.2f"),
            "Zulu SR": st.column_config.NumberColumn("Zulu strike rate", format="%.2f"),
            "Avg vs target %": st.column_config.NumberColumn("Avg vs target (%)", format="%.2f%%"),
            "SR vs target %": st.column_config.NumberColumn("SR vs target (%)", format="%.2f%%"),
        },
    )
    st.download_button("Download rankings as CSV", shown.to_csv(index=False).encode("utf-8"), "zulu_numbers_batting.csv", "text/csv")
    if not table.empty:
        if metric in ["Zulu SR", "Strike Rate"]:
            chart = table.head(15).set_index("Player")[["Strike Rate", "Zulu SR"]]
            st.subheader("Raw strike rate vs Zulu strike rate · top 15")
        else:
            chart = table.head(15).set_index("Player")[["Average", "Zulu Avg"]]
            st.subheader("Raw average vs Zulu average · top 15")
        st.bar_chart(chart)
else:
    table, target_stats = make_bowling_table(bowling, career_years, target_years, block_size)
    if target_stats is None:
        st.warning("The selected target era does not have enough bowling exposure to calculate a baseline.")
        st.stop()
    st.subheader("Bowling leaderboard")
    st.caption("Bird average, strike rate, and economy translate each spell to the selected target-era baseline.")
    c1, c2, c3 = st.columns(3)
    c1.metric(f"Target-era bowling average · {target_years[0]}–{target_years[1]}", f"{target_stats['avg']:.2f}")
    c2.metric(f"Target-era bowling strike rate · {target_years[0]}–{target_years[1]}", f"{target_stats['sr']:.2f}")
    c3.metric(f"Target-era economy · {target_years[0]}–{target_years[1]}", f"{target_stats['econ']:.2f}")
    metric = st.selectbox("Rank by", ["Bird Avg", "Bird SR", "Bird Economy", "Wickets", "Average", "Strike Rate", "Economy"], index=0)
    min_wickets = st.number_input("Minimum wickets", min_value=0, value=50, step=10)
    min_balls = st.number_input("Minimum balls bowled", min_value=0, value=600, step=60)
    bowler_search = st.text_input("Find a bowler", placeholder="Type a player name")
    table = table.loc[(table["Wickets"] >= min_wickets) & (table["Balls"] >= min_balls)].copy()
    if bowler_search.strip():
        table = table.loc[table["Player"].str.contains(bowler_search.strip(), case=False, na=False)].copy()
    table = table.sort_values(metric, ascending=metric in ["Bird Avg", "Bird SR", "Bird Economy", "Average", "Strike Rate", "Economy"], na_position="last")
    table.insert(0, "Rank", range(1, len(table) + 1))
    shown = table[["Rank", "Player", "Teams", "Inns", "Wickets", "Balls", "Runs_Conceded", "Average", "Strike Rate", "Economy", "Bird Avg", "Bird SR", "Bird Economy", "Avg vs target %", "SR vs target %", "Econ vs target %"]]
    shown = shown.rename(columns={"Runs_Conceded": "Runs Conceded"})
    st.dataframe(
        shown,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Rank": st.column_config.NumberColumn("Rank", format="%d"),
            "Average": st.column_config.NumberColumn("Average", format="%.2f"),
            "Strike Rate": st.column_config.NumberColumn("Strike rate", format="%.2f"),
            "Economy": st.column_config.NumberColumn("Economy", format="%.2f"),
            "Bird Avg": st.column_config.NumberColumn("Bird average", format="%.2f"),
            "Bird SR": st.column_config.NumberColumn("Bird strike rate", format="%.2f"),
            "Bird Economy": st.column_config.NumberColumn("Bird economy", format="%.2f"),
        },
    )
    st.download_button("Download rankings as CSV", shown.to_csv(index=False).encode("utf-8"), "bird_numbers_bowling.csv", "text/csv")
    if not table.empty:
        if metric == "Bird SR":
            chart = table.head(15).set_index("Player")[["Strike Rate", "Bird SR"]]
            st.subheader("Raw strike rate vs Bird strike rate · top 15")
        elif metric == "Bird Economy":
            chart = table.head(15).set_index("Player")[["Economy", "Bird Economy"]]
            st.subheader("Raw economy vs Bird economy · top 15")
        else:
            chart = table.head(15).set_index("Player")[["Average", "Bird Avg"]]
            st.subheader("Raw average vs Bird average · top 15")
        st.bar_chart(chart)

with st.expander("How the adjustment works"):
    st.markdown(
        """
        The app compares a player with the ODI baseline for the period they played, then translates that relative performance to the selected target-era baseline. """
    )
    st.markdown(
        """
        - **Zulu average / strike rate:** a player's runs in each origin block are scaled by the target-era batting baseline divided by that block's batting baseline. Adjusted average uses outs; adjusted strike rate uses balls faced. Block labels are calendar groupings, not a player's debut year.
        - **Bird average:** each player-season’s conceded runs are scaled by the target-era bowling-average baseline relative to that season-block’s baseline; wickets remain the denominator.
        - **Bird strike rate:** wickets are translated by the ratio of the season-block baseline strike rate to the target-era baseline; balls remain the exposure.
        - **Bird economy:** each player-season’s conceded runs are scaled by the target-era economy baseline relative to that season-block’s economy baseline; legal balls remain the exposure.
        - **Positive “vs target %” means better than the target-era average.** For bowling average and strike rate, lower raw values are better.

        This is a documented implementation of the broad Bird/Zulu idea, not a claim to reproduce Varun Alvakonda’s exact private calculation. It uses scorecard data, not delivery-by-delivery context.
        """
    )

with st.expander("Data coverage and checks"):
    st.write(f"Unique match IDs in register: {audit['match_ids_in_register']:,}")
    st.write(f"Dated matches used: {audit['dated_matches']:,}")
    st.write(f"Matches with batting or bowling player cards: {audit['matches_with_player_cards']:,}")
    st.write(f"Usable batting rows / unique batters: {audit['usable_batting_rows']:,} / {audit['batters_with_rows']:,}")
    st.write(f"Usable bowling rows / unique bowlers: {audit['usable_bowling_rows']:,} / {audit['bowlers_with_rows']:,}")
    st.write(f"Afghanistan matches added to the register: {audit['afghanistan_match_rows']:,}")
    st.write(f"Afghanistan scorecard rows loaded: {audit['afghanistan_batting_scorecard_rows']:,} batting, {audit['afghanistan_bowling_scorecard_rows']:,} bowling")
    st.write(f"Afghanistan matches with player scorecards: {audit['afghanistan_matches_with_scorecards']:,} of {audit['afghanistan_match_rows']:,}")
    st.write(f"Additional no-result ODI records without player scorecards: {audit['result_only_matches_added']:,}")
    st.write(f"Coverage dates: {batting['Match Date'].min().date()} to {batting['Match Date'].max().date()}")
    st.write(f"Blank match rows excluded: {audit['blank_match_rows']:,}")
    st.write(f"Unplayed batting rows excluded: {audit['unplayed_batting_rows_removed']:,}")
    st.write(f"Blank bowling rows excluded: {audit['blank_bowling_rows_removed']:,}")
    st.write(f"Unmatched batter IDs: {audit['unmapped_batters']:,}")
    st.write(f"Unmatched bowler IDs: {audit['unmapped_bowlers']:,}")
    st.write(f"Played batting rows missing fours or sixes: {audit['batting_boundary_splits_missing']:,}")
    st.write(f"Bowling rows missing dots, fours, or sixes: {audit['bowling_splits_missing']:,}")
    st.write("Cricsheet delivery archive rebuilt: 2,641 matches, 2002-06-27 to 2026-12-10")
    st.caption("Core scorecard inputs used by Zulu/Bird (runs, balls, outs, wickets, and runs conceded) are required for each usable row. Historical scorecards do not provide every optional split; Afghanistan scorecards also omit bowling dot and boundary splits.")
