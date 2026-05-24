from __future__ import annotations

from src.models import PropCandidate, SourceRecord


def _candidate_row(candidate: PropCandidate) -> str:
    return (
        f"| {candidate.game} | {candidate.player} | {candidate.prop_type} | {candidate.side} "
        f"{candidate.line} | {candidate.odds_american} | {candidate.model_prob:.3f} | "
        f"{candidate.ev_pct:.2f}% | {candidate.quant_score:.1f} | {candidate.market_external_score:.1f} | "
        f"{candidate.total_score:.1f} | {candidate.tier} | {candidate.stake_u:.2f}u / ${candidate.stake_mxn:,.0f} MXN | {candidate.notes} |"
    )


def _best_bet_lines(candidate: PropCandidate) -> list[str]:
    return [
        (
            f"- {candidate.tier}: {candidate.player} {candidate.prop_type} {candidate.side} "
            f"{candidate.line} ({candidate.odds_american}) - {candidate.stake_u:.2f}u / ${candidate.stake_mxn:,.0f} MXN"
        ),
        (
            f"  - Rationale: model_prob={candidate.model_prob:.3f}; EV={candidate.ev_pct:.2f}%; "
            f"quant_score={candidate.quant_score:.1f}; market_external_score={candidate.market_external_score:.1f}; "
            f"total_score={candidate.total_score:.1f}; fair_odds={candidate.fair_odds_american}."
        ),
        f"  - Based on: {candidate.notes}",
        f"  - Source coverage: {candidate.source_coverage}",
    ]


def render_daily_report(
    date: str,
    candidates: list[PropCandidate],
    sources: list[SourceRecord],
    slate_games: int,
    warnings: list[str] | None = None,
) -> str:
    best_bets = [candidate for candidate in candidates if candidate.status == "BET"]
    watchlist = [candidate for candidate in candidates if candidate.status == "WATCH"]
    no_bets = [candidate for candidate in candidates if candidate.status == "NO BET"]
    lines = [
        f"# MLB Props Report - {date}",
        "",
        "## Slate Health",
        "",
        f"- Games analyzed: {slate_games}",
        f"- Props scored: {len(candidates)}",
        f"- Best bets: {len(best_bets)}",
        "",
        "## Data Coverage",
        "",
        f"- Source records: {len(sources)}",
        "",
        "## Warnings",
        "",
    ]
    if warnings:
        lines.extend(f"- {warning}" for warning in warnings)
    else:
        lines.append("- None")
    lines.extend(
        [
            "",
            "## Props Ranking",
            "",
            "| Game | Player | Prop | Side/Line | Odds | Model Prob | EV | Q | M+Ext | Total | Tier | Stake | Notes |",
            "|------|--------|------|-----------|------|------------|----|---|-------|-------|------|-------|-------|",
        ]
    )
    lines.extend(_candidate_row(candidate) for candidate in sorted(candidates, key=lambda item: item.total_score, reverse=True))
    lines.extend(["", "## Watchlist", ""])
    lines.extend(f"- {candidate.player} {candidate.prop_type}: {candidate.notes}" for candidate in watchlist)
    lines.extend(["", "## Best Bets", ""])
    for candidate in best_bets:
        lines.extend(_best_bet_lines(candidate))
    lines.extend(["", "## No-Bet Justifications", ""])
    lines.extend(f"- {candidate.player} {candidate.prop_type}: {candidate.notes}" for candidate in no_bets)
    lines.extend(["", "## Source Log", "", "| Source | Status | Fetched At | Raw Path | Notes |", "|--------|--------|------------|----------|-------|"])
    lines.extend(f"| {source.source} | {source.status} | {source.fetched_at} | {source.raw_path} | {source.notes} |" for source in sources)
    lines.extend(["", "## Tracker Rows To Append", ""])
    lines.extend(f"- {candidate.player},{candidate.prop_type},{candidate.side},{candidate.line},{candidate.odds_american},{candidate.tier}" for candidate in best_bets)
    return "\n".join(lines) + "\n"
