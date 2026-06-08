from __future__ import annotations

import io
import re
from datetime import datetime
from typing import Any

import requests
from pypdf import PdfReader

from sot_survivor.identity import slugify

FIFA_SQUADS_URL = "https://fdp.fifa.org/assetspublic/ce281/pdf/SquadLists-English.pdf"
PLAYER_LINE = re.compile(r"^\s*(\d+)\s+(GK|DF|MF|FW)\s+")
TEAM_LINE = re.compile(r"^\s*(.+?)\s+\(([A-Z]{3})\)\s*$")
PLAYER_ROW = re.compile(
    r"^\s*(\d+)\s*(GK|DF|MF|FW)\s+(.+?)\s+"
    r"(\d{2}/\d{2}/\d{4})(.+?)\s+\(([A-Z]{3})\)\s+(\d{3})\s*$"
)


def _display_name(fifa_name: str) -> str:
    tokens = fifa_name.split()
    split_index = next(
        (index for index, token in enumerate(tokens) if not token.isupper()),
        None,
    )
    if split_index is None or split_index == 0:
        return _player_alias(fifa_name)
    family = " ".join(tokens[:split_index])
    given = " ".join(tokens[split_index:])
    return f"{given} {family}".strip()


def _player_alias(player_name: str) -> str:
    parts = player_name.split()
    if len(parts) < 2:
        return player_name
    return " ".join([*parts[1:], parts[0]])


def parse_squad_layout_pages(pages: list[str]) -> list[dict[str, Any]]:
    players: list[dict[str, Any]] = []
    for page in pages:
        team = ""
        team_code = ""
        for line in page.splitlines():
            team_match = TEAM_LINE.match(line)
            if team_match and team_match.group(1).strip() not in {"CLUB", "HEIGHT"}:
                team, team_code = team_match.group(1).strip(), team_match.group(2)
                break
        if not team:
            continue
        for line in page.splitlines():
            row_match = PLAYER_ROW.match(line)
            if not row_match:
                continue
            number, position, left_columns, dob_raw, club, _, height = row_match.groups()
            left_parts = re.split(r"\s{2,}", left_columns.strip())
            fifa_name = left_parts[0]
            first_names = left_parts[1] if len(left_parts) > 1 else ""
            last_names = left_parts[-2] if len(left_parts) >= 3 else ""
            shirt_name = left_parts[-1] if len(left_parts) >= 2 else fifa_name
            dob = datetime.strptime(dob_raw, "%d/%m/%Y").date().isoformat()
            if len(left_parts) >= 4:
                given = first_names.split()[0] if first_names.split() else ""
                name = f"{given} {last_names}".strip()
            else:
                name = _display_name(fifa_name)
            aliases = tuple(
                dict.fromkeys(
                    [
                        fifa_name,
                        _player_alias(fifa_name),
                        shirt_name,
                        f"{first_names} {last_names}".strip(),
                    ]
                )
            )
            players.append(
                {
                    "player_id": f"{team_code.lower()}-{slugify(name)}",
                    "team": team,
                    "team_code": team_code,
                    "number": int(number),
                    "position": position,
                    "name": name,
                    "first_names": first_names,
                    "last_names": last_names,
                    "shirt_name": shirt_name,
                    "dob": dob,
                    "club": club.strip(),
                    "height_cm": int(height),
                    "aliases": aliases,
                }
            )
    return players


def parse_squad_pdf(content: bytes) -> list[dict[str, Any]]:
    reader = PdfReader(io.BytesIO(content))
    pages = [
        page.extract_text(extraction_mode="layout") or ""
        for page in reader.pages
    ]
    return parse_squad_layout_pages(pages)


def download_official_squads(
    url: str = FIFA_SQUADS_URL,
    *,
    timeout: int = 30,
) -> tuple[bytes, list[dict[str, Any]]]:
    response = requests.get(url, timeout=timeout)
    response.raise_for_status()
    content = response.content
    return content, parse_squad_pdf(content)
