from hypothesis import given
from hypothesis import strategies as st

from adsb_pq.sigs import get_signer
from adsb_pq.tesla import (
    Bootstrap,
    TeslaParams,
    TeslaReceiver,
    TeslaSender,
    generate_chain,
    is_fresh,
    merkle,
    sign_bootstrap,
    verify_bootstrap,
    verify_chain_key,
)

P = TeslaParams(t0=1000.0, interval_s=1.0, delay=2, length=50)


@given(st.integers(1, 40), st.integers(0, 40))
def test_valid_chain_keys_verify(length, i):
    i = min(i, length)
    keys = generate_chain(length, seed=b"\x01" * 7)
    assert verify_chain_key(keys[i], i, keys[0], 0)


@given(st.integers(1, 30), st.binary(min_size=7, max_size=7))
def test_altered_key_rejected(i, junk):
    keys = generate_chain(30, seed=b"\x02" * 7)
    if junk != keys[i]:
        assert not verify_chain_key(junk, i, keys[0], 0)


def _flow(t_msg, t_recv):
    s = TeslaSender(P, seed=b"\x03" * 7)
    r = TeslaReceiver(P, s.anchor, max_clock_error=0.1)
    msg = b"pos"
    i, tag = s.authenticate(msg, t_msg)
    buffered = r.receive(msg, tag, i, t_recv)
    j, key = s.disclosure(t_msg + P.delay * P.interval_s)
    return r, buffered, msg, j, key, i


def test_authentic_message_accepted():
    r, buffered, msg, j, key, i = _flow(1005.5, 1005.6)
    assert buffered and j == i
    assert r.on_key(j, key) == [msg]


def test_late_message_rejected_after_disclosure():
    # received after the key for its interval may already have been disclosed
    _, buffered, *_ = _flow(1005.5, 1005.5 + P.delay * P.interval_s + 0.5)
    assert not buffered


def test_forged_key_and_tampered_message_rejected():
    s = TeslaSender(P, seed=b"\x04" * 7)
    r = TeslaReceiver(P, s.anchor)
    i, tag = s.authenticate(b"real", 1010.2)
    r.receive(b"fake", tag, i, 1010.3)
    j, key = s.disclosure(1010.2 + 2)
    assert r.on_key(j, b"\x00" * 7) == []  # forged key
    assert r.on_key(j, key) == []  # tag does not match the tampered message


def test_bootstrap_roundtrip_all_schemes_and_tamper():
    b = Bootstrap(0xABCDEF, b"\x11" * 7, 3600, 1000, 2, 1_800_000_000, 5, 9)
    assert Bootstrap.decode(b.encode()) == b
    for name in ("ed25519", "falcon512", "mldsa44"):
        sg = get_signer(name)
        pk, sk = sg.keygen()
        blob = sign_bootstrap(sg, sk, b)
        assert verify_bootstrap(sg, pk, blob) == b
        bad = bytearray(blob)
        bad[5] ^= 1
        assert verify_bootstrap(sg, pk, bytes(bad)) is None


def test_freshness_window():
    b = Bootstrap(1, b"\x00" * 7, 600, 1000, 2, 1000, 1, 1)
    assert is_fresh(b, 1100, 0)
    assert not is_fresh(b, 1000 + 601, 0)
    assert not is_fresh(b, 900, 0)


@given(st.integers(1, 40), st.data())
def test_merkle_proofs(n, data):
    payloads = [bytes([i]) * 5 for i in range(n)]
    lv = merkle.build_tree(payloads)
    i = data.draw(st.integers(0, n - 1))
    path = merkle.prove(lv, i)
    assert merkle.verify_proof(payloads[i], path, merkle.root(lv))
    assert not merkle.verify_proof(b"other", path, merkle.root(lv))
    assert len(path) * merkle.HASH_LEN <= merkle.proof_bytes(n) + merkle.HASH_LEN
