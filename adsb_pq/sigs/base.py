"""Unified signature interface and scheme metadata."""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SchemeInfo:
    """Published size constants for a signature scheme (bytes)."""

    name: str
    label: str
    family: str
    standard: str
    pk_bytes: int
    sig_bytes: int  # maximum / nominal signature size
    variable_sig: bool = False


class Signer:
    """Sign/verify wrapper with a uniform API: keygen(), sign(sk, msg), verify(pk, msg, sig)."""

    def __init__(self, info: SchemeInfo, backend: str | None):
        self.info = info
        self._backend = backend

    @property
    def name(self) -> str:
        return self.info.name

    def _mod(self) -> Any:
        assert self._backend is not None
        return importlib.import_module(self._backend)

    def keygen(self) -> tuple[bytes, bytes]:
        """Return (public_key, secret_key)."""
        if self._backend is None:
            from cryptography.hazmat.primitives import serialization as s
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

            k = Ed25519PrivateKey.generate()
            sk = k.private_bytes(s.Encoding.Raw, s.PrivateFormat.Raw, s.NoEncryption())
            pk = k.public_key().public_bytes(s.Encoding.Raw, s.PublicFormat.Raw)
            return pk, sk
        pk, sk = self._mod().generate_keypair()
        return bytes(pk), bytes(sk)

    def sign(self, sk: bytes, msg: bytes) -> bytes:
        if self._backend is None:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

            return Ed25519PrivateKey.from_private_bytes(sk).sign(msg)
        return bytes(self._mod().sign(sk, msg))

    def verify(self, pk: bytes, msg: bytes, sig: bytes) -> bool:
        """Return True iff sig is valid. Never raises on malformed input."""
        try:
            if self._backend is None:
                from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

                Ed25519PublicKey.from_public_bytes(pk).verify(sig, msg)
                return True
            return bool(self._mod().verify(pk, msg, sig))
        except Exception:
            return False
