"""Bootstrap-delivery simulation (fast NumPy engine, seeded).

One transmitter broadcasts the bootstrap fragments cyclically (a carousel), using a fixed fraction
of its transmissions. Receivers join at a random point in the carousel and succeed once they hold a
complete, verifiable bootstrap.

Modes:
  sequential  - receiver needs one uninterrupted pass 0..F-1 starting at index 0 (no memory across
                passes; any loss restarts the wait for the next pass).
  repetition  - receiver accumulates fragments across passes (needs all F distinct indices).
  erasure     - MDS-coded carousel of n = ceil(F*(1+redundancy)) symbols; any F distinct suffice.
                Idealised (modelled) code: no real codec, no decoding overhead.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np

from adsb_pq.channel import build_channel
from adsb_pq.constants import DEFAULT_TX_RATE_HZ
from adsb_pq.frag import DEFAULT_CONFIG, FragmentConfig, n_fragments
from adsb_pq.sigs import SCHEMES
from adsb_pq.tesla.bootstrap import Bootstrap
from adsb_pq.tesla.merkle import proof_bytes

MODES = ("sequential", "repetition", "erasure")


@dataclass(frozen=True)
class SimParams:
    scheme: str = "mldsa44"
    mode: str = "repetition"
    n_aircraft: int = 200
    base_loss: float = 0.1
    burst_len: float = 0.0  # 0 = independent loss, >1 = Gilbert-Elliott mean burst length
    tx_rate_hz: float = DEFAULT_TX_RATE_HZ
    budget_fraction: float = 0.1  # share of the aircraft's transmissions used for bootstrap
    redundancy: float = 0.25  # erasure mode: extra coded symbols
    merkle_leaves: int = 1  # >1: bootstrap also carries a Merkle audit path (amortization)
    trials: int = 200
    seed: int = 1
    deadline_s: float = 600.0
    max_passes: int = 200  # censoring horizon, in carousel passes


def blob_bytes(p: SimParams) -> int:
    """Wire blob: bootstrap payload + (Merkle path) + signature (public key assumed provisioned)."""
    return Bootstrap.size() + proof_bytes(p.merkle_leaves) + SCHEMES[p.scheme].sig_bytes


def frag_config(p: SimParams) -> FragmentConfig:
    return DEFAULT_CONFIG


def fragments_needed(p: SimParams) -> int:
    return n_fragments(blob_bytes(p), frag_config(p))


def validate(p: SimParams) -> None:
    if p.scheme not in SCHEMES:
        raise ValueError(f"unknown scheme {p.scheme}")
    if p.mode not in MODES:
        raise ValueError(f"unknown mode {p.mode}")
    if not 0 <= p.base_loss < 1:
        raise ValueError("base_loss must be in [0, 1)")
    if not 0 < p.budget_fraction <= 1:
        raise ValueError("budget_fraction must be in (0, 1]")
    if p.n_aircraft < 0 or p.trials < 1 or p.merkle_leaves < 1:
        raise ValueError("invalid counts")


def _first_complete(success: np.ndarray, idx: np.ndarray, need: int) -> int | None:
    """Message count at which `need` distinct indices have been received, or None."""
    pos = np.flatnonzero(success)
    if pos.size < need:
        return None
    _, first = np.unique(idx[pos], return_index=True)
    if first.size < need:
        return None
    times = np.sort(pos[first])
    return int(times[need - 1]) + 1


def _sequential(success: np.ndarray, f: int, offset: int) -> int | None:
    fail = np.concatenate([[0], np.cumsum(~success)])
    q0 = (f - offset) % f  # first position where index 0 is sent
    starts = np.arange(q0, len(success) - f + 1, f)
    if starts.size == 0:
        return None
    ok = np.flatnonzero(fail[starts + f] - fail[starts] == 0)
    return None if ok.size == 0 else int(starts[ok[0]]) + f


def run(p: SimParams) -> dict[str, Any]:
    """Simulate `trials` receivers; return metrics (latencies in seconds)."""
    validate(p)
    f = fragments_needed(p)
    n_sym = math.ceil(f * (1 + p.redundancy)) if p.mode == "erasure" else f
    chan = build_channel(p.n_aircraft, p.base_loss, p.burst_len, p.tx_rate_hz)
    ps = max(chan.mean_success(), 1e-6)
    interval = 1.0 / (p.tx_rate_hz * p.budget_fraction)

    if p.mode == "sequential":
        passes = p.max_passes
    else:
        need_passes = (math.log(max(n_sym, 2)) + 6) / max(-math.log(max(1 - ps, 1e-9)), 1e-6)
        passes = int(min(p.max_passes, max(4, math.ceil(need_passes * 1.5))))
    length = n_sym * passes

    rng = np.random.default_rng(np.random.SeedSequence([p.seed, hash_params(p)]))
    msgs: list[int | None] = []
    for _ in range(p.trials):
        offset = int(rng.integers(0, n_sym))
        mask = chan.success_mask(length, rng)
        if p.mode == "sequential":
            msgs.append(_sequential(mask, f, offset))
        else:
            idx = (offset + np.arange(length)) % n_sym
            msgs.append(_first_complete(mask, idx, f))

    done = np.array([m for m in msgs if m is not None], dtype=float)
    lat = done * interval
    censored = 1.0 - len(done) / p.trials

    def q(x: float) -> float | None:
        # Quantile over all trials; censored trials count as infinite latency.
        k = math.ceil(x * p.trials) - 1
        if len(lat) <= k:
            return None
        return float(np.sort(lat)[k])

    return {
        "params": asdict(p),
        "fragments": f,
        "coded_symbols": n_sym,
        "blob_bytes": blob_bytes(p),
        "msg_interval_s": interval,
        "channel_success": ps,
        "offered_load_G": getattr(chan, "offered_load", None),
        "zero_loss_latency_s": f * interval,
        "median_s": q(0.5),
        "p95_s": q(0.95),
        "p99_s": q(0.99),
        "mean_s": float(lat.mean()) if len(lat) else None,
        "success_within_deadline": float(np.sum(lat <= p.deadline_s) / p.trials),
        "mean_messages": float(done.mean()) if len(done) else None,
        "channel_overhead_pct": 100.0 * p.budget_fraction,
        "censored_fraction": censored,
    }


def hash_params(p: SimParams) -> int:
    """Stable (process-independent) integer derived from the parameters, for seeding."""
    import zlib

    d = asdict(p)
    d.pop("seed")
    d.pop("trials")
    return zlib.crc32(repr(sorted(d.items())).encode())
