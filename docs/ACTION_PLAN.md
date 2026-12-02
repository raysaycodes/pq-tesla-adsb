# PQ-TESLA-ADSB: Action Plan (Stage 1 ships today)

**Working title:** Post-quantum bootstrap for TESLA-authenticated ADS-B over the 1090ES channel
**Repo name (suggested):** `pq-tesla-adsb`
**Stack:** Python (core library + simulator) · Django + DRF (backend) · Angular (frontend) · GitHub (repo, Actions, Pages)
**Date:** 2026-12-02

---

## 0. What "deployed on GitHub today" means (read this first)

GitHub can host code, CI and *static* sites. It cannot run a Django server. So Stage 1 "deployment" is defined as:

| Piece | Where it lives after today |
|---|---|
| Source code, issues, milestones, releases | GitHub repo (public) |
| Tests, lint, type-check, build | GitHub Actions (green badge in README) |
| Angular dashboard | **GitHub Pages**, in *static mode* (reads precomputed `results/*.json`) |
| Django API | Runs locally / via `docker-compose up` (documented in README) |
| Reproducible benchmark results | Committed JSON + a `make reproduce` command |
| Tag | `v0.1.0` release |

A full-stack hosted app is not needed for the research value. The core library and the benchmark are the contribution. The web app is a presentation layer.

**Honest scope warning:** a Python core, simulator, Django API and Angular dashboard in a single day is aggressive. Section 9 gives a *cut line*. If you fall behind, drop Django to a stub, never the core library or the results.

---

## 1. Research question and contribution

**Problem.** ADS-B (1090ES) is unauthenticated. TESLA adds broadcast authentication with symmetric MACs and delayed key disclosure, but it needs an *authenticated bootstrap* of the hash-chain anchor (commitment). Today that anchor is signed with a classical scheme (e.g. Ed25519), which a quantum adversary can forge. PQ signatures are 10 to 400 times larger than Ed25519 signatures, and 1090ES carries only **56 bits of payload per 112-bit message**.

**Research question.** How can a PQ-signed TESLA anchor be delivered over the 1090ES channel, and what does it cost in bootstrap latency, channel load and loss tolerance, for each NIST PQ signature family?

**Intended contributions (Stage 1 delivers 1 and 2; the rest follow):**
1. A reproducible 1090ES-constrained channel simulator and TESLA implementation.
2. Size, fragment-count and timing comparison of ML-DSA, Falcon and SLH-DSA against an Ed25519 baseline.
3. Loss-tolerant dissemination strategies (repetition vs erasure coding), with measured bootstrap latency under realistic loss.
4. Amortization via Merkle-tree epoch roots (one PQ signature covers many chain anchors).
5. Attack analysis: fragment poisoning, replay, DoS.

---

## 2. Facts the design rests on (verify each before citing)

> I wrote these from general knowledge. Confirm them against primary sources before they go in the README or paper.

- **1090ES message:** 112 bits = DF (5) + CA (3) + ICAO address (24) + **ME payload (56)** + parity/CRC (24). Duration about 120 µs (8 µs preamble + 112 µs data) at 1 Mbit/s.
- **Open reference for the format:** *The 1090 Megahertz Riddle* (Junzi Sun, free online) and the `pyModeS` library. The official DO-260B / ICAO Annex 10 text is paywalled, so cite the open sources.
- **TESLA:** Perrig et al., RFC 4082. Needs loose time synchronization (aircraft and receivers have GPS time), a one-way hash chain, and a delayed key-disclosure schedule. The *anchor* must be authenticated out of band or by signature.
- **Raw signature sizes** (check against FIPS 204 / 205 and the Falcon spec; FN-DSA / FIPS 206 status needs checking):

| Scheme | Public key (B) | Signature (B) | ≥ 1090ES messages (raw 56-bit payload, no headers) |
|---|---|---|---|
| Ed25519 (baseline) | 32 | 64 | 10 |
| Falcon-512 | 897 | ≤ 666 | 96 |
| Falcon-1024 | 1793 | ≤ 1280 | 183 |
| ML-DSA-44 | 1312 | 2420 | 346 |
| ML-DSA-65 | 1952 | 3309 | 473 |
| SLH-DSA-128s (SPHINCS+) | 32 | 7856 | 1123 |
| SLH-DSA-128f (SPHINCS+) | 32 | 17088 | 2442 |

The message counts are lower bounds. Fragment headers (index, total, session ID), the signed payload (anchor, epoch, ICAO) and loss will push them up. The simulator exists to quantify exactly that.

---

## 3. Architecture

```
                 ┌──────────────────────────────────────────────┐
                 │  adsb_pq  (pure Python package, the science) │
                 │  sigs/ · tesla/ · frag/ · channel/ · sim/    │
                 └───────────────┬───────────────┬──────────────┘
                                 │ import        │ CLI: python -m adsb_pq.bench
                                 ▼               ▼
                    ┌────────────────────┐   results/*.json  (committed, versioned)
                    │ Django + DRF API   │──────────┐
                    │ /api/schemes       │          │ same JSON schema
                    │ /api/scenarios     │          ▼
                    │ /api/runs          │   ┌────────────────────┐
                    └─────────┬──────────┘   │ Angular dashboard  │
                              │ REST          │ (live mode = API)  │
                              └──────────────▶│ (static = JSON)    │→ GitHub Pages
                                              └────────────────────┘
```

**Key principle:** `adsb_pq` has no Django or web dependencies. The API and the CLI both call it. That keeps the research code testable and citable on its own.

### Tech stack

| Layer | Choice | Notes |
|---|---|---|
| Language | Python 3.12+ | type hints throughout |
| PQ signatures | `liboqs-python` (Open Quantum Safe) | needs the liboqs C library. Build it in the Dockerfile and CI. Fallback: `pqcrypto` wheels. Check the algorithm names exposed (ML-DSA-44, Falcon-512, SPHINCS+-SHA2-128s-simple, etc.) |
| Classical crypto | `cryptography` (Ed25519, SHA-256, HMAC) | |
| Simulation | SimPy (discrete-event) + NumPy | seedable RNG for reproducibility |
| Erasure coding (Stage 2) | `reedsolo` or `zfec`; consider RaptorQ | |
| ADS-B decoding (Stage 3) | `pyModeS` | only for real-trace validation |
| Backend | Django 5.x LTS + Django REST Framework | SQLite for dev; Postgres via docker-compose optional |
| Background jobs | Stage 1: synchronous small runs. Stage 2: Celery + Redis | Redis/RabbitMQ overlap with your internship stack |
| Frontend | Angular (current LTS), standalone components, TypeScript strict | charts via `ngx-echarts` or Chart.js |
| Tests | `pytest`, `hypothesis` (property tests for fragmentation and TESLA), Angular `ng test` | |
| Quality | `ruff`, `mypy`, `pre-commit`, Prettier/ESLint for Angular | |
| Packaging | `pyproject.toml`, `Makefile`, `Dockerfile`, `docker-compose.yml` | |
| CI/CD | GitHub Actions + GitHub Pages | |
| Paper | LaTeX in `/paper`, BibTeX, figures generated from `/results` | |

---

## 4. Repository layout

```
pq-tesla-adsb/
├── README.md                 # pitch, quickstart, results figure, badges
├── LICENSE                   # MIT or Apache-2.0 (pick before first push)
├── CITATION.cff
├── Makefile                  # setup, test, lint, bench, reproduce, web
├── pyproject.toml
├── Dockerfile
├── docker-compose.yml        # api + (optional) postgres/redis
├── .github/
│   ├── workflows/ci.yml
│   ├── workflows/pages.yml
│   ├── dependabot.yml
│   └── ISSUE_TEMPLATE/
├── adsb_pq/
│   ├── constants.py          # ME payload bits, message duration, rates
│   ├── sigs/                 # unified Signer interface: ed25519, mldsa, falcon, slhdsa
│   ├── tesla/                # hash chain, key schedule, MAC, verifier, time-sync model
│   ├── frag/                 # fragmentation + reassembly (+ erasure coding later)
│   ├── channel/              # loss models: ALOHA-style collision, burst, distance
│   ├── sim/                  # SimPy scenarios, metrics
│   └── bench/                # CLI: size table, timing, simulation sweeps → results/
├── tests/
├── results/                  # versioned JSON + schema.json (single source of truth)
├── backend/                  # Django project: api app wraps adsb_pq
├── frontend/                 # Angular app
├── docs/                     # design.md, threat-model.md, methodology.md
├── paper/                    # LaTeX skeleton
└── notebooks/                # optional exploration
```

---

## 5. Design decisions to settle early (write each in `docs/design.md`)

1. **Trust model for the public key.** A 1.3 to 2.6 KB PQ public key cannot ride along with every bootstrap. Options: pre-provisioned in receivers, regulator-rooted PKI with key IDs broadcast, or fetched from ground infrastructure. Pick one and state the assumption.
2. **What exactly is signed:** `(ICAO, chain anchor, chain length, interval, start time, epoch ID, key ID)`. Keep it small. Every byte is about 0.14 messages.
3. **Carrier for fragments:** which 56-bit ME space can carry them (reserved or experimental type codes)? Verify against the open references. The simulator treats it abstractly as "k payload bits per message".
4. **Fragment header budget:** session ID, index, total. This decides the effective payload per message (the table in §2 assumes no header).
5. **Bandwidth budget:** the fraction of an aircraft's transmissions allowed for bootstrap traffic (for example 1 message in N). This is the main knob in the latency vs load trade-off.
6. **TESLA parameters:** chain length, interval, disclosure delay, MAC truncation, and how MAC tags fit the 56-bit constraint.
7. **Amortization:** one PQ signature over a Merkle root of many future anchors, so receivers rarely need a fresh signature. Stage 2, but design the data structures with it in mind.

---

## 6. Experiments (results feed both the dashboard and the paper)

| ID | Experiment | Output | Stage |
|---|---|---|---|
| E1 | Size and fragment-count table per scheme (analytic and measured, with headers) | `results/e1_sizes.json` | **1** |
| E2 | Sign / verify / keygen timing per scheme on the dev machine (report hardware) | `results/e2_timing.json` | **1** |
| E3a | Bootstrap latency vs message-loss rate, plain sequential fragments | `results/e3_latency.json` | **1** |
| E3b | Same, with repetition | same schema | **1** |
| E3c | Same, with erasure coding (RS / fountain) | same schema | 2 |
| E4 | Added channel load (% of budget) vs bootstrap time, per scheme | `results/e4_load.json` | 2 |
| E5 | Attacks: fragment poisoning, replay of old bootstrap, DoS | `results/e5_attacks.json` | 2 |
| E6 | Merkle-epoch amortization: signatures per day vs chain coverage | `results/e6_merkle.json` | 2 |
| E7 | Validation of the channel model against real traces (OpenSky or RTL-SDR captures decoded with pyModeS) | figures | 3 |

**Initial channel model (Stage 1):** pure-ALOHA-style collision, `P(success) = exp(-2G)` with `G = N_aircraft × msg_rate × 120 µs`, plus an independent loss probability and an optional burst-loss (Gilbert-Elliott) model. State plainly in `docs/methodology.md` that this is a simplification to be validated in Stage 3. Sweep aircraft density (for example 50 / 200 / 500 in view) and base loss (0 to 50%).

**Metrics to log per run:** time to authenticated anchor (median, p95, p99), success probability within a deadline, total messages sent, channel overhead, reassembly failures. Always log the RNG seed and git commit hash.

---

## 7. Today's sprint (about 6.5 hours of focused work)

Start the clock when you begin. Tick items off in the repo's `docs/STAGE1.md` or as GitHub issues.

### Block 0: Repo and tooling (30 min)
- [ ] Create the public GitHub repo `pq-tesla-adsb` with MIT or Apache-2.0 license and a `.gitignore` (Python + Node).
- [ ] Scaffold the layout from §4 (empty packages with `__init__.py` are fine).
- [ ] `pyproject.toml`, `ruff`, `mypy`, `pytest`, `pre-commit`.
- [ ] Create a `v0.1.0` milestone and a handful of issues for Stage 2 and 3 work so the roadmap is visible.
- [ ] Commit on `main`, then work on short-lived branches or small commits with clear messages.

### Block 1: Signature wrappers and size/timing benchmark (60 min)
- [ ] Get `liboqs` working locally (or via Docker). If it fights you for more than 15 minutes, switch to the `pqcrypto` fallback and move on.
- [ ] Define a `Signer` protocol: `keygen()`, `sign(msg)`, `verify(pk, msg, sig)`, plus size metadata.
- [ ] Implement Ed25519, ML-DSA-44/65, Falcon-512/1024, SPHINCS+ 128s/128f.
- [ ] `adsb_pq.bench sizes` → E1 JSON. Include the arithmetic for fragment counts at a configurable payload-bits-per-message.
- [ ] `adsb_pq.bench timing` → E2 JSON (many iterations, record CPU model and library versions).
- [ ] Tests: round-trip sign/verify for every scheme, tamper detection, sizes match the published constants.

### Block 2: TESLA core (60 min)
- [ ] Hash chain generation and verification (SHA-256, truncation configurable).
- [ ] Key schedule: interval index ↔ time, disclosure delay, loose time-sync check.
- [ ] MAC and verify path with buffering of not-yet-verifiable messages.
- [ ] `Bootstrap` object = the signed commitment (what the PQ signature covers).
- [ ] Property tests with `hypothesis`: valid chains verify; altered keys or messages are rejected; late (after disclosure) messages are rejected.

### Block 3: Fragmentation, channel and first simulation (60 min)
- [ ] Fragmenter/reassembler with header (session ID, index, total) and a checksum or final-signature verification.
- [ ] Channel models: independent loss, ALOHA collision, optional burst loss.
- [ ] SimPy scenario: one transmitter broadcasting fragments under a bandwidth budget, N receivers joining at random times.
- [ ] Run E3a and E3b sweeps for every scheme; write `results/e3_latency.json` with schema + seed + commit hash.
- [ ] Sanity test: with zero loss and a 1-in-1 budget, latency equals fragment count × interval.
- [ ] Generate one matplotlib figure (latency vs loss per scheme) for the README.

### Block 4: Django API (60 min)
- [ ] `django-admin startproject`, one `api` app, DRF installed.
- [ ] Endpoints: `GET /api/schemes` (sizes), `GET /api/results/<experiment>`, `POST /api/runs` (small synchronous simulation with parameter validation and hard caps on size).
- [ ] Models only if needed: `Run(params, result_json, created_at)`. Keep it minimal.
- [ ] CORS configured for the Angular dev server; settings via environment variables; no secrets committed.
- [ ] Tests with `pytest-django` for each endpoint, including bad-parameter cases.
- [ ] `docker-compose up` starts the API.

### Block 5: Angular dashboard (75 min)
- [ ] `ng new frontend --standalone --strict --routing`.
- [ ] An `environment` flag `staticMode` that switches the data service between `/api/...` and `assets/results/*.json` (copy `results/` into assets at build time).
- [ ] Pages: **Overview** (the problem in 5 lines, headline numbers), **Schemes** (size/fragment table + bar chart), **Simulator** (latency vs loss chart; in live mode, a parameter form that POSTs to `/api/runs`), **Methodology** (assumptions and limitations, linking to `docs/`).
- [ ] Accessibility basics: labelled controls, readable contrast, chart data also available as a table.
- [ ] `ng build` passes; one component test and one service test.

### Block 6: CI, Pages and release (45 min)
- [ ] `ci.yml`: Python job (install liboqs, `ruff`, `mypy`, `pytest`), Angular job (`npm ci`, lint, test, build).
- [ ] `pages.yml`: build Angular with `--base-href /pq-tesla-adsb/` in static mode and deploy to GitHub Pages.
- [ ] README: one-paragraph pitch, results figure, quickstart (`make setup && make test && make reproduce`), architecture diagram, scope/limitations, link to the live Pages demo, license, citation.
- [ ] `docs/design.md`, `docs/methodology.md`, `docs/threat-model.md` (stubs are fine today, but the assumptions from §5 must be written down).
- [ ] Tag `v0.1.0`, create the GitHub release with the E1 to E3 results attached.
- [ ] Open the Pages URL in a clean browser session and click through every page.

---

## 8. Definition of done for today

- [ ] Public repo with license, README, CI badge (green) and a `v0.1.0` release.
- [ ] `make reproduce` regenerates E1, E2, E3a, E3b from scratch with fixed seeds.
- [ ] GitHub Pages dashboard live and showing real results.
- [ ] Django API runs via `docker-compose` and passes its tests.
- [ ] `docs/design.md` records the §5 decisions and assumptions.
- [ ] Stage 2 and 3 issues filed.

---

## 9. Cut line (if time runs short)

Drop in this order, never earlier items:

1. Angular live mode (keep static mode).
2. Django run endpoint (keep the read-only endpoints, then drop those too if needed).
3. Burst-loss model (keep independent loss and ALOHA).
4. Falcon-1024 / SLH-DSA-128f variants (keep Ed25519, Falcon-512, ML-DSA-44, SLH-DSA-128s).
5. Hypothesis property tests (keep plain unit tests).

**Minimum shippable result:** Blocks 0, 1, 2, 3, 6 → library, benchmark, simulator, results, CI, README on GitHub. That is already a credible resume item. Blocks 4 and 5 can ship as `v0.2.0` tomorrow.

---

## 10. Quality and reproducibility rules

- Every result file carries: schema version, git commit, library versions, hardware, RNG seed, parameters.
- Plots are generated from `results/*.json` only, never hand-edited.
- Pin dependencies (`uv.lock` or `requirements.lock`) and the Node lockfile.
- No hard-coded paths. No secrets in the repo. `.env.example` only.
- Keep the research claims in the README to what the experiments actually measure. Label modelled results as modelled.

---

## 11. Safety and legality

- **Simulation only. Never transmit ADS-B or any 1090 MHz signal.** Transmitting spoofed or experimental messages on aviation frequencies is illegal in virtually every jurisdiction and can endanger aircraft.
- Receiving ADS-B with an RTL-SDR is generally legal, but check local rules before capturing.
- Use only public or properly licensed data (OpenSky terms apply). Do not publish raw captures that identify private individuals' flights beyond what the source allows.
- Threat-model documentation should describe attack classes, not provide ready-to-use spoofing tooling.

---

## 12. Roadmap after today

**Stage 2 (about 1 to 2 weeks):** erasure-coded dissemination (E3c), channel-load analysis (E4), attacks (E5), Merkle-epoch amortization (E6), Celery + Redis for long simulation runs, Postgres in compose.

**Stage 3 (about 2 to 3 weeks):** validate the channel model against real traces (OpenSky samples or an RTL-SDR capture decoded with `pyModeS`). Calibrate message rates and densities. Re-run E3/E4 with calibrated parameters.

**Stage 4:** write-up and arXiv preprint. LaTeX skeleton lives in `/paper` from day one, with figures generated from `/results`. Literature search to do: prior TESLA-for-ADS-B and ADS-B authentication work (I have not verified specific citations, so find and read them yourself), PQ-in-constrained-channel work (e.g. PQ for CAN, LoRa, satellite links), and avionics/ATC venues (check deadlines for DASC, ICNS, WiSec and similar).

---

## 13. Risks

| Risk | Likelihood | Mitigation |
|---|---|---|
| `liboqs` build problems | Medium | Dockerfile with pinned liboqs; `pqcrypto` fallback; time-box to 15 min |
| Scope creep on the web app | High | Core first; §9 cut line; static-mode Pages demo |
| Channel model too simplistic for reviewers | Medium | State assumptions clearly; Stage 3 validation; sensitivity sweeps |
| Wrong 1090ES details | Medium | Use open references (Sun's book, pyModeS); mark assumptions in `docs/design.md` |
| Falcon floating-point / implementation concerns | Low | Note in the write-up; use the liboqs reference implementation |
| Overclaiming in README | Medium | Report only measured or explicitly modelled numbers |

---

## 14. Resume bullets to earn (fill in the numbers after Stage 1)

- Built an open-source simulator and benchmark for post-quantum authentication bootstrap of TESLA-secured ADS-B over the 56-bit-payload 1090ES channel; compared Ed25519, Falcon, ML-DSA and SLH-DSA by fragment count, bootstrap latency and channel load across *X* loss/density scenarios.
- Implemented TESLA broadcast authentication, a fragmentation layer and a seeded discrete-event channel simulator in Python with property-based tests and CI; results reproducible via a single command.
- Built a Django REST API and Angular dashboard (GitHub Pages) to explore the trade-offs interactively.
