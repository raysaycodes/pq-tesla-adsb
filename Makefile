.PHONY: setup test lint reproduce
setup:
	python -m pip install -e ".[dev]"
test:
	pytest
lint:
	ruff check . && mypy adsb_pq
reproduce:
	python -m adsb_pq.bench sizes
	python -m adsb_pq.bench timing
	python -m adsb_pq.bench latency
