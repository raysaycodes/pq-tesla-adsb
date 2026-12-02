import json
from pathlib import Path

import pytest

RESULTS = Path(__file__).resolve().parents[1] / "results"
FILES = sorted(p for p in RESULTS.glob("e*.json"))


def test_expected_result_files_exist():
    names = {p.stem for p in FILES}
    assert {"e1_sizes", "e2_timing", "e3_latency", "e4_load", "e5_attacks", "e6_merkle"} <= names


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_envelope(path):
    doc = json.loads(path.read_text(encoding="utf-8"))
    assert doc["schema_version"] == 1
    assert doc["experiment"] == path.stem
    for key in ("git_commit", "libraries", "hardware", "seed", "modelled", "notes"):
        assert key in doc["meta"]
    assert doc["rows"]


def test_e1_matches_published_sizes():
    rows = {r["scheme"]: r for r in json.loads((RESULTS / "e1_sizes.json").read_text())["rows"]}
    assert rows["mldsa44"]["sig_bytes_published"] == 2420
    assert rows["mldsa44"]["raw_msgs_no_header"] == 346  # matches the action plan's table
    assert rows["slhdsa128s"]["raw_msgs_no_header"] == 1123
    assert rows["ed25519"]["raw_msgs_no_header"] == 10
