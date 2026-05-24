from src.main import build_arg_parser, run


def test_arg_parser():
    parser = build_arg_parser()
    args = parser.parse_args(["--date", "2026-05-20", "--book", "bovada"])
    assert args.date == "2026-05-20"
    assert args.book == "bovada"


def test_arg_parser_defaults_to_bovada():
    parser = build_arg_parser()
    args = parser.parse_args(["--date", "2026-05-20"])
    assert args.book == "bovada"


def test_run_without_fetch_creates_report(tmp_path):
    exit_code = run(["--date", "2026-05-20", "--book", "bovada", "--project-root", str(tmp_path)])
    report_path = tmp_path / "outputs" / "2026-05-20-props-report.md"

    assert exit_code == 0
    assert report_path.exists()
    assert "MLB Props Report - 2026-05-20" in report_path.read_text()
