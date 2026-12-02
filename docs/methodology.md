# Methodology

## Channel model (a simplification)

- 1090ES message: 112 bits (DF 5, CA 3, ICAO 24, ME 56, CRC 24), about 120 µs on air.
  *Verify against open references before citing.*
- Collisions: pure-ALOHA, `P(success) = exp(-2G)`, `G = N × rate × 120 µs`. Aircraft rate assumed
  6.2 messages/s. Densities 50 / 200 / 500 aircraft.
- Loss: independent probability 0 to 50%, optional Gilbert-Elliott bursts
  (`adsb_pq/channel/models.py`). No distance, antenna or capture-effect model.
- **Not validated against real traces (E7).** `python -m adsb_pq.bench calibrate trace.csv`
  derives density and rate from a real capture; no capture ships with the repository.

## Simulation

- One transmitter broadcasts a carousel of fragments using a fixed share of its transmissions.
  Receivers join at a random position. Latency = messages until a verifiable bootstrap × message
  spacing. Verification time (E2) is not added.
- Seeded NumPy engine (`adsb_pq/sim/engine.py`); each configuration derives its RNG from
  `(seed, crc32(params))`. Same code, same seed, same numbers.
- Censoring: runs stop after a pass horizon. Quantiles that fall in the censored tail are `null`.
- Metrics: median, p95, p99, P(done within deadline), mean messages, channel overhead, censored
  fraction.

## Experiments

| ID | What | File | Nature |
|----|------|------|--------|
| E1 | sizes, fragment counts | `e1_sizes.json` | analytic + one measured sample |
| E2 | keygen/sign/verify time | `e2_timing.json` | measured on the machine in `meta.hardware` |
| E3a/b/c | latency vs loss, density | `e3_latency.json` | modelled |
| E4 | latency vs channel share | `e4_load.json` | modelled |
| E5 | poisoning, replay, DoS | `e5_attacks.json` | modelled (no attack tooling) |
| E6 | Merkle amortization | `e6_merkle.json` | analytic |
| E7 | real-trace validation | not run | needs real captures |

Every result file has the envelope in `results/schema.json`: schema version, git commit, library
versions, hardware, seed, parameters. Figures are generated from these files only.

## Reproduce

```
make setup
make reproduce      # about 5 to 10 minutes
```
