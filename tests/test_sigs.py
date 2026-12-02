import pytest

from adsb_pq.sigs import SCHEMES, get_signer


@pytest.mark.parametrize("name", list(SCHEMES))
def test_roundtrip_and_tamper(name):
    s = get_signer(name)
    pk, sk = s.keygen()
    sig = s.sign(sk, b"hello")
    assert s.verify(pk, b"hello", sig)
    assert not s.verify(pk, b"hellp", sig)
    bad = bytes([sig[0] ^ 1]) + sig[1:]
    assert not s.verify(pk, b"hello", bad)
    assert not s.verify(pk, b"hello", b"")


@pytest.mark.parametrize("name", list(SCHEMES))
def test_sizes_match_published_constants(name):
    info = SCHEMES[name]
    s = get_signer(name)
    pk, sk = s.keygen()
    sig = s.sign(sk, b"x")
    assert len(pk) == info.pk_bytes
    if info.variable_sig:
        assert len(sig) <= info.sig_bytes
    else:
        assert len(sig) == info.sig_bytes


def test_unknown_scheme():
    with pytest.raises(KeyError):
        get_signer("nope")
