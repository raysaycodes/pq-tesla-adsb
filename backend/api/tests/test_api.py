import json

import pytest
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


@pytest.fixture
def client():
    return APIClient()


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_schemes(client):
    data = client.get("/api/schemes").json()
    names = {s["name"] for s in data}
    assert {"ed25519", "falcon512", "mldsa44", "slhdsa128s"} <= names
    ml = next(s for s in data if s["name"] == "mldsa44")
    assert ml["sig_bytes"] == 2420 and ml["raw_msgs_no_header"] == 346


def test_results_endpoints(client, settings, tmp_path):
    settings.RESULTS_DIR = tmp_path
    (tmp_path / "e1_sizes.json").write_text(json.dumps({"experiment": "e1_sizes", "rows": []}))
    assert client.get("/api/results").json() == ["e1_sizes"]
    assert client.get("/api/results/e1_sizes").json()["experiment"] == "e1_sizes"
    assert client.get("/api/results/missing").status_code == 404
    assert client.get("/api/results/..%2Fsecret").status_code in (400, 404)
    assert client.get("/api/results/BAD NAME").status_code in (400, 404)


def test_run_ok(client):
    r = client.post("/api/runs", {"scheme": "ed25519", "trials": 10, "base_loss": 0.05,
                                  "mode": "repetition"}, format="json")
    assert r.status_code == 201
    body = r.json()
    assert body["fragments"] > 0 and body["censored_fraction"] == 0
    assert client.get("/api/runs").json()[0]["id"] == body["id"]


@pytest.mark.parametrize("bad", [
    {"scheme": "nope"}, {"mode": "nope"}, {"trials": 100000}, {"trials": 0},
    {"base_loss": 1.5}, {"base_loss": -0.1}, {"n_aircraft": 10**9}, {"budget_fraction": 0},
    {"merkle_leaves": 0}, {"trials": "abc"},
])
def test_run_rejects_bad_params(client, bad):
    r = client.post("/api/runs", bad, format="json")
    assert r.status_code == 400
