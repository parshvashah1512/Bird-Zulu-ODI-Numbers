from pathlib import Path
from html import escape

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
FIRST_YEAR = 1971
LAST_YEAR = 2026

st.set_page_config(page_title="Bird & Zulu ODI Numbers", page_icon="🏏", layout="centered")
st.markdown(
    """
    <style>
    :root {
        color-scheme: light !important;
        --background-color: #ffffff !important;
        --secondary-background-color: #ffffff !important;
        --text-color: #111111 !important;
        --primary-color: #c13b50 !important;
    }
    html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"], .stApp {
        background: #ffffff !important; color: #111111 !important;
    }
    [data-testid="stHeader"] { background: #ffffff !important; }
    [data-testid="stSidebar"] { display: none; }
    .block-container { padding-top: 3.2rem; padding-bottom: 2rem; max-width: 760px; }
    h1, h2, h3, p, label, [data-testid="stWidgetLabel"], [data-testid="stCaptionContainer"], [data-testid="stMarkdownContainer"] {
        color: #111111 !important;
    }
    [data-baseweb="select"] > div, [data-baseweb="input"] > div, [data-testid="stTextInput"] input, input, textarea {
        background: #ffffff !important; color: #111111 !important; border-color: #d0d0d0 !important;
        box-shadow: none !important;
    }
    [data-baseweb="select"] *, [data-baseweb="input"] *, input, textarea {
        background-color: #ffffff !important; color: #111111 !important;
    }
    [data-baseweb="select"] svg, [data-baseweb="select"] svg * {
        color: #111111 !important; fill: #111111 !important; stroke: #111111 !important;
    }
    [data-testid="stExpander"] details,
    [data-testid="stDataFrame"], [data-testid="stTable"],
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: #ffffff !important; color: #111111 !important; border-color: #dedede !important;
    }
    [data-testid="stSlider"] [data-baseweb="slider"] [role="slider"] { background-color: #c13b50 !important; border-color: #c13b50 !important; }
    [data-testid="stSlider"] [data-baseweb="slider"] [data-testid="stSliderTrack"] { background: #dedede !important; }
    .stDownloadButton button { color: #111111 !important; background: #ffffff !important; border: 1px solid #d0d0d0 !important; border-radius: 4px; }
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


def era_key(years):
    return years


def make_batting_table(batting, career_years, target_years):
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
    all_bat["era"] = era_key(all_bat["year"])
    baselines = all_bat.groupby("era", as_index=False).agg(
        era_runs=("runs", "sum"), era_outs=("is_out", "sum"), era_balls=("balls", "sum")
    )
    baselines["base_avg"] = baselines["era_runs"] / baselines["era_outs"].replace(0, pd.NA)
    baselines["base_sr"] = 100 * baselines["era_runs"] / baselines["era_balls"].replace(0, pd.NA)
    base["era"] = era_key(base["year"])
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
    return out, {"avg": target_avg, "sr": target_sr}


def make_bowling_table(bowling, career_years, target_years):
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
    all_bowl["era"] = era_key(all_bowl["year"])
    baselines = all_bowl.groupby("era", as_index=False).agg(
        era_runs=("conceded", "sum"), era_wickets=("wickets", "sum"), era_balls=("balls", "sum")
    )
    baselines["base_avg"] = baselines["era_runs"] / baselines["era_wickets"].replace(0, pd.NA)
    baselines["base_sr"] = baselines["era_balls"] / baselines["era_wickets"].replace(0, pd.NA)
    baselines["base_econ"] = 6 * baselines["era_runs"] / baselines["era_balls"].replace(0, pd.NA)
    base["era"] = era_key(base["year"])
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
    return out, {"avg": target_avg, "sr": target_sr, "econ": target_econ}


def render_leaderboard(frame, integer_columns, decimal_columns):
    headers = "".join(f"<th>{escape(str(column))}</th>" for column in frame.columns)
    rows = []
    for values in frame.itertuples(index=False, name=None):
        cells = []
        for column, value in zip(frame.columns, values):
            if pd.isna(value):
                text = ""
            elif column in integer_columns:
                text = f"{int(value):,}"
            elif column in decimal_columns:
                text = f"{float(value):.2f}"
            else:
                text = str(value)
            cells.append(f"<td>{escape(text)}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")

    table_html = f"""
    <!doctype html><html><head><meta charset="utf-8"><style>
    * {{ box-sizing: border-box; }}
    html, body {{ margin: 0; padding: 0; background: #fff; color: #111; font: 14px Arial, sans-serif; }}
    .table-wrap {{ width: 100%; height: 500px; overflow: auto; background: #fff; }}
    table {{ border-collapse: collapse; width: max-content; min-width: 100%; background: #fff; }}
    thead th {{ position: sticky; top: 0; z-index: 1; background: #fff !important; color: #111 !important; }}
    th, td {{ padding: 10px 12px; border-bottom: 1px solid #dedede; text-align: left; white-space: nowrap; background: #fff !important; color: #111 !important; }}
    th {{ font-weight: 600; border-bottom: 1px solid #bdbdbd; }}
    td:first-child, th:first-child {{ text-align: right; }}
    tr:hover td {{ background: #fff !important; }}
    </style></head><body><div class="table-wrap"><table><thead><tr>{headers}</tr></thead>
    <tbody>{''.join(rows)}</tbody></table></div></body></html>
    """
    components.html(table_html, height=510, scrolling=False)


try:
    batting, bowling, audit = load_data()
except FileNotFoundError as exc:
    st.error(f"Could not find a required source file: {exc.filename}")
    st.stop()

st.title("Bird & Zulu ODI Numbers")
mode = st.selectbox("View", ["Batting · Zulu", "Bowling · Bird"])
career_years = st.slider(
    "Career years", FIRST_YEAR, LAST_YEAR, (FIRST_YEAR, LAST_YEAR),
    help="Choose the years to include in each player's career statistics.",
)
players_in_mode = batting if mode.startswith("Batting") else bowling
player_options = ["All players"] + sorted(players_in_mode["player"].dropna().unique().tolist())
selected_player = st.selectbox("Player", player_options, index=0)
if mode.startswith("Batting"):
    max_player_runs = int(batting.groupby("player_id")["runs"].sum().max())
    min_runs = st.slider("Minimum career runs", 0, max(1000, max_player_runs), 1000, step=100)
else:
    max_player_wickets = int(bowling.groupby("player_id")["wickets"].sum().max())
    min_wickets = st.slider("Minimum career wickets", 0, max(50, max_player_wickets), 50, step=5)

target_years = st.slider(
    "Comparison era", FIRST_YEAR, LAST_YEAR, (2016, LAST_YEAR),
    help="Choose the years whose ODI averages will be used as the baseline.",
)
# Compare each player's performance with the ODI baseline in that same calendar year.

if mode.startswith("Batting"):
    table, target_stats = make_batting_table(batting, career_years, target_years)
    if target_stats is None:
        st.warning("There is not enough batting data in the selected comparison era.")
        st.stop()
    st.subheader("Batting leaderboard")
    st.caption("Batting figures are adjusted to the selected comparison era.")
    max_innings = int(table["Inns"].max()) if not table.empty else 30
    min_inns = st.slider("Minimum innings played", 0, max(30, max_innings), 30, step=5)
    table = table.loc[(table["Runs"] >= min_runs) & (table["Inns"] >= min_inns)].copy()
    if selected_player != "All players":
        table = table.loc[table["Player"] == selected_player].copy()
    table = table.sort_values("Zulu Avg", ascending=False, na_position="last")
    table.insert(0, "Rank", range(1, len(table) + 1))
    shown = table[["Rank", "Player", "Teams", "Inns", "Runs", "Balls", "Outs", "Average", "Strike Rate", "Zulu Avg", "Zulu SR"]]
    shown = shown.rename(columns={
        "Inns": "Innings", "Balls": "Balls faced", "Outs": "Dismissals",
        "Average": "Batting average", "Strike Rate": "Batting strike rate",
        "Zulu Avg": "Zulu average", "Zulu SR": "Zulu strike rate",
    })
    render_leaderboard(
        shown,
        integer_columns={"Rank", "Innings", "Runs", "Balls faced", "Dismissals"},
        decimal_columns={"Batting average", "Batting strike rate", "Zulu average", "Zulu strike rate"},
    )
    st.download_button("Download CSV", shown.to_csv(index=False).encode("utf-8"), "zulu_numbers_batting.csv", "text/csv")
else:
    table, target_stats = make_bowling_table(bowling, career_years, target_years)
    if target_stats is None:
        st.warning("There is not enough bowling data in the selected comparison era.")
        st.stop()
    st.subheader("Bowling leaderboard")
    st.caption("Bowling figures are adjusted to the selected comparison era.")
    max_innings = int(table["Inns"].max()) if not table.empty else 30
    max_balls = int(table["Balls"].max()) if not table.empty else 600
    min_inns = st.slider("Minimum innings played", 0, max(30, max_innings), 30, step=5)
    min_balls = st.slider("Minimum balls bowled", 0, max(600, max_balls), 600, step=60)
    table = table.loc[(table["Wickets"] >= min_wickets) & (table["Inns"] >= min_inns) & (table["Balls"] >= min_balls)].copy()
    if selected_player != "All players":
        table = table.loc[table["Player"] == selected_player].copy()
    table = table.sort_values("Bird Avg", ascending=True, na_position="last")
    table.insert(0, "Rank", range(1, len(table) + 1))
    shown = table[["Rank", "Player", "Teams", "Inns", "Wickets", "Balls", "Runs_Conceded", "Average", "Strike Rate", "Economy", "Bird Avg", "Bird SR", "Bird Economy"]]
    shown = shown.rename(columns={
        "Inns": "Innings", "Balls": "Balls bowled", "Runs_Conceded": "Runs conceded",
        "Average": "Bowling average", "Strike Rate": "Bowling strike rate",
        "Economy": "Economy rate", "Bird Avg": "Bird average",
        "Bird SR": "Bird strike rate", "Bird Economy": "Bird economy",
    })
    render_leaderboard(
        shown,
        integer_columns={"Rank", "Innings", "Wickets", "Balls bowled", "Runs conceded"},
        decimal_columns={"Bowling average", "Bowling strike rate", "Economy rate", "Bird average", "Bird strike rate", "Bird economy"},
    )
    st.download_button("Download CSV", shown.to_csv(index=False).encode("utf-8"), "bird_numbers_bowling.csv", "text/csv")

with st.expander("How the adjustments work"):
    st.markdown(
        """
        The model adjusts each career year for that year's ODI conditions, then expresses the results against the comparison era you selected.

        - **Zulu average and strike rate:** Runs are adjusted for each year's ODI batting average and strike rate. Dismissals and balls faced stay unchanged.
        - **Bird average:** Runs conceded are adjusted for each year's ODI bowling average. Wickets stay unchanged.
        - **Bird strike rate:** Wickets are adjusted using the ratio between each career year's and the comparison era's ODI bowling strike rates. Balls bowled stay unchanged.
        - **Bird economy:** Runs conceded are adjusted for each year's ODI economy rate. Legal balls bowled stay unchanged.

        The model uses scorecard statistics. It does not use ball-by-ball data.
        """
    )
