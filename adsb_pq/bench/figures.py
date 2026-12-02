"""Figures generated from results/*.json only (never hand-edited)."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from adsb_pq.bench.common import RESULTS_DIR, read_result  # noqa: E402

FIG_DIR = RESULTS_DIR.parent / "docs" / "figures"


def make_figures() -> list[Path]:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    doc = read_result("e3_latency")
    rows = [r for r in doc["rows"] if r["mode"] == "repetition" and r["n_aircraft"] == 200]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for scheme in dict.fromkeys(r["scheme"] for r in rows):
        pts = [(r["base_loss"] * 100, r["median_s"]) for r in rows
               if r["scheme"] == scheme and r["median_s"] is not None]
        ax.plot(*zip(*pts, strict=True), marker="o", label=scheme)
    ax.set_yscale("log")
    ax.set_xlabel("independent loss (%)")
    ax.set_ylabel("median bootstrap latency (s)")
    ax.set_title("E3b repetition carousel, 200 aircraft, 10% budget (modelled)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    out = FIG_DIR / "e3_latency.png"
    fig.tight_layout()
    fig.savefig(out, dpi=140)
    plt.close(fig)
    return [out]
