from __future__ import annotations

from src.models import PropCandidate, SourceRecord


def _money(value: float) -> str:
    return f"${value:,.0f} MXN"


def _prop_family(candidate: PropCandidate) -> str:
    if candidate.prop_type.startswith("pitcher_"):
        return "pitcher"
    if candidate.prop_type.startswith("batter_"):
        return "batter"
    return "other"


def _candidate_row(candidate: PropCandidate) -> str:
    return (
        f"| {candidate.game} | {candidate.player} | {candidate.prop_type} | {candidate.side} "
        f"{candidate.line} | {candidate.odds_american} | {candidate.model_prob:.3f} | "
        f"{candidate.ev_pct:.2f}% | {candidate.quant_score:.1f} | {candidate.market_external_score:.1f} | "
        f"{candidate.total_score:.1f} | {candidate.tier} | {_money(candidate.stake_mxn)} | {candidate.notes} |"
    )


def _best_bet_lines(candidate: PropCandidate) -> list[str]:
    return [
        (
            f"- {candidate.tier}: {candidate.player} {candidate.prop_type} {candidate.side} "
            f"{candidate.line} ({candidate.odds_american}) - {_money(candidate.stake_mxn)}"
        ),
        (
            f"  - Rationale: model_prob={candidate.model_prob:.3f}; EV={candidate.ev_pct:.2f}%; "
            f"quant_score={candidate.quant_score:.1f}; market_external_score={candidate.market_external_score:.1f}; "
            f"total_score={candidate.total_score:.1f}; fair_odds={candidate.fair_odds_american}."
        ),
        f"  - Based on: {candidate.notes}",
        f"  - Source coverage: {candidate.source_coverage}",
    ]


def _ranking_section(title: str, candidates: list[PropCandidate]) -> list[str]:
    lines = [
        f"## {title}",
        "",
        "| Game | Player | Prop | Side/Line | Odds | Model Prob | EV | Q | M+Ext | Total | Tier | Stake | Notes |",
        "|------|--------|------|-----------|------|------------|----|---|-------|-------|------|-------|-------|",
    ]
    if candidates:
        lines.extend(_candidate_row(candidate) for candidate in sorted(candidates, key=lambda item: item.total_score, reverse=True))
    else:
        lines.append("| - | - | - | - | - | - | - | - | - | - | - | - | - |")
    return lines


def _best_bets_section(title: str, candidates: list[PropCandidate]) -> list[str]:
    lines = [f"### {title}", ""]
    if not candidates:
        lines.append("- None")
        return lines
    for candidate in candidates:
        lines.extend(_best_bet_lines(candidate))
    return lines


def _risk_tag_counts(candidates: list[PropCandidate]) -> dict[str, int]:
    tags = ["low_pa_sample_cap", "single_sided", "starter_sample_cap", "external_context_cap"]
    counts: dict[str, int] = {}
    for tag in tags:
        count = sum(1 for candidate in candidates if tag in candidate.notes)
        if count:
            counts[tag] = count
    return counts


def _pre_bet_audit_section(candidates: list[PropCandidate]) -> list[str]:
    best_bets = [candidate for candidate in candidates if candidate.status == "BET"]
    pitcher_bets = [candidate for candidate in best_bets if _prop_family(candidate) == "pitcher"]
    batter_bets = [candidate for candidate in best_bets if _prop_family(candidate) == "batter"]
    lines = [
        "## Pre-Bet Audit",
        "",
        f"- Active BET count: {len(best_bets)} total / {len(pitcher_bets)} pitcher / {len(batter_bets)} batter",
        "",
        "### Player/Game BET Counts",
        "",
    ]
    player_game_counts: dict[tuple[str, str], int] = {}
    for candidate in best_bets:
        key = (candidate.game, candidate.player)
        player_game_counts[key] = player_game_counts.get(key, 0) + 1
    if player_game_counts:
        for (game, player), count in sorted(player_game_counts.items()):
            lines.append(f"- {game} / {player}: {count} BET")
    else:
        lines.append("- None")
    lines.extend(["", "### Risk Tags", ""])
    tag_counts = _risk_tag_counts(candidates)
    if tag_counts:
        lines.extend(f"- {tag}: {count}" for tag, count in tag_counts.items())
    else:
        lines.append("- None")
    displaced = [candidate for candidate in candidates if candidate.status == "WATCH" and "cap reached" in candidate.notes]
    lines.extend(["", "### Cap Displacements", "", f"- Displaced by caps: {len(displaced)}"])
    return lines


def render_daily_report(
    date: str,
    candidates: list[PropCandidate],
    sources: list[SourceRecord],
    slate_games: int,
    warnings: list[str] | None = None,
    pitcher_daily_cap_mxn: float = 3000.0,
    batter_daily_cap_mxn: float = 900.0,
) -> str:
    best_bets = [candidate for candidate in candidates if candidate.status == "BET"]
    pitcher_candidates = [candidate for candidate in candidates if _prop_family(candidate) == "pitcher"]
    batter_candidates = [candidate for candidate in candidates if _prop_family(candidate) == "batter"]
    other_candidates = [candidate for candidate in candidates if _prop_family(candidate) == "other"]
    pitcher_best_bets = [candidate for candidate in best_bets if _prop_family(candidate) == "pitcher"]
    batter_best_bets = [candidate for candidate in best_bets if _prop_family(candidate) == "batter"]
    pitcher_exposure_mxn = sum(candidate.stake_mxn for candidate in pitcher_best_bets)
    batter_exposure_mxn = sum(candidate.stake_mxn for candidate in batter_best_bets)
    watchlist = [candidate for candidate in candidates if candidate.status == "WATCH"]
    observations = [candidate for candidate in candidates if candidate.status == "OBSERVE"]
    no_bets = [candidate for candidate in candidates if candidate.status == "NO BET"]
    lines = [
        f"# MLB Props Report - {date}",
        "",
        "## Slate Health",
        "",
        f"- Games analyzed: {slate_games}",
        f"- Props scored: {len(candidates)}",
        f"- Best bets: {len(best_bets)}",
        f"- Watchlist: {len(watchlist)}",
        f"- Observations: {len(observations)}",
        f"- Pitcher best bets: {len(pitcher_best_bets)}",
        f"- Batter best bets: {len(batter_best_bets)}",
        f"- Pitcher exposure: {_money(pitcher_exposure_mxn)} / {_money(pitcher_daily_cap_mxn)}",
        f"- Batter exposure: {_money(batter_exposure_mxn)} / {_money(batter_daily_cap_mxn)}",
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
    lines.extend([""])
    lines.extend(_pre_bet_audit_section(candidates))
    lines.extend(["", "## Props Ranking", ""])
    lines.extend(_ranking_section("Pitcher Props Ranking", pitcher_candidates))
    lines.extend([""])
    lines.extend(_ranking_section("Batter Props Ranking", batter_candidates))
    if other_candidates:
        lines.extend([""])
        lines.extend(_ranking_section("Other Props Ranking", other_candidates))
    lines.extend(["", "## Watchlist", ""])
    lines.extend(f"- {candidate.player} {candidate.prop_type}: {candidate.notes}" for candidate in watchlist)
    lines.extend(["", "## Observations", ""])
    if observations:
        lines.extend(f"- {candidate.player} {candidate.prop_type}: {candidate.notes}" for candidate in observations)
    else:
        lines.append("- None")
    lines.extend(["", "## Best Bets", ""])
    lines.extend(_best_bets_section("Pitcher Props Best Bets", pitcher_best_bets))
    lines.extend([""])
    lines.extend(_best_bets_section("Batter Props Best Bets", batter_best_bets))
    lines.extend(["", "## No-Bet Justifications", ""])
    lines.extend(f"- {candidate.player} {candidate.prop_type}: {candidate.notes}" for candidate in no_bets)
    lines.extend(["", "## Source Log", "", "| Source | Status | Fetched At | Raw Path | Notes |", "|--------|--------|------------|----------|-------|"])
    lines.extend(f"| {source.source} | {source.status} | {source.fetched_at} | {source.raw_path} | {source.notes} |" for source in sources)
    lines.extend(["", "## Tracker Rows To Append", ""])
    lines.extend(f"- {candidate.player},{candidate.prop_type},{candidate.side},{candidate.line},{candidate.odds_american},{candidate.tier}" for candidate in best_bets)
    return "\n".join(lines) + "\n"
