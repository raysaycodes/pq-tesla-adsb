"""Experiments E1-E6. Each function writes a results/*.json file and returns its path."""

from __future__ import annotations

import math
import statistics
import time
from pathlib import Path
from typing import Any

import numpy as np

from adsb_pq.bench.common import write_result
from adsb_pq.constants import DEFAULT_TX_RATE_HZ, ME_PAYLOAD_BITS
from adsb_pq.frag import DEFAULT_CONFIG, FragmentConfig, n_fragments
from adsb_pq.sigs import SCHEMES, get_signer
from adsb_pq.sim import SimParams, run
from adsb_pq.tesla import Bootstrap, is_fresh, sign_bootstrap
from adsb_pq.tesla.merkle import proof_bytes

SEED = 20261202
DENSITIES = (50, 200, 500)
LOSSES = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5)
MODE_EXPERIMENT = {"sequential": "E3a", "repetition": "E3b", "erasure": "E3c"}


def e1_sizes(payload_bits: int = ME_PAYLOAD_BITS) -> Path:
    """Size and fragment counts per scheme: raw (no headers) and with our header + bootstrap."""
    cfg = DEFAULT_CONFIG
    rows = []
    for s in SCHEMES.values():
        measured = None
        if s.name != "ed25519":
            sg = get_signer(s.name)
            pk, sk = sg.keygen()
            measured = len(sg.sign(sk, b"x"))
        raw_msgs = math.ceil(8 * s.sig_bytes / payload_bits)
        blob = Bootstrap.size() + s.sig_bytes
        rows.append({
            "scheme": s.name, "label": s.label, "family": s.family, "standard": s.standard,
            "pk_bytes": s.pk_bytes, "sig_bytes_published": s.sig_bytes,
            "sig_bytes_measured": measured, "ratio_vs_ed25519": s.sig_bytes / 64,
            "raw_msgs_no_header": raw_msgs,
            "bootstrap_payload_bytes": Bootstrap.size(), "blob_bytes": blob,
            "msgs_with_headers": n_fragments(blob, cfg),
            "pk_msgs_if_sent": math.ceil(8 * s.pk_bytes / payload_bits),
        })
    return write_result(
        "e1_sizes",
        {"payload_bits": payload_bits, "header_bits": cfg.header_bits,
         "data_bytes_per_msg": cfg.payload_bytes, "bootstrap_payload_bytes": Bootstrap.size()},
        rows, modelled=False,
        notes="Analytic from published sizes; sig_bytes_measured is one sample (Falcon is "
              "variable-length). Message counts are lower bounds before loss.")


def e2_timing(iterations: int = 20) -> Path:
    rows = []
    for s in SCHEMES.values():
        sg = get_signer(s.name)
        msg = b"bootstrap-benchmark" * 2
        kg, sn, vf = [], [], []
        n = max(3, iterations // 4) if s.name == "slhdsa128s" else iterations
        if s.name == "slhdsa128f":
            n = max(3, iterations // 2)
        for _ in range(n):
            t = time.perf_counter(); pk, sk = sg.keygen(); kg.append(time.perf_counter() - t)
            t = time.perf_counter(); sig = sg.sign(sk, msg); sn.append(time.perf_counter() - t)
            t = time.perf_counter(); ok = sg.verify(pk, msg, sig); vf.append(time.perf_counter() - t)
            assert ok
        rows.append({"scheme": s.name, "label": s.label, "iterations": n,
                     "keygen_ms": 1e3 * statistics.median(kg),
                     "sign_ms": 1e3 * statistics.median(sn),
                     "verify_ms": 1e3 * statistics.median(vf)})
    return write_result("e2_timing", {"iterations": iterations, "statistic": "median"}, rows,
                        modelled=False, notes="Wall-clock on the machine in meta.hardware.")


def _lat_row(scheme: str, mode: str, n: int, loss: float, trials: int, budget: float,
             burst: float = 0.0, max_passes: int = 100) -> dict[str, Any]:
    r = run(SimParams(scheme=scheme, mode=mode, n_aircraft=n, base_loss=loss, burst_len=burst,
                      budget_fraction=budget, trials=trials, seed=SEED, max_passes=max_passes))
    keep = ("fragments", "coded_symbols", "channel_success", "zero_loss_latency_s", "median_s",
            "p95_s", "p99_s", "mean_s", "success_within_deadline", "mean_messages",
            "channel_overhead_pct", "censored_fraction")
    return {"experiment": MODE_EXPERIMENT[mode], "scheme": scheme, "mode": mode,
            "n_aircraft": n, "base_loss": loss, "burst_len": burst,
            **{k: r[k] for k in keep}}


def e3_latency(trials: int = 200, budget: float = 0.1,
               schemes: tuple[str, ...] | None = None) -> Path:
    rows = []
    for scheme in schemes or tuple(SCHEMES):
        for mode in ("sequential", "repetition", "erasure"):
            for n in DENSITIES:
                for loss in LOSSES:
                    rows.append(_lat_row(scheme, mode, n, loss, trials, budget))
    return write_result(
        "e3_latency",
        {"trials": trials, "budget_fraction": budget, "tx_rate_hz": DEFAULT_TX_RATE_HZ,
         "densities": list(DENSITIES), "losses": list(LOSSES), "deadline_s": 600,
         "channel": "ALOHA exp(-2G) x independent loss", "erasure_redundancy": 0.25,
         "header_bits": DEFAULT_CONFIG.header_bits},
        rows, seed=SEED,
        notes="E3a sequential (single uninterrupted pass), E3b repetition (carousel with "
              "accumulation), E3c idealised MDS erasure code (modelled). null = more than half "
              "of receivers did not finish within the horizon.")


def e4_load(trials: int = 100) -> Path:
    budgets = (0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0)
    rows = []
    for scheme in SCHEMES:
        for mode in ("repetition", "erasure"):
            for b in budgets:
                rows.append(_lat_row(scheme, mode, 200, 0.1, trials, b))
    return write_result(
        "e4_load", {"trials": trials, "n_aircraft": 200, "base_loss": 0.1,
                    "budgets": list(budgets)}, rows, seed=SEED,
        notes="Bootstrap time vs share of the aircraft's transmissions used (channel overhead).")


def _poison_row(scheme: str, a: float, trials: int) -> dict[str, Any]:
    base = run(SimParams(scheme=scheme, mode="repetition", n_aircraft=200, base_loss=0.1,
                         budget_fraction=0.1, trials=trials, seed=SEED))
    f = base["fragments"]
    p_round = (1 - a) ** f
    med = base["median_s"]
    exp_lat = None if med is None or p_round < 1e-12 else base["mean_s"] / p_round
    return {"scheme": scheme, "forged_fraction": a, "fragments": f,
            "round_success_prob": p_round,
            "expected_latency_s": exp_lat,
            "expected_conflicting_indices": f * a,
            "log2_candidate_combinations": f * a}


def _replay_rows() -> list[dict[str, Any]]:
    sg = get_signer("ed25519")
    pk, sk = sg.keygen()
    rows = []
    t0 = 1_800_000_000
    for chain_s in (600, 3600, 86400):  # chain validity window
        b = Bootstrap(0xABCDEF, b"\x01" * 7, chain_s, 1000, 2, t0, 1, 1)
        sign_bootstrap(sg, sk, b)
        for age in (0, 300, 1800, 7200, 43200, 172800):
            now = t0 + age
            accepted = is_fresh(b, now, max_age_s=0)
            disclosed_frac = min(1.0, max(0.0, (age - 2) / chain_s)) if accepted else 1.0
            rows.append({"attack": "replay", "chain_validity_s": chain_s, "replay_age_s": age,
                         "bootstrap_accepted": accepted,
                         "fraction_of_chain_keys_already_disclosed": disclosed_frac})
    return rows


def _dos_row(scheme: str, policy: str, rate: float, slots_sessions: int, trials: int) -> dict[str, Any]:
    """Fake-session flooding against a bounded session table (FIFO vs pin-most-complete)."""
    rng = np.random.default_rng(np.random.SeedSequence([SEED, 7, int(rate * 100), slots_sessions]))
    f = run(SimParams(scheme=scheme, trials=1, seed=1))["fragments"]
    ps = 0.6
    done_slots = []
    for _ in range(trials):
        table: dict[int, set[int]] = {}
        order: list[int] = []
        genuine = 0
        offset = int(rng.integers(0, f))
        finished = None
        for m in range(f * 40):
            if rng.random() < ps:  # genuine fragment received
                have = table.get(genuine)
                if have is None:
                    if len(table) >= slots_sessions:
                        victim = order[0] if policy == "fifo" else min(
                            order, key=lambda s: len(table[s]))
                        order.remove(victim); del table[victim]
                    table[genuine] = set(); order.append(genuine)
                table[genuine].add((offset + m) % f)
                if len(table[genuine]) == f:
                    finished = m + 1
                    break
            if rng.random() < rate:  # attacker starts/feeds a fake session (15 spare ids)
                fid = int(rng.integers(1, 16))
                if fid not in table:
                    if len(table) >= slots_sessions:
                        victim = order[0] if policy == "fifo" else min(
                            order, key=lambda s: len(table[s]))
                        order.remove(victim); del table[victim]
                    table[fid] = set(); order.append(fid)
                table[fid].add(int(rng.integers(0, f)))
        done_slots.append(finished)
    ok = [d for d in done_slots if d is not None]
    return {"attack": "dos_session_flood", "scheme": scheme, "policy": policy,
            "fake_sessions_per_slot": rate, "table_sessions": slots_sessions, "fragments": f,
            "completion_prob": len(ok) / trials,
            "median_slots": float(np.median(ok)) if ok else None}


def e5_attacks(trials: int = 100) -> Path:
    poison = [_poison_row(s, a, trials) | {"attack": "fragment_poisoning"}
              for s in ("ed25519", "falcon512", "mldsa44", "slhdsa128s")
              for a in (0.0, 0.001, 0.005, 0.01, 0.05)]
    dos = [_dos_row(s, pol, r, tbl, max(20, trials // 2))
           for s in ("ed25519", "falcon512")
           for pol in ("fifo", "pin_most_complete")
           for r in (0.0, 0.05, 0.2, 1.0)
           for tbl in (4,)]
    rows = poison + _replay_rows() + dos
    return write_result(
        "e5_attacks", {"trials": trials}, rows, seed=SEED,
        notes="Modelled attack classes (no tooling). Poisoning: first-copy-wins receiver, round "
              "succeeds only if every kept fragment is genuine. Replay: freshness window check. "
              "DoS: bounded session table under fake-session flooding.")


def e6_merkle() -> Path:
    """Signatures/day vs chain coverage when one PQ signature covers M epoch anchors."""
    interval_s, chain_len = 1.0, 3600  # one chain covers 1 h at 1 s intervals
    rows = []
    for scheme in ("ed25519", "falcon512", "mldsa44", "slhdsa128s"):
        sig = SCHEMES[scheme].sig_bytes
        for m in (1, 4, 16, 64, 256):
            blob = Bootstrap.size() + proof_bytes(m) + sig
            sigs_per_day = 86400 / (m * chain_len * interval_s)
            rows.append({
                "scheme": scheme, "anchors_per_signature": m,
                "coverage_hours": m * chain_len * interval_s / 3600,
                "signatures_per_day": sigs_per_day,
                "proof_bytes": proof_bytes(m), "blob_bytes": blob,
                "fragments": n_fragments(blob),
                "bytes_per_day_per_aircraft_unamortized": 24 * (Bootstrap.size() + sig),
                "bytes_per_receiver_bootstrap": blob,
            })
    return write_result(
        "e6_merkle", {"chain_length": chain_len, "interval_s": interval_s,
                      "hash_len_bytes": 16}, rows, modelled=True,
        notes="Analytic. Receivers still need the signed Merkle root + audit path for the "
              "anchor they join at; amortization reduces how often the *transmitter* signs and "
              "lets one signature be broadcast for many future epochs.")


__all__ = ["e1_sizes", "e2_timing", "e3_latency", "e4_load", "e5_attacks", "e6_merkle",
           "FragmentConfig"]
