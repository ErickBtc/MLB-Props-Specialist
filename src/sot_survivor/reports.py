from __future__ import annotations

import csv
from pathlib import Path

from sot_survivor.models import DailyRanking
from sot_survivor.storage import write_json

REPORT_COLUMNS = [
    "rank",
    "player_id",
    "player_name",
    "team",
    "opponent",
    "match_id",
    "kickoff_utc",
    "lineup_status",
    "expected_minutes",
    "posterior_sot_per90",
    "probability_at_least_one",
    "raw_probability_at_least_one",
    "estimated_popularity",
    "future_value",
    "win_score",
    "source_health",
    "alerts",
    "rationale",
]


def _rows(ranking: DailyRanking) -> list[dict[str, object]]:
    rows = []
    for index, projection in enumerate(ranking.projections, start=1):
        row = projection.to_dict()
        row["rank"] = index
        row["alerts"] = "|".join(projection.alerts)
        rows.append({column: row.get(column, "") for column in REPORT_COLUMNS})
    return rows


def _markdown(ranking: DailyRanking) -> str:
    selected = next(
        (
            row
            for row in ranking.projections
            if row.player_id == ranking.recommended_player_id
        ),
        None,
    )
    lines = [
        f"# World Cup SOT Survivor - {ranking.date}",
        "",
        f"- Corte: `{ranking.as_of}`",
        f"- Campo estimado: **{ranking.field_size}**",
        f"- Simulaciones: **{ranking.simulations:,}**",
        "",
    ]
    if selected:
        lines.extend(
            [
                f"**Pick recomendado:** {selected.player_name} ({selected.team})",
                "",
                selected.rationale,
                "",
            ]
        )
    else:
        lines.extend(["**Sin pick elegible.**", ""])
    lines.extend(
        [
            "| # | Jugador | Partido | Alineación | P(>=1 SoT) | Popularidad | "
            "Valor futuro | Win score | Fuentes |",
            "|---:|---|---|---|---:|---:|---:|---:|---|",
        ]
    )
    for index, row in enumerate(ranking.projections, start=1):
        lines.append(
            f"| {index} | {row.player_name} | {row.team} vs {row.opponent} | "
            f"{row.lineup_status} | {row.probability_at_least_one:.1%} | "
            f"{row.estimated_popularity:.1%} | {row.future_value:.3f} | "
            f"{row.win_score:.4f} | {row.source_health} |"
        )
    if ranking.warnings:
        lines.extend(["", f"Alertas: `{', '.join(ranking.warnings)}`"])
    return "\n".join(lines) + "\n"


def write_daily_ranking(base_dir: Path, ranking: DailyRanking) -> dict[str, Path]:
    base_dir.mkdir(parents=True, exist_ok=True)
    json_path = base_dir / f"{ranking.date}-ranking.json"
    csv_path = base_dir / f"{ranking.date}-ranking.csv"
    markdown_path = base_dir / f"{ranking.date}-ranking.md"
    write_json(json_path, ranking.to_dict())
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=REPORT_COLUMNS)
        writer.writeheader()
        writer.writerows(_rows(ranking))
    markdown_path.write_text(_markdown(ranking), encoding="utf-8")
    return {"json": json_path, "csv": csv_path, "markdown": markdown_path}
