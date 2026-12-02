"""E7 tooling: calibrate the channel model from a real ADS-B trace.

Input: CSV with header and columns `timestamp` (seconds, float) and `icao` (hex string), e.g.
exported from pyModeS-decoded RTL-SDR captures or OpenSky state data. Optional column `df`
restricts to DF17 (ADS-B) frames. No real trace ships with this repository, so E7 has NOT been run.
"""

from __future__ import annotations

import csv
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

from adsb_pq.constants import MESSAGE_DURATION_US


def calibrate(path: Path, window_s: float = 1.0) -> dict[str, Any]:
    per_aircraft: dict[str, int] = defaultdict(int)
    windows: dict[int, set[str]] = defaultdict(set)
    first = last = None
    n = 0
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if "df" in row and row["df"] not in ("", None) and int(row["df"]) != 17:
                continue
            t, icao = float(row["timestamp"]), row["icao"].strip().lower()
            first = t if first is None else min(first, t)
            last = t if last is None else max(last, t)
            per_aircraft[icao] += 1
            windows[int(t // window_s)].add(icao)
            n += 1
    if n == 0 or first is None or last is None or last <= first:
        raise ValueError("trace has too few ADS-B messages to calibrate")
    span = last - first
    density = sum(len(v) for v in windows.values()) / len(windows)
    rate = n / span / max(density, 1.0)  # mean messages/s per aircraft in view
    g = n / span * MESSAGE_DURATION_US * 1e-6  # offered load as seen by this receiver
    return {
        "messages": n, "span_s": span, "distinct_aircraft": len(per_aircraft),
        "mean_aircraft_in_view": density, "msg_rate_per_aircraft_hz": rate,
        "offered_load_G": g, "aloha_success_exp_minus_2G": math.exp(-2 * g),
        "note": "Feed mean_aircraft_in_view and msg_rate_per_aircraft_hz into SimParams "
                "(n_aircraft, tx_rate_hz) and re-run E3/E4.",
    }
