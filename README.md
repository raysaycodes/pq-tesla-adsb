# pq-tesla-adsb

Post-quantum bootstrap for TESLA-authenticated ADS-B over the 1090ES channel.
**Simulation only. Never transmit on 1090 MHz.**

ADS-B is unauthenticated. TESLA adds broadcast authentication but needs an authenticated
hash-chain anchor, normally signed with a classical scheme. This project measures what it costs
to deliver a PQ-signed anchor (ML-DSA, Falcon, SLH-DSA vs an Ed25519 baseline) over a channel
carrying 56 payload bits per message.

Status: Stage 1 scaffolding. See [docs/ACTION_PLAN.md](docs/ACTION_PLAN.md) and
[docs/STAGE1.md](docs/STAGE1.md).

## Quickstart

```
make setup && make test
```

## Layout

`adsb_pq/` core library, `tests/`, `results/`, `backend/` (Django, planned), `frontend/`
(Angular, planned), `docs/`, `paper/`.

## License

MIT
