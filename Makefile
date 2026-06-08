.PHONY: setup bootstrap refresh test lint verify

setup:
	python3 -m venv .venv
	.venv/bin/pip install ".[data,dev]"

bootstrap:
	.venv/bin/sot-survivor bootstrap --wc-repo "/Users/erickbtc/Documents/12. WC"

refresh:
	.venv/bin/sot-survivor refresh-stats

test:
	.venv/bin/pytest -q

lint:
	.venv/bin/ruff check src tests

verify: lint test

