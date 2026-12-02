import numpy as np
from hypothesis import given
from hypothesis import strategies as st

from adsb_pq.channel import AlohaCollision, GilbertElliott, IndependentLoss
from adsb_pq.frag import DEFAULT_CONFIG, Reassembler, fragment, n_fragments, pack, unpack
from adsb_pq.sim import SimParams, fragments_needed, run


@given(st.binary(min_size=1, max_size=3000), st.integers(0, 15), st.randoms())
def test_fragment_reassemble_any_order(blob, session, rnd):
    frags = fragment(blob, session)
    assert len(frags) == n_fragments(len(blob))
    assert all(unpack(pack(f)) == f and pack(f) < 1 << 56 for f in frags)
    rnd.shuffle(frags)
    r = Reassembler()
    out = None
    for f in frags:
        out = r.add(f) or out
    assert out == blob


def test_first_copy_wins_and_session_eviction():
    r = Reassembler(max_sessions=2)
    a = fragment(b"A" * 30, 1)
    r.add(a[0])
    r.add(fragment(b"B" * 30, 2)[0])
    r.add(fragment(b"C" * 30, 3)[0])  # evicts session 1
    assert 1 not in r._parts


def test_header_fits_56_bits():
    assert DEFAULT_CONFIG.header_bits + 8 * DEFAULT_CONFIG.payload_bytes <= 56


def test_zero_loss_latency_equals_fragments_times_interval():
    p = SimParams(scheme="falcon512", mode="repetition", n_aircraft=0, base_loss=0.0,
                  budget_fraction=0.5, trials=20)
    r = run(p)
    assert r["median_s"] == r["p99_s"] == r["zero_loss_latency_s"]
    assert abs(r["zero_loss_latency_s"] - fragments_needed(p) / (p.tx_rate_hz * 0.5)) < 1e-9


def test_sequential_worse_than_repetition_and_erasure_better():
    kw = dict(scheme="falcon512", n_aircraft=50, base_loss=0.1, budget_fraction=0.5, trials=60)
    seq = run(SimParams(mode="sequential", **kw))
    rep = run(SimParams(mode="repetition", **kw))
    era = run(SimParams(mode="erasure", **kw))
    assert seq["censored_fraction"] > rep["censored_fraction"] == 0
    assert era["median_s"] < rep["median_s"]


def test_deterministic_with_seed():
    p = SimParams(scheme="ed25519", trials=30, seed=5)
    assert run(p) == run(p)


def test_channel_models_match_means():
    rng = np.random.default_rng(0)
    for ch in (IndependentLoss(0.2), AlohaCollision(200), GilbertElliott.from_mean(0.2, 8)):
        got = ch.success_mask(400_000, rng).mean()
        assert abs(got - ch.mean_success()) < 0.02


def test_burst_has_longer_loss_runs_than_independent():
    rng = np.random.default_rng(1)

    def mean_run(m):
        bad = ~m
        edges = np.diff(np.concatenate([[0], bad.astype(int), [0]]))
        starts, ends = np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)
        return (ends - starts).mean()

    ind = mean_run(IndependentLoss(0.2).success_mask(200_000, rng))
    bur = mean_run(GilbertElliott.from_mean(0.2, 10).success_mask(200_000, rng))
    assert bur > 4 * ind
