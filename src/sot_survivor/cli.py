from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Any

from sot_survivor.backtest import (
    apply_walk_forward_calibration,
    build_live_rows,
    build_walk_forward_rows,
    evaluate_backtest,
    evaluate_backtest_by_position,
    fit_logit_calibration,
)
from sot_survivor.context import build_context_template, load_contexts
from sot_survivor.models import DailyRanking, Match, PlayerProfile
from sot_survivor.optimizer import rank_daily_players
from sot_survivor.profiles import merge_squads_and_profiles, team_code_map
from sot_survivor.reports import write_daily_ranking
from sot_survivor.schedule import eligible_matches, parse_utc
from sot_survivor.sources.fbref import fetch_fbref_rows, normalize_fbref_rows
from sot_survivor.sources.fifa_squads import (
    FIFA_SQUADS_URL,
    download_official_squads,
)
from sot_survivor.sources.statsbomb import (
    apply_international_history,
    fetch_statsbomb_history,
)
from sot_survivor.sources.wc_repo import import_wc_snapshot
from sot_survivor.state import (
    grade_pick,
    load_state,
    record_pick,
    save_state,
    update_field,
)
from sot_survivor.storage import SnapshotStore, now_iso, read_json, write_json

DEFAULT_WC_REPO = Path("/Users/erickbtc/Documents/12. WC")


def _data_dir(args: argparse.Namespace) -> Path:
    return Path(args.data_dir).expanduser().resolve()


def _state_path(data_dir: Path) -> Path:
    return data_dir / "processed" / "survivor_state.json"


def _profiles(path: Path) -> list[PlayerProfile]:
    rows = read_json(path, default=[]) or []
    result = []
    for row in rows:
        normalized = dict(row)
        normalized["seasons"] = tuple(normalized.get("seasons", ()))
        result.append(PlayerProfile(**normalized))
    return result


def _matches(payload: dict[str, Any]) -> list[Match]:
    return [Match(**row) for row in payload.get("matches", [])]


def _wc_payload(data_dir: Path) -> dict[str, Any]:
    path = data_dir / "normalized" / "wc_repo" / "latest.json"
    payload = read_json(path)
    if not payload:
        raise FileNotFoundError(f"Missing World Cup snapshot: {path}. Run bootstrap first.")
    return payload


def _save_profiles(data_dir: Path, profiles: list[PlayerProfile]) -> Path:
    return write_json(
        data_dir / "processed" / "player_profiles.json",
        [profile.to_dict() for profile in profiles],
    )


def _team_aliases(teams: dict[str, dict[str, Any]]) -> dict[str, str]:
    from sot_survivor.identity import slugify

    aliases: dict[str, str] = {}
    for canonical, row in teams.items():
        aliases[slugify(canonical)] = canonical
        for alias in row.get("aliases", []) or []:
            aliases[slugify(str(alias))] = canonical
    return aliases


def _remaining_matches(
    matches: list[Match],
    as_of: datetime,
    advancement: dict[str, Any],
) -> dict[str, float]:
    counts: dict[str, float] = {}
    for match in matches:
        if parse_utc(match.kickoff_utc) <= as_of:
            continue
        for team in (match.home, match.away):
            counts[team] = counts.get(team, 0) + 1
    for team, row in (advancement.get("teams") or {}).items():
        expected_knockout = (
            float(row.get("p_r32", 0.0))
            + float(row.get("p_r16", 0.0))
            + float(row.get("p_quarterfinal", 0.0))
            + 2.0 * float(row.get("p_semifinal", 0.0))
        )
        counts[team] = counts.get(team, 0.0) + expected_knockout
    return counts


def _with_rating_factors(
    contexts: dict[str, Any],
    profiles: list[PlayerProfile],
    matches: list[Match],
    teams: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    elos = [float(row.get("elo", 1750)) for row in teams.values()]
    baseline = sorted(elos)[len(elos) // 2] if elos else 1750.0
    by_team = {match.home: match for match in matches}
    by_team.update({match.away: match for match in matches})
    adjusted = dict(contexts)
    for profile in profiles:
        context = adjusted.get(profile.player_id)
        match = by_team.get(profile.team)
        if context is None or match is None:
            continue
        opponent = match.away if profile.team == match.home else match.home
        team_elo = float((teams.get(profile.team) or {}).get("elo", baseline))
        opponent_elo = float((teams.get(opponent) or {}).get("elo", baseline))
        attack = max(0.86, min(1.16, math.exp((team_elo - baseline) / 2200.0)))
        matchup = max(0.86, min(1.16, math.exp((team_elo - opponent_elo) / 2800.0)))
        adjusted[profile.player_id] = replace(
            context,
            attack_factor=context.attack_factor * attack,
            opponent_defense_factor=context.opponent_defense_factor * matchup,
        )
    return adjusted


def command_bootstrap(args: argparse.Namespace) -> int:
    data_dir = _data_dir(args)
    store = SnapshotStore(data_dir)
    wc_repo = Path(args.wc_repo).expanduser().resolve()
    wc = import_wc_snapshot(wc_repo)
    store.write_snapshot(
        source="wc_repo",
        url=str(wc_repo),
        raw_payload=wc,
        normalized_payload=wc,
        notes=f"Read-only import from commit {wc['source']['commit']}",
    )
    content, squads = download_official_squads(args.squads_url)
    pdf_hash = __import__("hashlib").sha256(content).hexdigest()
    pdf_path = data_dir / "raw" / "fifa_squads" / f"{pdf_hash}.pdf"
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    pdf_path.write_bytes(content)
    store.write_snapshot(
        source="fifa_squads",
        url=args.squads_url,
        raw_payload={"pdf_sha256": pdf_hash, "bytes": len(content)},
        normalized_payload={"players": squads},
        notes=f"Official FIFA squad PDF stored at {pdf_path.relative_to(data_dir)}",
    )
    code_map = team_code_map(wc.get("teams", {}))
    profiles = merge_squads_and_profiles(squads, [], team_code_map=code_map)
    _save_profiles(data_dir, profiles)
    state = load_state(_state_path(data_dir), initial_field_size=args.field_size)
    save_state(_state_path(data_dir), state)
    print(
        f"Bootstrap complete: {len(wc['matches'])} matches, "
        f"{len(squads)} official players, field {state.current_field_size}."
    )
    return 0


def command_refresh_stats(args: argparse.Namespace) -> int:
    data_dir = _data_dir(args)
    wc = _wc_payload(data_dir)
    squads_payload = read_json(
        data_dir / "normalized" / "fifa_squads" / "latest.json",
        default={},
    )
    squads = squads_payload.get("players", [])
    if not squads:
        raise FileNotFoundError("Official squads are missing. Run bootstrap first.")
    rows = fetch_fbref_rows(tuple(args.seasons))
    code_map = team_code_map(wc.get("teams", {}))
    nation_map = dict(code_map)
    profiles = normalize_fbref_rows(rows, nation_to_team=nation_map)
    SnapshotStore(data_dir).write_snapshot(
        source="fbref",
        url="https://fbref.com/",
        raw_payload=rows,
        normalized_payload={"profiles": [profile.to_dict() for profile in profiles]},
        notes=f"FBref Big 5 shooting, seasons {', '.join(args.seasons)}",
    )
    merged = merge_squads_and_profiles(squads, profiles, team_code_map=code_map)
    if not args.skip_statsbomb:
        history = fetch_statsbomb_history(
            max_matches_per_competition=args.max_matches_per_competition
        )
        SnapshotStore(data_dir).write_snapshot(
            source="statsbomb",
            url="https://github.com/statsbomb/open-data",
            raw_payload=history,
            normalized_payload={"records": history},
            notes="World Cup 2018/2022, Euro 2024, Copa America 2024 and AFCON 2023",
        )
        write_json(data_dir / "normalized" / "statsbomb" / "historical.json", history)
        merged = apply_international_history(
            merged,
            history,
            team_aliases=_team_aliases(wc.get("teams", {})),
        )
    _save_profiles(data_dir, merged)
    covered = sum(profile.source_health != "missing" for profile in merged)
    print(f"Stats refreshed: {covered}/{len(merged)} squad players have shooting evidence.")
    return 0


def command_context_template(args: argparse.Namespace) -> int:
    data_dir = _data_dir(args)
    wc = _wc_payload(data_dir)
    matches = [match for match in _matches(wc) if match.date == args.date]
    profiles = _profiles(data_dir / "processed" / "player_profiles.json")
    team_match_ids = {
        team: match.match_id
        for match in matches
        for team in (match.home, match.away)
    }
    payload = build_context_template(
        args.date,
        match_ids={match.match_id for match in matches},
        profiles=profiles,
        team_match_ids=team_match_ids,
    )
    path = write_json(data_dir / "context" / f"{args.date}.json", payload)
    print(f"Context template written: {path}")
    return 0


def command_rank(args: argparse.Namespace) -> int:
    data_dir = _data_dir(args)
    wc = _wc_payload(data_dir)
    all_matches = _matches(wc)
    as_of = datetime.fromisoformat(args.as_of.replace("Z", "+00:00"))
    day_matches = eligible_matches(all_matches, args.date, as_of)
    profiles = _profiles(data_dir / "processed" / "player_profiles.json")
    contexts = load_contexts(data_dir / "context" / f"{args.date}.json")
    contexts = _with_rating_factors(
        contexts,
        profiles,
        day_matches,
        wc.get("teams", {}),
    )
    calibration = read_json(
        data_dir / "processed" / "model_calibration.json",
        default={},
    )
    state = load_state(_state_path(data_dir), initial_field_size=args.field_size)
    if not day_matches:
        ranking = DailyRanking(
            date=args.date,
            as_of=args.as_of,
            recommended_player_id=None,
            projections=(),
            field_size=state.current_field_size,
            simulations=args.simulations,
            warnings=("no_eligible_matches",),
        )
    else:
        ranking = rank_daily_players(
            date=args.date,
            as_of=args.as_of,
            matches=day_matches,
            profiles=profiles,
            contexts=contexts,
            state=state,
            remaining_matches=_remaining_matches(
                all_matches,
                as_of,
                wc.get("advancement", {}),
            ),
            simulations=args.simulations,
            seed=args.seed,
            calibration=calibration,
        )
    paths = write_daily_ranking(data_dir / "reports" / "daily", ranking)
    if ranking.recommended_player_id is None:
        print(f"No eligible recommendation. Report: {paths['markdown']}", file=sys.stderr)
        return 2
    selected = ranking.projections[0]
    print(
        f"Recommended: {selected.player_name} ({selected.team}) "
        f"P(>=1 SoT)={selected.probability_at_least_one:.1%}"
    )
    return 0


def command_record_pick(args: argparse.Namespace) -> int:
    data_dir = _data_dir(args)
    path = _state_path(data_dir)
    state = load_state(path, initial_field_size=args.field_size)
    state = record_pick(state, date=args.date, player_id=args.player)
    save_state(path, state)
    print(f"Recorded {args.player} for {args.date}.")
    return 0


def command_grade(args: argparse.Namespace) -> int:
    data_dir = _data_dir(args)
    path = _state_path(data_dir)
    state = load_state(path, initial_field_size=args.field_size)
    state = grade_pick(
        state,
        date=args.date,
        regulation_sot=args.regulation_sot,
        extra_time_sot=args.extra_time_sot,
        provider=args.provider,
    )
    save_state(path, state)
    print(f"Graded {args.date}: {state.picks[-1]['result']}.")
    return 0


def command_update_field(args: argparse.Namespace) -> int:
    data_dir = _data_dir(args)
    path = _state_path(data_dir)
    state = load_state(path, initial_field_size=args.field_size)
    state = update_field(state, date=args.date, survival_pct=args.survival_pct)
    save_state(path, state)
    print(f"Field updated to {state.current_field_size}.")
    return 0


def command_review(args: argparse.Namespace) -> int:
    data_dir = _data_dir(args)
    state = load_state(_state_path(data_dir), initial_field_size=args.field_size)
    pick = next((row for row in state.picks if row.get("date") == args.date), None)
    ranking = read_json(
        data_dir / "reports" / "daily" / f"{args.date}-ranking.json",
        default={},
    )
    calibration_rows = []
    for recorded in state.picks:
        if recorded.get("status") != "GRADED":
            continue
        daily = read_json(
            data_dir
            / "reports"
            / "daily"
            / f"{recorded.get('date')}-ranking.json",
            default={},
        )
        projected = next(
            (
                row
                for row in daily.get("projections", [])
                if row.get("player_id") == recorded.get("player_id")
            ),
            None,
        )
        if projected is None:
            continue
        calibration_rows.append(
            {
                "probability": projected["probability_at_least_one"],
                "outcome": int(recorded.get("result") == "SURVIVED"),
            }
        )
    calibration = evaluate_backtest(calibration_rows)
    review = {
        "date": args.date,
        "generated_at": now_iso(),
        "recorded_pick": pick,
        "field_size": state.current_field_size,
        "ranking_recommendation": ranking.get("recommended_player_id"),
        "recommendation_followed": bool(
            pick and pick.get("player_id") == ranking.get("recommended_player_id")
        ),
        "source_warnings": ranking.get("warnings", []),
        "calibration": calibration,
    }
    path = write_json(
        data_dir / "reports" / "reviews" / f"{args.date}-review.json",
        review,
    )
    print(f"Review written: {path}")
    return 0


def _evaluation_payload(
    raw_rows: list[dict[str, Any]],
    calibrated_rows: list[dict[str, Any]],
    calibration: dict[str, Any],
    **extra: Any,
) -> dict[str, Any]:
    raw_metrics = evaluate_backtest(raw_rows)
    metrics = evaluate_backtest(calibrated_rows)
    return {
        **metrics,
        "raw_brier": raw_metrics["brier"],
        "raw_log_loss": raw_metrics["log_loss"],
        "by_position": evaluate_backtest_by_position(calibrated_rows),
        "calibration": calibration,
        "generated_at": now_iso(),
        **extra,
    }


def command_backtest(args: argparse.Namespace) -> int:
    data_dir = _data_dir(args)
    records = json.loads(Path(args.input).read_text(encoding="utf-8"))
    raw_rows = build_walk_forward_rows(records)
    calibrated_rows = apply_walk_forward_calibration(raw_rows)
    calibration = fit_logit_calibration(raw_rows)
    write_json(data_dir / "processed" / "model_calibration.json", calibration)
    payload = _evaluation_payload(
        raw_rows,
        calibrated_rows,
        calibration,
        input=str(Path(args.input).resolve()),
    )
    path = write_json(data_dir / "reports" / "backtests" / "latest.json", payload)
    write_json(
        data_dir / "reports" / "backtests" / "latest-rows.json",
        calibrated_rows,
    )
    print(f"Backtest written: {path}")
    return 0


def command_recalibrate(args: argparse.Namespace) -> int:
    data_dir = _data_dir(args)
    state = load_state(_state_path(data_dir), initial_field_size=args.field_size)
    input_path = (
        Path(args.input).expanduser().resolve()
        if args.input
        else data_dir / "normalized" / "statsbomb" / "historical.json"
    )
    historical_rows: list[dict[str, Any]] = []
    if input_path.exists():
        records = json.loads(input_path.read_text(encoding="utf-8"))
        historical_rows = build_walk_forward_rows(records)
    daily_rankings: dict[str, dict[str, Any]] = {}
    for pick in state.picks:
        if pick.get("status") != "GRADED":
            continue
        date = str(pick.get("date"))
        daily_rankings[date] = read_json(
            data_dir / "reports" / "daily" / f"{date}-ranking.json",
            default={},
        )
    profiles = _profiles(data_dir / "processed" / "player_profiles.json")
    positions = {profile.player_id: profile.position for profile in profiles}
    live_rows = build_live_rows(state.picks, daily_rankings, positions)
    combined_rows = sorted(
        [*historical_rows, *live_rows],
        key=lambda row: (str(row["date"]), str(row.get("player_id", ""))),
    )
    if not combined_rows:
        print("error: no observations available for recalibration", file=sys.stderr)
        return 2
    calibrated_rows = apply_walk_forward_calibration(combined_rows)
    calibration = fit_logit_calibration(combined_rows)
    write_json(data_dir / "processed" / "model_calibration.json", calibration)
    payload = _evaluation_payload(
        combined_rows,
        calibrated_rows,
        calibration,
        historical_observations=len(historical_rows),
        live_observations=len(live_rows),
        input=str(input_path) if input_path.exists() else None,
    )
    path = write_json(data_dir / "reports" / "backtests" / "latest.json", payload)
    write_json(
        data_dir / "reports" / "backtests" / "latest-rows.json",
        calibrated_rows,
    )
    print(
        f"Recalibration written: {path} "
        f"(historical={len(historical_rows)}, live={len(live_rows)})"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sot-survivor")
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--field-size", type=int, default=200)
    subparsers = parser.add_subparsers(dest="command", required=True)

    bootstrap = subparsers.add_parser("bootstrap")
    bootstrap.add_argument("--wc-repo", default=str(DEFAULT_WC_REPO))
    bootstrap.add_argument("--squads-url", default=FIFA_SQUADS_URL)
    bootstrap.set_defaults(handler=command_bootstrap)

    refresh = subparsers.add_parser("refresh-stats")
    refresh.add_argument(
        "--seasons",
        nargs="+",
        default=["2024-2025", "2025-2026"],
    )
    refresh.add_argument("--skip-statsbomb", action="store_true")
    refresh.add_argument("--max-matches-per-competition", type=int)
    refresh.set_defaults(handler=command_refresh_stats)

    template = subparsers.add_parser("context-template")
    template.add_argument("--date", required=True)
    template.set_defaults(handler=command_context_template)

    rank = subparsers.add_parser("rank")
    rank.add_argument("--date", required=True)
    rank.add_argument("--as-of", required=True)
    rank.add_argument("--simulations", type=int, default=10_000)
    rank.add_argument("--seed", type=int, default=2026)
    rank.set_defaults(handler=command_rank)

    record = subparsers.add_parser("record-pick")
    record.add_argument("--date", required=True)
    record.add_argument("--player", required=True)
    record.set_defaults(handler=command_record_pick)

    grade = subparsers.add_parser("grade")
    grade.add_argument("--date", required=True)
    grade.add_argument("--regulation-sot", type=int, required=True)
    grade.add_argument("--extra-time-sot", type=int, default=0)
    grade.add_argument("--provider", default="fifa_match_centre")
    grade.set_defaults(handler=command_grade)

    field = subparsers.add_parser("update-field")
    field.add_argument("--date", required=True)
    field.add_argument("--survival-pct", type=float, required=True)
    field.set_defaults(handler=command_update_field)

    review = subparsers.add_parser("review")
    review.add_argument("--date", required=True)
    review.set_defaults(handler=command_review)

    backtest = subparsers.add_parser("backtest")
    backtest.add_argument("--input", required=True)
    backtest.set_defaults(handler=command_backtest)

    recalibrate = subparsers.add_parser("recalibrate")
    recalibrate.add_argument("--input", default=None)
    recalibrate.set_defaults(handler=command_recalibrate)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.handler(args))
    except (FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
