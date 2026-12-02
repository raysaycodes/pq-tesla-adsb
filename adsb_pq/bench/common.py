"""Shared helpers: result envelope with provenance, paths."""

from __future__ import annotations

import json
import os
import platform
import subprocess
from importlib import metadata
from pathlib import Path
from typing import Any

from adsb_pq.constants import SCHEMA_VERSION

RESULTS_DIR = Path(os.environ.get("ADSB_RESULTS_DIR", Path(__file__).resolve().parents[2] / "results"))


def git_commit() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                             cwd=Path(__file__).resolve().parents[2], timeout=10)
        return out.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def lib_versions() -> dict[str, str]:
    out: dict[str, str] = {"python": platform.python_version()}
    for pkg in ("numpy", "simpy", "cryptography", "pqcrypto"):
        try:
            out[pkg] = metadata.version(pkg)
        except metadata.PackageNotFoundError:
            out[pkg] = "n/a"
    return out


def hardware() -> dict[str, Any]:
    return {"machine": platform.machine(), "processor": platform.processor(),
            "system": f"{platform.system()} {platform.release()}", "cpu_count": os.cpu_count()}


def write_result(experiment: str, params: dict[str, Any], rows: list[dict[str, Any]],
                 *, seed: int | None = None, notes: str = "", modelled: bool = True,
                 extra: dict[str, Any] | None = None) -> Path:
    """Write results/<experiment>.json with the common envelope (see results/schema.json)."""
    doc: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "experiment": experiment,
        "meta": {"git_commit": git_commit(), "libraries": lib_versions(), "hardware": hardware(),
                 "seed": seed, "modelled": modelled, "notes": notes},
        "params": params,
        "rows": rows,
    }
    if extra:
        doc.update(extra)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    path = RESULTS_DIR / f"{experiment}.json"
    path.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    return path


def read_result(experiment: str) -> dict[str, Any]:
    doc: dict[str, Any] = json.loads(
        (RESULTS_DIR / f"{experiment}.json").read_text(encoding="utf-8"))
    return doc
