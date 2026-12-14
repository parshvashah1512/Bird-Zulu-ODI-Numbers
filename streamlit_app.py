from pathlib import Path

import pandas as pd
import streamlit as st


ROOT = Path(__file__).resolve().parent
DATA_FILES = (
    "odi_Matches_Data.csv",
    "odi_Batting_Card.csv",
    "odi_Bowling_Card.csv",
    "players_info.csv",
)
DATA_DIR = ROOT / "data"
# Support both a flat GitHub upload and the standard data/ folder layout.
# If all four scorecard files are at the repository root, use those copies.
DATA = ROOT if all((ROOT / name).is_file() for name in DATA_FILES) else DATA_DIR
SOURCE_BACKFILL = DATA / "source_backfill"
if not SOURCE_BACKFILL.is_dir():
    SOURCE_BACKFILL = DATA_DIR / "source_backfill"
FIRST_YEAR = 1971
LAST_YEAR = 2026
PLAYER_ID_ALIASES = {
    200059: 200595,  # Nithish Kumar Reddy and Nitish Kumar Reddy are the same player.
}
TEAM_ABBREVIATIONS = {
    "Afghanistan": "AFG", "Africa XI": "AFR XI", "Asia XI": "ASIA XI",
    "Australia": "AUS", "Bangladesh": "BAN", "Bermuda": "BER",
    "Canada": "CAN", "East Africa": "EAF", "England": "ENG",
    "Hong Kong": "HK", "ICC World XI": "ICC XI", "India": "IND",
    "Ireland": "IRE", "Italy": "ITA", "Jersey": "JER", "Kenya": "KEN",
    "Kuwait": "KUW", "Namibia": "NAM", "Nepal": "NEP",
    "Netherlands": "NED", "New Zealand": "NZ", "Oman": "OMA",
    "P.N.G.": "PNG", "Pakistan": "PAK", "Scotland": "SCO",
    "South Africa": "SA", "Sri Lanka": "SL", "U.A.E.": "UAE",
    "United Arab Emirates": "UAE", "U.S.A.": "USA",
    "United States of America": "USA", "Uganda": "UGA",
    "West Indies": "WI", "Zimbabwe": "ZIM",
}
BOWLING_TYPE_OVERRIDES = {
    "NLTC Perera": "Pace",
    "MF Maharoof": "Pace",
    "CRD Fernando": "Pace",
    "RAS Lakmal": "Pace",
    "WB Rankin": "Pace",
    "PVD Chameera": "Pace",
    "PWH de Silva": "Spin",
    "AG Cremer": "Spin",
    "HMRKB Herath": "Spin",
    "MG Erasmus": "Spin",
    "M Prasidh Krishna": "Pace",
    "R Vinay Kumar": "Pace",
    "Harshit Rana": "Pace",
    "Gurnoor Brar": "Pace",
    "Auqib Nabi": "Pace",
    "Prince Yadav": "Pace",
    "A Kamboj": "Pace",
    "Nitish Kumar Reddy": "Pace",
    "Nithish Kumar Reddy": "Pace",
    "Yash Thakur": "Pace",
    "Lalchand Rajput": "Pace",
    "CV Varun": "Spin",
    "Harsh Dubey": "Spin",
    "R Parag": "Spin",
    "Naman Dhir": "Spin",
    "GK Bose": "Spin",
    "B Sai Sudharsan": "Spin",
    "Gurkeerat Singh": "Spin",
    # Exact scorecard names for a few players whose source names differ from
    # the abbreviated forms used in the manual classification lists.
    "Mohammad Nawaz (3)": "Spin",
    "MS Tshabalala": "Spin",
    "Jai Moondra": "Pace",
    "A Senaratne": "Spin",
    "Jack Brassell": "Pace",
    "Ziaur Rahman (Afghanistan, 2019 to 2026)": "Pace",
    "Roshan Mahanama": "Pace",
    "Arvind Kandappah": "Pace",
    "Asif Iqbal (1)": "Pace",
}
ADDITIONAL_PACE_BOWLERS = frozenset("""
K Klein
JT Brassell
JA Morkel
DT Johnston
CBRLS Kumara
Nahid Rana
AAP Atkinson
J Theron
Hassnain Shah
Zahid Shirzad
CAK Rajitha
KTGD Prasad
XC Bartlett
NG Smith
PWA Mulder
DAS Gunaratne
DNT Zoysa
MD Shanaka
C Bosch
Khuzaima Tanveer
NK Yadav
Kepler Wessels
Shubham Ranjane
SC van Schalkwyk
UWMBCA Welegedara
JJ Davidson
AD Mascarenhas
ZGF Foulkes
M Heingo
E Malinga
HN Ya France
R Ugarkar
RAP Nissanka
C Cassell
J Moondra
Shah Faisal
S Baker
MKDI Amerasinghe
PLS Gamage
J Edwards
KT Maphaka
OEG Baartman
Muhammad Rohid
PM Liyanagamage
NT Nyamhuri
VO Lawes
Bilal Sami
Muhammad Arfan
Akif Javed
AM Guruge
JF Kloppenburg
L McCarthy
NB Mahwire
KDC Clarke
J Miyaji
Mike Rindel
LJ Robertson
M Beardman
WF Stelling
SMA Priyanjan
Zahid Ali
Newman Nyamhuri
AO Suji
JC Balt
LR Morris
Byron McDonough
RJ Kirtley
Bilal Hassun
H Dhami
E Bosch
J Drysdale
Liam McCarthy
N Mokoena
Jack Nel
Mehmood Quaraishy
LHD Dilhara
Scott Cameron
Ansal Nazar
E Masuku
E Masuku (Ernest Masuku)
Ernest Masuku
Naveed Zadran
U Bhagwan
Irfan Khan
R Dhakal
SW Currie
TL Fernando
JA Turner
Aakash Chand
HP Rinke
KADM Fernando
MKGCP Lakshitha
AD Nath
L Scott
AS Hundal
HT Crocombe
SK Springer
MJ Owen
Razaullah
Muzahir Raza
W Sutherland
CJ Dala
IJL Trott
Lalit Bhandari
Tushar Imran
Mthokozisi Shezi
Jamie Smith
Zainullah Ihsan
JL Louw
Jock Edwards
Rashid Khan (Nepal)
MG Kariata
Shadley van Schalkwyk
J Blades
HE van der Dussen
Shahnawaz Dhani
Richard Reid
KHRK Fernando
Gyanendra Malla
Sameer Zia
R Chopra
Jonathan Smit
Jasdeep Singh
CA Reid
Ziaur Rahman
R Appidi
BD McDonough
T Mayes
W Smith
PD Blignaut
J Neill
C Wickramasinghe
M Shiraz
Bruce Edgar
Desmond Haynes
Richard Austin
Jeff Crowe
Geoff Marsh
Carlisle Best
KG Perera
Glenn Trimble
M Mpongwana
T van Vuuren
Aqif Farooq
G Richardson
J Webb
Noorullah Ayobi
Waldo Smith
Arjun Kumal
Waseem Muhammad
O Jones
H Kaushik
Omid Shafi Rahman
Codi Yusuf
RMMP Rathnayake
S Sajeev
Bashir Ahmad
Edson Silva
CKB Kulasekara
Tony Ura
Dennico Hollis
Johnson Charles
Azeem Pitcher
Mohammad Mithun
KC Karan
Max Heingo
Jordan Neill
Tinotenda Maposa
Asif Iqbal
Shamsur Rahman
FRMD Gunatilleke
Chris Foggo
Craig Cumming
JPR Lamsam
RL Hayes
Craig Spearman
Kennedy Otieno
FDM Karunaratne
MJ Fourie
WCA Ganegama
Don Pringle
John Jameson
""".splitlines())
ADDITIONAL_SPIN_BOWLERS = frozenset("""
Harmeet Singh
S Shrivastava
AM Ghazanfar
BMAJ Mendis
HMCM Bandara
PADLR Sandakan
RM Haq
JR Lennox
KIC Asalanka
Nangeyalia Khan
Mohammad Nawaz
ZB Lion-Cachet
WK McCallan
MDK Perera
Manjural Islam Rana
Sheel Patel
RDM Leverock
SS Kang
C Connolly
WD Balaji Rao
Dhruv Parashar
Sukhjinder Singh
MA Aponso
G Hoey
JG Bethell
TAM Siriwardana
M Levitt
Muhammad Shahdad
MD Gunathilaka
Gavin Hoey
S Colombage
Haider Ali
PHKD Mendis
GSNFG Jayasuriya
B Siddharth
K Sonavale
Meet Bhavsar
CT Mutombodzi
John Kariko
N Peter
P Subrayen
HDPK Dharmasena
Graeme Beard
Nicholas Kirton
IS Sohi
Abhishesh Gautam
AR Bisht
AJ Burger
M Musinguzi
Adeeb Usmani
Abhishek Gautam
Nqabayomzi Peter
HDRL Thirimanne
Maaz Sadaqat
PC de Silva
Chris Cowdrey
SHT Kandamby
MADI Hemantha
Mohammed Qasim
Donovan Ferreira
T Short
Muhammad Mohsin (UAE)
Muhammad Mohsin
Mohammad Mohsin (USA)
Mohammad Mohsin
Hassan Khan
Shivam Sharma
J Ramanandi
DT Doram
WP Myburgh
AS Hansra
Bilal Tahir
U Suri
Saqib Ali
Stephen Fleming
OJ Peake
MNM Aslam
Scott van Breda
Rashid Zia
PM Pushpakumara
Surya Tamang
David Hookes
KMC Bandara
Monank Patel
Usman Ghani
YS Samra
SL Verma
AT Nidamanuru
Zuhaib Zubair
NGRP Jayasuriya
PHT Kaushal
Steve Smith
Raqibul Hasan
DR Mousley
Simon Atai
Zikria Islam
Rahmanullah Gurbaz
AWJ Auguste
Utkarsh Srivastava
LN Rajbanshi
G Bajwa
Musa Ahmed
LN Saishiv
T Mufudza
S Malla
Al Islam
Sediqullah Atal
P Rathnayake
Tom Banton
Yodhin Punja
Harishankar Shah
A Shamshudeen
Tamim Iqbal
KNA Bandara
WS Jayantha
""".splitlines())

st.set_page_config(page_title="Bird & Zulu ODI Numbers", layout="centered")


@st.cache_data(show_spinner="Loading ODI scorecards…")
def load_data(source_signature):
    matches = pd.read_csv(DATA / "odi_Matches_Data.csv", low_memory=False)
    batting = pd.read_csv(DATA / "odi_Batting_Card.csv", low_memory=False)
    bowling = pd.read_csv(DATA / "odi_Bowling_Card.csv", low_memory=False)
    players = pd.read_csv(DATA / "players_info.csv", low_memory=False)
    afg_bat = pd.read_csv(SOURCE_BACKFILL / "afghanistan_batting_scorecards.csv")
    afg_bowl = pd.read_csv(SOURCE_BACKFILL / "afghanistan_bowling_scorecards.csv")
    afg_matches = pd.read_csv(SOURCE_BACKFILL / "afghanistan_missing_matches.csv")
    result_only_matches = pd.read_csv(SOURCE_BACKFILL / "official_no_result_matches_2026.csv")

    # Afghanistan backfill rows are already incorporated in the main card CSVs.
    # Read these source copies only for coverage counts; concatenating them again
    # would double-count the same innings and bowling spells.

    matches["Match Date"] = pd.to_datetime(matches["Match Date"], errors="coerce")
    match_ids_in_register = int(matches["Match ID"].nunique())
    matches = matches.dropna(subset=["Match Date"]).copy()
    matches["year"] = matches["Match Date"].dt.year.astype(int)
    matches = matches[[
        "Match ID", "Match Date", "year", "Team1 Name", "Team2 Name",
        "Match Winner", "Match Result Text",
    ]].drop_duplicates("Match ID")

    player_names = players.dropna(subset=["player_id"]).copy()
    player_names["player_id"] = pd.to_numeric(player_names["player_id"], errors="coerce")
    player_names = player_names.dropna(subset=["player_id"])
    player_names["player_id"] = player_names["player_id"].astype("int64")
    name_map = player_names.drop_duplicates("player_id").set_index("player_id")["player_name"]

    batting["player_id"] = pd.to_numeric(batting["batsman"], errors="coerce")
    batting["player_id"] = batting["player_id"].replace(PLAYER_ID_ALIASES)
    # The scorecard CSV preserves the order of each innings' batting card.
    batting["batting_position"] = batting.groupby(
        ["Match ID", "innings", "team"], sort=False
    ).cumcount() + 1
    for col in ["runs", "balls"]:
        batting[col] = pd.to_numeric(batting[col], errors="coerce")
    batting["is_out"] = batting["isOut"].astype(str).str.lower().eq("true").astype(int)
    batting = batting.dropna(subset=["player_id", "runs", "balls"]).copy()
    batting["player_id"] = batting["player_id"].astype("int64")
    batting = batting.merge(matches, on="Match ID", how="inner", validate="many_to_one")
    batting["opposition"] = pd.NA
    batting.loc[batting["team"].eq(batting["Team1 Name"]), "opposition"] = batting["Team2 Name"]
    batting.loc[batting["team"].eq(batting["Team2 Name"]), "opposition"] = batting["Team1 Name"]
    batting["team"] = batting["team"].replace(TEAM_ABBREVIATIONS)
    batting["opposition"] = batting["opposition"].replace(TEAM_ABBREVIATIONS)
    batting["player"] = batting["player_id"].map(name_map)
    batting["player"] = batting["player"].fillna(batting["player_id"].map(lambda x: f"Player ID {x}"))
    batting["innings_count"] = 1

    bowling["player_id"] = pd.to_numeric(bowling["bowler id"], errors="coerce")
    bowling["player_id"] = bowling["player_id"].replace(PLAYER_ID_ALIASES)
    for col in ["balls", "conceded", "wickets"]:
        bowling[col] = pd.to_numeric(bowling[col], errors="coerce")
    bowling = bowling.dropna(subset=["player_id", "balls", "conceded", "wickets"]).copy()
    bowling["player_id"] = bowling["player_id"].astype("int64")
    bowling = bowling.merge(matches, on="Match ID", how="inner", validate="many_to_one")
    bowling["opposition"] = bowling["opposition"].replace(r"^\s*$", pd.NA, regex=True)
    bowling["opposition"] = bowling["opposition"].fillna(
        bowling["Team1 Name"].where(bowling["team"].eq(bowling["Team2 Name"]))
    )
    bowling["opposition"] = bowling["opposition"].fillna(
        bowling["Team2 Name"].where(bowling["team"].eq(bowling["Team1 Name"]))
    )
    bowling["team"] = bowling["team"].replace(TEAM_ABBREVIATIONS)
    bowling["opposition"] = bowling["opposition"].replace(TEAM_ABBREVIATIONS)
    bowling["player"] = bowling["player_id"].map(name_map)
    bowling["player"] = bowling["player"].fillna(bowling["player_id"].map(lambda x: f"Player ID {x}"))
    # Saba Karim did not bowl in international cricket; exclude the source's
    # erroneous bowling-card row rather than showing him as a bowler.
    bowling = bowling.loc[~bowling["player"].eq("Saba Karim")].copy()
    bowling["bowling_style"] = bowling["player_id"].map(
        player_names.drop_duplicates("player_id").set_index("player_id")["bowling_style"]
    )
    style_text = bowling["bowling_style"].fillna("").str.lower().str.replace("-", " ", regex=False)
    spin_pattern = r"off\s*break|leg\s*break|orthodox|wrist\s*spin|googly|chinaman|slow"
    pace_pattern = r"medium|fast|seam"
    bowling["bowling_type"] = "Unknown"
    bowling.loc[style_text.str.contains(spin_pattern, regex=True), "bowling_type"] = "Spin"
    bowling.loc[
        style_text.str.contains(pace_pattern, regex=True)
        & ~style_text.str.contains(spin_pattern, regex=True),
        "bowling_type",
    ] = "Pace"
    override_types = bowling["player"].map(BOWLING_TYPE_OVERRIDES)
    has_override = override_types.notna()
    bowling.loc[has_override, "bowling_type"] = override_types.loc[has_override]
    bowling.loc[bowling["player"].isin(ADDITIONAL_PACE_BOWLERS), "bowling_type"] = "Pace"
    bowling.loc[bowling["player"].isin(ADDITIONAL_SPIN_BOWLERS), "bowling_type"] = "Spin"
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


def filter_match_rows(
    rows, teams=None, oppositions=None, innings=None,
    positions=None, bowling_type=None,
):
    filtered = rows
    if teams:
        filtered = filtered.loc[filtered["team"].isin(teams)]
    if oppositions:
        filtered = filtered.loc[filtered["opposition"].isin(oppositions)]
    if innings:
        filtered = filtered.loc[filtered["innings"].isin(innings)]
    if positions:
        filtered = filtered.loc[filtered["batting_position"].isin(positions)]
    if bowling_type and bowling_type != "All Styles":
        filtered = filtered.loc[filtered["bowling_type"].eq(bowling_type)]
    return filtered


def make_batting_table(
    batting, career_years, target_years, teams=None, oppositions=None,
    innings=None, positions=None, by_year=False,
):
    base = batting.loc[batting["year"].between(*career_years)].copy()
    base = filter_match_rows(base, teams, oppositions, innings, positions)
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

    group_columns = ["player_id"] + (["year"] if by_year else [])
    out = base.groupby(group_columns, as_index=False).agg(
        Player=("player", "first"),
        Teams=("team", lambda s: ", ".join(sorted(set(s.dropna().astype(str))))),
        Inns=("innings_count", "sum"), Runs=("runs", "sum"), Balls=("balls", "sum"), Outs=("is_out", "sum"),
        Avg_Runs_Adj=("runs_for_avg", "sum"), SR_Runs_Adj=("runs_for_sr", "sum"),
    )
    duplicate_names = out["Player"].duplicated(keep=False)
    out.loc[duplicate_names, "Player"] = (
        out.loc[duplicate_names, "Player"] + " (" + out.loc[duplicate_names, "Teams"] + ")"
    )
    out["Average"] = out["Runs"] / out["Outs"].replace(0, pd.NA)
    out["Strike Rate"] = 100 * out["Runs"] / out["Balls"].replace(0, pd.NA)
    out["Zulu Avg"] = out["Avg_Runs_Adj"] / out["Outs"].replace(0, pd.NA)
    out["Zulu SR"] = 100 * out["SR_Runs_Adj"] / out["Balls"].replace(0, pd.NA)
    return out, {"avg": target_avg, "sr": target_sr}


def make_bowling_table(
    bowling, career_years, target_years, teams=None, oppositions=None,
    innings=None, by_year=False, bowling_type=None,
):
    base = bowling.loc[bowling["year"].between(*career_years)].copy()
    base = filter_match_rows(
        base, teams, oppositions, innings,
        bowling_type=bowling_type,
    )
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

    group_columns = ["player_id"] + (["year"] if by_year else [])
    out = base.groupby(group_columns, as_index=False).agg(
        Player=("player", "first"),
        Teams=("team", lambda s: ", ".join(sorted(set(s.dropna().astype(str))))),
        Inns=("innings_count", "sum"), Wickets=("wickets", "sum"), Balls=("balls", "sum"),
        Runs_Conceded=("conceded", "sum"), Runs_Adj=("runs_for_avg", "sum"),
        Runs_Adj_Econ=("runs_for_econ", "sum"),
        Wickets_Adj=("wickets_for_sr", "sum"),
        Bowling_Type=("bowling_type", "first"),
    )
    duplicate_names = out["Player"].duplicated(keep=False)
    out.loc[duplicate_names, "Player"] = (
        out.loc[duplicate_names, "Player"] + " (" + out.loc[duplicate_names, "Teams"] + ")"
    )
    out["Average"] = out["Runs_Conceded"] / out["Wickets"].replace(0, pd.NA)
    out["Strike Rate"] = out["Balls"] / out["Wickets"].replace(0, pd.NA)
    out["Economy"] = 6 * out["Runs_Conceded"] / out["Balls"].replace(0, pd.NA)
    out["Bird Avg"] = out["Runs_Adj"] / out["Wickets"].replace(0, pd.NA)
    out["Bird SR"] = out["Balls"] / out["Wickets_Adj"].replace(0, pd.NA)
    out["Bird Economy"] = 6 * out["Runs_Adj_Econ"] / out["Balls"].replace(0, pd.NA)
    return out, {"avg": target_avg, "sr": target_sr, "econ": target_econ}


try:
    # Include source file metadata in Streamlit's cache key. This makes an
    # in-place CSV upload visible without relying on a full app restart.
    source_signature = tuple(
        (str(path.relative_to(DATA)), path.stat().st_mtime_ns, path.stat().st_size)
        for path in sorted(DATA.rglob("*"))
        if path.is_file()
    )
    batting, bowling, audit = load_data(source_signature)
except FileNotFoundError as exc:
    st.error(f"Could not find a required source file: {exc.filename}")
    st.stop()

st.title("Bird & Zulu ODI Numbers")
mode = st.selectbox("Batting or Bowling", ["Batting", "Bowling"])
career_years = st.slider(
    "Year(s)", FIRST_YEAR, LAST_YEAR, (FIRST_YEAR, LAST_YEAR),
    help="Choose the years to include in the statistics.",
    key="career_years_v2",
)
if mode == "Batting":
    players_in_mode = batting
else:
    players_in_mode = bowling

player_records = players_in_mode[["player_id", "player", "team"]].dropna(subset=["player_id"]).drop_duplicates()
name_by_id = player_records.groupby("player_id")["player"].first().to_dict()
teams_by_id = player_records.groupby("player_id")["team"].agg(
    lambda values: ", ".join(sorted(set(values.dropna().astype(str))))
).to_dict()
name_counts = player_records.groupby("player_id")["player"].first().value_counts()
player_labels = {}
for player_id, name in name_by_id.items():
    label = str(name)
    if name_counts.get(name, 0) > 1:
        teams = teams_by_id.get(player_id, "")
        label = f"{label} ({teams})" if teams else f"{label} (ID {player_id})"
    player_labels[player_id] = label
player_ids = sorted(player_labels, key=lambda player_id: player_labels[player_id].casefold())
selected_player_id = st.selectbox(
    "Player",
    [None, *player_ids],
    format_func=lambda player_id: "All players" if player_id is None else player_labels[player_id],
    help="Show everyone or select one player.",
    key="player_scope_v2",
)

view = st.selectbox("View", ["Overall", "By Year"], index=0, key="view_v2")
by_year = view == "By Year"
target_years = st.slider(
    "Era Adjustment Baseline",
    FIRST_YEAR, LAST_YEAR, (2016, LAST_YEAR),
    help="Choose the ODI seasons used as the adjustment baseline.",
    key="era_baseline_v2",
)
team_col, opposition_col = st.columns(2)
with team_col:
    selected_teams = st.multiselect(
        "Team(s)", sorted(players_in_mode["team"].dropna().astype(str).unique()),
        help="Leave blank to include all teams.",
        key="team_filter_v2",
    )
with opposition_col:
    selected_oppositions = st.multiselect(
        "Opposition(s)", sorted(players_in_mode["opposition"].dropna().astype(str).unique()),
        help="Leave blank to include all opponents.",
        key="opposition_filter_v2",
    )
selected_bowling_type = "All Styles"
if mode == "Bowling":
    selected_bowling_type = st.selectbox(
        "Bowling Style", ["All Styles", "Pace", "Spin"],
        help="Classified from the bowler's recorded bowling style.",
        key="bowling_style_filter_v2",
    )
selected_innings_labels = st.multiselect(
    "Innings", ["1st Innings", "2nd Innings"], key="innings_filter_v2"
)
selected_innings = [1 if value == "1st Innings" else 2 for value in selected_innings_labels]
selected_positions = []
if mode == "Batting":
    selected_positions = st.multiselect(
        "Batting Position", list(range(1, 12)),
        help="Positions are inferred from the batting-card order. Leave empty to include all positions.",
        key="batting_position_filter_v2",
    )

if mode == "Batting":
    min_runs = st.number_input(
        "Minimum Runs", min_value=0, value=0,
        step=50 if by_year else 100, key=f"min_runs_{view}_v2",
    )
    min_inns = st.number_input(
        "Minimum Innings", min_value=0, value=0,
        step=1 if by_year else 5, key=f"min_batting_inns_{view}_v2",
    )
else:
    min_wickets = st.number_input(
        "Minimum Wickets", min_value=0, value=0,
        step=1 if by_year else 5, key=f"min_wickets_{view}_v2",
    )
    min_inns = st.number_input(
        "Minimum Bowling Innings", min_value=0, value=0,
        step=1 if by_year else 5, key=f"min_bowling_inns_{view}_v2",
    )
    min_balls = st.number_input(
        "Minimum Balls Bowled", min_value=0, value=0,
        step=12 if by_year else 60, key=f"min_bowling_balls_{view}_v2",
    )

if mode == "Batting":
    table, target_stats = make_batting_table(
        batting, career_years, target_years,
        teams=selected_teams,
        oppositions=selected_oppositions,
        innings=selected_innings,
        positions=selected_positions,
        by_year=by_year,
    )
    if target_stats is None:
        st.warning("No batting data is available for the selected adjustment baseline.")
        st.stop()
    if selected_player_id is not None:
        table = table.loc[table["player_id"].eq(selected_player_id)].copy()
    st.subheader("Batting Leaderboard")
    st.caption(
        "Player-year rows are ranked by runs scored, highest first." if by_year
        else "Players are ranked by career runs scored. Zulu Average and Zulu SR are also shown."
    )
    table = table.loc[(table["Runs"] >= min_runs) & (table["Inns"] >= min_inns)].copy()
    table = table.sort_values(
        ["Runs", "year"] if by_year else ["Runs"],
        ascending=[False, False] if by_year else False,
        na_position="last",
    )
    if by_year:
        table.insert(0, "Rank", range(1, len(table) + 1))
        table = table.rename(columns={"year": "Year"})
        shown = table[["Rank", "Year", "Player", "Teams", "Inns", "Runs", "Balls", "Outs", "Average", "Strike Rate", "Zulu Avg", "Zulu SR"]]
    else:
        table.insert(0, "Rank", range(1, len(table) + 1))
        shown = table[["Rank", "Player", "Teams", "Inns", "Runs", "Balls", "Outs", "Average", "Strike Rate", "Zulu Avg", "Zulu SR"]]
    shown = shown.rename(columns={
        "Teams": "Team(s)",
        "Inns": "Innings", "Balls": "Balls faced", "Outs": "Dismissals",
        "Average": "Average", "Strike Rate": "SR",
        "Zulu Avg": "Zulu average", "Zulu SR": "Zulu SR",
    })
    st.dataframe(
        shown,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Rank": st.column_config.NumberColumn("Rank", format="%d"),
            "Year": st.column_config.NumberColumn("Year", format="%d"),
            "Innings": st.column_config.NumberColumn("Innings", format="%d"),
            "Runs": st.column_config.NumberColumn("Runs", format="%d"),
            "Balls faced": st.column_config.NumberColumn("Balls Faced", format="%d"),
            "Dismissals": st.column_config.NumberColumn("Dismissals", format="%d"),
            "Average": st.column_config.NumberColumn("Average", format="%.2f"),
            "SR": st.column_config.NumberColumn("SR", format="%.2f"),
            "Zulu average": st.column_config.NumberColumn("Zulu Average", format="%.2f"),
            "Zulu SR": st.column_config.NumberColumn("Zulu SR", format="%.2f"),
        },
    )
    st.download_button("Download CSV", shown.to_csv(index=False).encode("utf-8"), "zulu_numbers_batting.csv", "text/csv")
else:
    table, target_stats = make_bowling_table(
        bowling, career_years, target_years,
        teams=selected_teams,
        oppositions=selected_oppositions,
        innings=selected_innings,
        by_year=by_year,
        bowling_type=selected_bowling_type,
    )
    if target_stats is None:
        st.warning("No bowling data is available for the selected adjustment baseline.")
        st.stop()
    if selected_player_id is not None:
        table = table.loc[table["player_id"].eq(selected_player_id)].copy()
    st.subheader("Bowling Leaderboard")
    st.caption(
        "Player-year rows are ranked by wickets taken, highest first." if by_year
        else "Players are ranked by career wickets. Bird Average, Bird SR and Bird ER are also shown."
    )
    table = table.loc[(table["Wickets"] >= min_wickets) & (table["Inns"] >= min_inns) & (table["Balls"] >= min_balls)].copy()
    table = table.sort_values(
        ["Wickets", "year"] if by_year else ["Wickets"],
        ascending=[False, False] if by_year else False,
        na_position="last",
    )
    if by_year:
        table.insert(0, "Rank", range(1, len(table) + 1))
        table = table.rename(columns={"year": "Year"})
        shown = table[["Rank", "Year", "Player", "Teams", "Bowling_Type", "Inns", "Wickets", "Balls", "Runs_Conceded", "Average", "Strike Rate", "Economy", "Bird Avg", "Bird SR", "Bird Economy"]]
    else:
        table.insert(0, "Rank", range(1, len(table) + 1))
        shown = table[["Rank", "Player", "Teams", "Bowling_Type", "Inns", "Wickets", "Balls", "Runs_Conceded", "Average", "Strike Rate", "Economy", "Bird Avg", "Bird SR", "Bird Economy"]]
    shown = shown.rename(columns={
        "Teams": "Team(s)", "Inns": "Innings", "Bowling_Type": "Bowling Style", "Balls": "Balls bowled", "Runs_Conceded": "Runs conceded",
        "Average": "Bowling average", "Strike Rate": "SR",
        "Economy": "ER", "Bird Avg": "Bird average",
        "Bird SR": "Bird SR", "Bird Economy": "Bird ER",
    })
    st.dataframe(
        shown,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Rank": st.column_config.NumberColumn("Rank", format="%d"),
            "Year": st.column_config.NumberColumn("Year", format="%d"),
            "Innings": st.column_config.NumberColumn("Innings", format="%d"),
            "Wickets": st.column_config.NumberColumn("Wickets", format="%d"),
            "Balls bowled": st.column_config.NumberColumn("Balls Bowled", format="%d"),
            "Runs conceded": st.column_config.NumberColumn("Runs Conceded", format="%d"),
            "Bowling average": st.column_config.NumberColumn("Bowling Average", format="%.2f"),
            "SR": st.column_config.NumberColumn("SR", format="%.2f"),
            "ER": st.column_config.NumberColumn("ER", format="%.2f"),
            "Bird average": st.column_config.NumberColumn("Bird Average", format="%.2f"),
            "Bird SR": st.column_config.NumberColumn("Bird SR", format="%.2f"),
            "Bird ER": st.column_config.NumberColumn("Bird ER", format="%.2f"),
        },
    )
    st.download_button("Download CSV", shown.to_csv(index=False).encode("utf-8"), "bird_numbers_bowling.csv", "text/csv")

with st.expander("Adjustment Methodology"):
    st.markdown(
        """
        For each season of a player’s ODI career, the model normalizes their statistics to the ODI conditions of the selected baseline period.

        - **Zulu Average and Zulu SR:** Runs are adjusted using that season’s ODI batting average and strike rate relative to the baseline. Dismissals and balls faced remain unchanged.
        - **Bird Average:** Runs conceded are adjusted using that season’s ODI bowling average relative to the baseline. Wickets remain unchanged.
        - **Bird SR:** Wickets are adjusted using the ratio between that season’s and the baseline’s ODI bowling strike rates. Balls bowled remain unchanged.
        - **Bird ER:** Runs conceded are adjusted using that season’s ODI economy rate relative to the baseline. Legal balls bowled remain unchanged.

        The model uses scorecard statistics and season-level ODI averages; it does not use ball-by-ball data.
        """
    )
