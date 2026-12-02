# pq-tesla-adsb

[![CI](https://github.com/raysaycodes/pq-tesla-adsb/actions/workflows/ci.yml/badge.svg)](https://github.com/raysaycodes/pq-tesla-adsb/actions/workflows/ci.yml)

Post-quantum bootstrap for TESLA-authenticated ADS-B over the 1090ES channel.
**Simulation only. Never transmit on 1090 MHz.**

ADS-B is unauthenticated. TESLA adds broadcast authentication but needs an authenticated hash-chain
anchor, normally signed with a classical scheme a quantum adversary can forge. PQ signatures are
10 to 270 times larger than Ed25519's and a 1090ES message carries only 56 payload bits. This
project measures what it costs to deliver a PQ-signed anchor (ML-DSA, Falcon, SLH-DSA vs an
Ed25519 baseline): fragment counts, bootstrap latency, channel load and loss tolerance.

![Latency vs loss](docs/figures/e3_latency.png)

**Dashboard:** https://raysaycodes.github.io/pq-tesla-adsb/ (static mode, once GitHub Pages is enabled).

## What is here

- `adsb_pq/`: pure-Python library: signature wrappers, TESLA, fragmentation, channel models,
  seeded simulator, Merkle amortization, benchmark CLI. No web dependencies.
- `backend/`: Django + DRF API (`/api/schemes`, `/api/results/<experiment>`, `/api/runs`).
- `frontend/`: Angular dashboard. Live mode when the API is up, static mode otherwise.
- `results/`: versioned JSON for experiments E1 to E6 (+ `schema.json`).
- `docs/`: design decisions, methodology, threat model, the original action plan.

## Quickstart

```
make setup          # pip install -r requirements.txt && npm ci
make test           # pytest + ng test
make reproduce      # regenerate E1-E6 and the figure (fixed seeds)
make api            # Django on :8000   (or: docker compose up)
make web            # Angular on :4200, auto-detects the API
```

## Status and honest limits

| Stage | State |
|---|---|
| 1: library, E1 to E3, API, dashboard, CI | done |
| 2: erasure strategy (E3c), load (E4), attacks (E5), Merkle (E6) | done, **modelled** (idealised erasure code; attack models are simple) |
| 3: validation against real traces (E7) | **not done**: needs real captures; calibration tool exists |
| 4: paper | not started (`paper/`) |

Every channel result is modelled (ALOHA + independent/burst loss), not measured on real traffic.
Timing numbers (E2) are from one machine. TESLA keys are truncated to 56 bits (see
`docs/design.md`). See `docs/methodology.md` before citing anything.

## License

MIT. See `CITATION.cff` to cite.
