from __future__ import annotations

import json
from pathlib import Path

import yaml

from sot_survivor.sources.fbref import normalize_fbref_rows, parse_kaggle_fbref_csv
from sot_survivor.sources.fifa_squads import parse_squad_layout_pages
from sot_survivor.sources.wc_repo import import_wc_snapshot
from sot_survivor.storage import SnapshotStore

ARGENTINA_PAGE = """
                                                                            SQUAD LIST
                                                                         Argentina (ARG)
#  POS          PLAYER NAME              FIRST NAME(S)          LAST NAME(S)       NAME ON SHIRT       DOB                   CLUB                   HEIGHT (CM)
1   GK  MUSSO Juan              Juan Agustín               MUSSO               MUSSO                 06/05/1994Atlético De Madrid (ESP)               193
9   FW  ALVAREZ Julian          Julián                     ÁLVAREZ             J. ALVAREZ            31/01/2000Atlético De Madrid (ESP)               170
10  FW  MESSI Lionel            Lionel Andrés              MESSI               MESSI                 24/06/1987Inter Miami CF (USA)                   170
"""


def test_parse_fifa_squad_layout_page() -> None:
    rows = parse_squad_layout_pages([ARGENTINA_PAGE])

    assert len(rows) == 3
    assert rows[1]["team"] == "Argentina"
    assert rows[1]["position"] == "FW"
    assert rows[1]["name"] == "Julián ÁLVAREZ"
    assert rows[1]["club"] == "Atlético De Madrid"
    assert rows[1]["dob"] == "1990-01-31".replace("1990", "2000")
    assert "ALVAREZ Julian" in rows[1]["aliases"]


def test_parse_fifa_squad_layout_handles_collapsed_columns() -> None:
    page = """
                                                                         Belgium (BEL)
1   GK  COURTOIS Thibaut       Thibaut Nicolas MCOURTOIS  COURTOIS  11/05/1992Real Madrid C. F. (ESP)  199
2   DF DE CUYPER Maxim         Maxim Peter M DE CUYPER    DE CUYPER 24/10/2003Brighton FC (ENG) 182
10 FW  TROSSARD Leandro        Leandro TROSSARD           TROSSARD  04/12/1994Arsenal FC (ENG) 172
"""

    rows = parse_squad_layout_pages([page])

    assert [row["name"] for row in rows] == [
        "Thibaut COURTOIS",
        "Maxim DE CUYPER",
        "Leandro TROSSARD",
    ]
    assert [row["number"] for row in rows] == [1, 2, 10]


def test_import_wc_repo_reads_calendar_kickoffs_ratings_and_provenance(tmp_path: Path) -> None:
    wc = tmp_path / "WC"
    (wc / "datos").mkdir(parents=True)
    (wc / "src" / "config").mkdir(parents=True)
    (wc / "datos" / "calendario.md").write_text(
        "| 1 | 11 jun | México vs Sudáfrica | Azteca (CDMX) |\n",
        encoding="utf-8",
    )
    (wc / "src" / "config" / "kickoffs.yaml").write_text(
        yaml.safe_dump(
            {
                "kickoffs": {
                    1: {
                        "utc": "2026-06-11T19:00:00Z",
                        "local": "2026-06-11T13:00:00-0600",
                    }
                }
            },
            allow_unicode=True,
        ),
        encoding="utf-8",
    )
    (wc / "src" / "config" / "teams.yaml").write_text(
        yaml.safe_dump(
            {
                "teams": {
                    "México": {"elo": 1805, "aliases": ["Mexico", "MEX"]},
                    "Sudáfrica": {"elo": 1645, "aliases": ["South Africa", "RSA"]},
                }
            },
            allow_unicode=True,
        ),
        encoding="utf-8",
    )
    (wc / "src" / "config" / "sedes.yaml").write_text(
        yaml.safe_dump({"sedes": {"azteca": {"alt_m": 2240}}}),
        encoding="utf-8",
    )
    (wc / "data" / "normalized" / "simulations").mkdir(parents=True)
    (wc / "data" / "normalized" / "simulations" / "tournament.json").write_text(
        json.dumps(
            {
                "n_sims": 1000,
                "teams": {
                    "México": {"p_r32": 0.8, "p_r16": 0.4},
                    "Sudáfrica": {"p_r32": 0.3, "p_r16": 0.1},
                },
            }
        ),
        encoding="utf-8",
    )

    snapshot = import_wc_snapshot(wc)

    assert snapshot["matches"][0]["home"] == "México"
    assert snapshot["matches"][0]["kickoff_utc"] == "2026-06-11T19:00:00Z"
    assert snapshot["teams"]["México"]["elo"] == 1805
    assert snapshot["venues"]["azteca"]["alt_m"] == 2240
    assert snapshot["advancement"]["teams"]["México"]["p_r32"] == 0.8
    assert snapshot["source"]["commit"] == "not-a-git-repository"


def test_normalize_fbref_rows_aggregates_seasons_and_preserves_source_health() -> None:
    rows = [
        {
            "season": "2024-2025",
            "player": "Bukayo Saka",
            "nation": "ENG",
            "team": "Arsenal",
            "position": "FW,MF",
            "nineties": 20.0,
            "shots": 50.0,
            "shots_on_target": 20.0,
        },
        {
            "season": "2025-2026",
            "player": "Bukayo Saka",
            "nation": "ENG",
            "team": "Arsenal",
            "position": "FW,MF",
            "nineties": 24.0,
            "shots": 70.0,
            "shots_on_target": 27.0,
        },
    ]

    profiles = normalize_fbref_rows(rows, nation_to_team={"ENG": "England"})

    assert len(profiles) == 1
    assert profiles[0].nineties == 44.0
    assert profiles[0].shots_on_target == 47.0
    assert profiles[0].seasons == ("2024-2025", "2025-2026")
    assert profiles[0].source_health == "ok"


def test_normalize_fbref_rows_skips_rows_without_nation_or_player() -> None:
    profiles = normalize_fbref_rows(
        [
            {
                "season": "2025-2026",
                "player": "Unknown",
                "nation": "",
                "team": "Club",
                "position": "FW",
                "nineties": 1,
                "shots": 1,
                "shots_on_target": 1,
            }
        ],
        nation_to_team={"ENG": "England"},
    )

    assert profiles == []


def test_parse_kaggle_fbref_csv_maps_shooting_columns() -> None:
    payload = (
        b"Player,Nation,Pos,Squad,90s,Sh,SoT\n"
        b"Bukayo Saka,eng ENG,\"FW,MF\",Arsenal,24.7,71,27\n"
    )

    rows = parse_kaggle_fbref_csv(payload, season="2024-2025")

    assert rows == [
        {
            "season": "2024-2025",
            "player": "Bukayo Saka",
            "team": "Arsenal",
            "nation": "eng ENG",
            "position": "FW,MF",
            "nineties": 24.7,
            "shots": 71.0,
            "shots_on_target": 27.0,
            "source_url": "kaggle:hubertsidorowicz/football-players-stats-2024-2025",
        }
    ]


def test_snapshot_store_writes_raw_and_normalized_hashes(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path)
    record = store.write_snapshot(
        source="fixture",
        url="https://example.test/data",
        raw_payload={"b": 2, "a": 1},
        normalized_payload={"value": 3},
    )

    assert record.status == "ok"
    assert record.payload_hash
    assert (tmp_path / record.raw_path).exists()
    normalized = json.loads((tmp_path / "normalized" / "fixture" / "latest.json").read_text())
    assert normalized["value"] == 3
