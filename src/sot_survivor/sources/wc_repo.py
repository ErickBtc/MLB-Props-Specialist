from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

import yaml

MONTHS = {"jun": "06", "jul": "07"}
VENUES = {
    "Azteca (CDMX)": "azteca",
    "Akron (GDL)": "akron",
    "BMO (Toronto)": "bmo",
    "SoFi (LA)": "sofi",
    "Gillette (Boston)": "gillette",
    "BC Place (Vancouver)": "bc_place",
    "MetLife (NY/NJ)": "metlife",
    "Levi's (SF)": "levis",
    "Lincoln (Filadelfia)": "lincoln",
    "NRG (Houston)": "nrg",
    "AT&T (Dallas)": "att",
    "BBVA (Monterrey)": "bbva",
    "Hard Rock (Miami)": "hard_rock",
    "Mercedes-Benz (Atlanta)": "mercedes",
    "Lumen (Seattle)": "lumen",
    "Arrowhead (KC)": "arrowhead",
}


def _yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _git_value(repo: Path, *args: str, fallback: str) -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", str(repo), *args],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return fallback


def _date(value: str) -> str:
    day, month = value.strip().split()[:2]
    return f"2026-{MONTHS[month.lower()]}-{int(day):02d}"


def _parse_calendar(path: Path, kickoffs: dict[int, Any]) -> list[dict[str, Any]]:
    pattern = re.compile(r"^\|\s*(\d+)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|")
    matches: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        row = pattern.match(line)
        if not row or " vs " not in row.group(3):
            continue
        match_id = int(row.group(1))
        home, away = [part.strip() for part in row.group(3).replace("**FINAL:** ", "").split(" vs ", 1)]
        kickoff = kickoffs.get(match_id) or kickoffs.get(str(match_id)) or {}
        if not kickoff.get("utc"):
            continue
        matches.append(
            {
                "match_id": match_id,
                "date": _date(row.group(2)),
                "home": home,
                "away": away,
                "venue": VENUES.get(row.group(4).strip(), row.group(4).strip()),
                "kickoff_utc": str(kickoff["utc"]),
                "stage": "groups" if match_id <= 72 else "knockout",
            }
        )
    return matches


def import_wc_snapshot(repo: Path) -> dict[str, Any]:
    config = repo / "src" / "config"
    kickoffs = (_yaml(config / "kickoffs.yaml").get("kickoffs") or {})
    teams = (_yaml(config / "teams.yaml").get("teams") or {})
    venues = (_yaml(config / "sedes.yaml").get("sedes") or {})
    commit = _git_value(repo, "rev-parse", "HEAD", fallback="not-a-git-repository")
    dirty = bool(_git_value(repo, "status", "--porcelain", fallback=""))
    advancement_path = (
        repo / "data" / "normalized" / "simulations" / "tournament.json"
    )
    advancement = (
        json.loads(advancement_path.read_text(encoding="utf-8"))
        if advancement_path.exists()
        else {"n_sims": 0, "teams": {}}
    )
    return {
        "source": {
            "repo": str(repo.resolve()),
            "commit": commit,
            "dirty": dirty,
        },
        "matches": _parse_calendar(repo / "datos" / "calendario.md", kickoffs),
        "teams": teams,
        "venues": venues,
        "advancement": advancement,
    }
