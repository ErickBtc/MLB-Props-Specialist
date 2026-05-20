from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


TRACKER_COLUMNS = [
    "date",
    "game",
    "player",
    "team",
    "opponent",
    "prop_type",
    "side",
    "line",
    "odds_american",
    "book",
    "stake_u",
    "stake_mxn",
    "model_prob",
    "fair_odds_decimal",
    "fair_odds_american",
    "ev_pct",
    "quant_score",
    "market_external_score",
    "total_score",
    "tier",
    "status",
    "result",
    "wlp",
    "profit_u",
    "profit_mxn",
    "bankroll_post_mxn",
    "error_label",
    "clv",
    "source_coverage",
    "notes",
]


@dataclass(frozen=True)
class SourceRecord:
    source: str
    url: str
    fetched_at: str
    status: str
    raw_path: str
    notes: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass(frozen=True)
class PropCandidate:
    date: str
    game: str
    player: str
    team: str
    opponent: str
    prop_type: str
    side: str
    line: float
    odds_american: int
    book: str
    model_prob: float
    fair_odds_decimal: float
    fair_odds_american: int
    ev_pct: float
    quant_score: float
    market_external_score: float
    total_score: float
    tier: str
    stake_u: float
    stake_mxn: float
    status: str
    source_coverage: str
    notes: str

    def to_tracker_row(self) -> dict[str, Any]:
        row: dict[str, Any] = {
            "date": self.date,
            "game": self.game,
            "player": self.player,
            "team": self.team,
            "opponent": self.opponent,
            "prop_type": self.prop_type,
            "side": self.side,
            "line": self.line,
            "odds_american": self.odds_american,
            "book": self.book,
            "stake_u": self.stake_u,
            "stake_mxn": self.stake_mxn,
            "model_prob": self.model_prob,
            "fair_odds_decimal": self.fair_odds_decimal,
            "fair_odds_american": self.fair_odds_american,
            "ev_pct": self.ev_pct,
            "quant_score": self.quant_score,
            "market_external_score": self.market_external_score,
            "total_score": self.total_score,
            "tier": self.tier,
            "status": self.status,
            "result": "",
            "wlp": "",
            "profit_u": "",
            "profit_mxn": "",
            "bankroll_post_mxn": "",
            "error_label": "",
            "clv": "",
            "source_coverage": self.source_coverage,
            "notes": self.notes,
        }
        return {column: row[column] for column in TRACKER_COLUMNS}
