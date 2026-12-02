"""Signature schemes: Ed25519 baseline + NIST PQ families (via pqcrypto)."""

from adsb_pq.sigs.base import SchemeInfo, Signer

_P = "pqcrypto.sign."

# Sizes are the published constants (FIPS 204 / FIPS 205 / Falcon spec / RFC 8032).
_TABLE: list[tuple[SchemeInfo, str | None]] = [
    (SchemeInfo("ed25519", "Ed25519 (baseline)", "classical", "RFC 8032", 32, 64), None),
    (SchemeInfo("falcon512", "Falcon-512", "lattice", "Falcon spec", 897, 666, True),
     _P + "falcon_512"),
    (SchemeInfo("falcon1024", "Falcon-1024", "lattice", "Falcon spec", 1793, 1280, True),
     _P + "falcon_1024"),
    (SchemeInfo("mldsa44", "ML-DSA-44", "lattice", "FIPS 204", 1312, 2420), _P + "ml_dsa_44"),
    (SchemeInfo("mldsa65", "ML-DSA-65", "lattice", "FIPS 204", 1952, 3309), _P + "ml_dsa_65"),
    (SchemeInfo("slhdsa128s", "SLH-DSA-128s", "hash", "FIPS 205", 32, 7856),
     _P + "sphincs_sha2_128s_simple"),
    (SchemeInfo("slhdsa128f", "SLH-DSA-128f", "hash", "FIPS 205", 32, 17088),
     _P + "sphincs_sha2_128f_simple"),
]

SCHEMES: dict[str, SchemeInfo] = {i.name: i for i, _ in _TABLE}
_BACKENDS = {i.name: b for i, b in _TABLE}


def get_signer(name: str) -> Signer:
    if name not in SCHEMES:
        raise KeyError(f"unknown scheme {name!r}; choose from {sorted(SCHEMES)}")
    return Signer(SCHEMES[name], _BACKENDS[name])


__all__ = ["SCHEMES", "SchemeInfo", "Signer", "get_signer"]
