"""CLI: python -m adsb_pq.bench {sizes,timing,latency,load,attacks,merkle,figures,all}."""

from __future__ import annotations

import argparse

from adsb_pq.bench import experiments as ex
from adsb_pq.bench.calibrate import calibrate

COMMANDS = {
    "sizes": lambda a: ex.e1_sizes(),
    "timing": lambda a: ex.e2_timing(a.iterations),
    "latency": lambda a: ex.e3_latency(a.trials),
    "load": lambda a: ex.e4_load(max(20, a.trials // 2)),
    "attacks": lambda a: ex.e5_attacks(max(20, a.trials // 2)),
    "merkle": lambda a: ex.e6_merkle(),
}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="adsb_pq.bench")
    ap.add_argument("command", choices=[*COMMANDS, "figures", "all", "calibrate"])
    ap.add_argument("trace", nargs="?", help="CSV trace for the calibrate command")
    ap.add_argument("--trials", type=int, default=200)
    ap.add_argument("--iterations", type=int, default=20)
    a = ap.parse_args(argv)
    if a.command == "calibrate":
        import json
        from pathlib import Path

        if not a.trace:
            ap.error("calibrate needs a CSV trace path")
        print(json.dumps(calibrate(Path(a.trace)), indent=1))
        return
    todo = list(COMMANDS) if a.command == "all" else [a.command]
    for name in todo:
        if name == "figures":
            continue
        print(f"[{name}] ...", flush=True)
        print(f"[{name}] wrote {COMMANDS[name](a)}", flush=True)
    if a.command in ("figures", "all"):
        from adsb_pq.bench.figures import make_figures

        for p in make_figures():
            print(f"[figures] wrote {p}")


if __name__ == "__main__":
    main()
