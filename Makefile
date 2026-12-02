PY ?= python

.PHONY: setup test lint reproduce figures api web web-static clean-results

setup:
	$(PY) -m pip install -r requirements.txt
	cd frontend && npm ci

test:
	$(PY) -m pytest
	cd frontend && npx ng test --watch=false

lint:
	ruff check .
	mypy adsb_pq

# Regenerates E1-E6 and the README figure with fixed seeds (E2 timing depends on the machine).
reproduce:
	$(PY) -m adsb_pq.bench all

figures:
	$(PY) -m adsb_pq.bench figures

api:
	cd backend && $(PY) manage.py migrate && $(PY) manage.py runserver 8000

web:
	cd frontend && npm start

web-static:
	cd frontend && npm run build:pages
