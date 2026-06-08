from __future__ import annotations

from sot_survivor.models import PlayerProfile
from sot_survivor.sources.statsbomb import (
    apply_international_history,
    normalize_statsbomb_match,
)


def test_normalize_statsbomb_match_counts_only_regulation_shots_on_target() -> None:
    events = [
        {
            "period": 1,
            "minute": 10,
            "second": 0,
            "type": "Shot",
            "team": "England",
            "player": "Bukayo Saka",
            "shot_outcome": "Saved",
        },
        {
            "period": 2,
            "minute": 70,
            "second": 0,
            "type": "Shot",
            "team": "England",
            "player": "Bukayo Saka",
            "shot_outcome": "Off T",
        },
        {
            "period": 3,
            "minute": 105,
            "second": 0,
            "type": "Shot",
            "team": "England",
            "player": "Bukayo Saka",
            "shot_outcome": "Goal",
        },
        {
            "period": 2,
            "minute": 94,
            "second": 0,
            "type": "Pass",
            "team": "England",
            "player": "Other",
        },
    ]
    lineups = {
        "England": [
            {
                "player_name": "Bukayo Saka",
                "positions": [
                    {
                        "position": "Right Wing",
                        "from": "00:00",
                        "to": "80:00",
                        "from_period": 1,
                        "to_period": 2,
                    }
                ],
            },
            {
                "player_name": "Sub Forward",
                "positions": [
                    {
                        "position": "Center Forward",
                        "from": "80:00",
                        "to": None,
                        "from_period": 2,
                        "to_period": None,
                    }
                ],
            },
        ]
    }

    rows = normalize_statsbomb_match(
        match_id=1,
        date="2022-11-20",
        competition="FIFA World Cup",
        events=events,
        lineups=lineups,
    )

    saka = next(row for row in rows if row["player_id"] == "england-bukayo-saka")
    substitute = next(row for row in rows if row["player_id"] == "england-sub-forward")
    assert saka["minutes"] == 80.0
    assert saka["sot"] == 1
    assert saka["position"] == "FW"
    assert substitute["minutes"] == 14.0
    assert substitute["sot"] == 0


def test_apply_international_history_enriches_matching_profile() -> None:
    profile = PlayerProfile(
        player_id="eng-bukayo-saka",
        name="Bukayo Saka",
        team="England",
        position="FW",
        club="Arsenal",
        nineties=30,
        shots=90,
        shots_on_target=34,
        seasons=("2025-2026",),
        source_health="ok",
    )
    history = [
        {
            "player_id": "england-bukayo-saka",
            "player_name": "Bukayo Saka",
            "team": "England",
            "minutes": 180,
            "sot": 3,
        }
    ]

    enriched = apply_international_history([profile], history)

    assert enriched[0].international_nineties == 2.0
    assert enriched[0].international_shots_on_target == 3.0

