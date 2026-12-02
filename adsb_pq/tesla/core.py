"""TESLA (RFC 4082 style) broadcast authentication: hash chain, schedule, sender, receiver.

Keys are truncated to `key_bytes` (default 7 = 56 bits, so one key disclosure fits one 1090ES ME
payload). That is a deliberate, security-reducing trade-off; see docs/design.md.
"""

from __future__ import annotations

import hashlib
import hmac
import os
from dataclasses import dataclass, field


def chain_hash(key: bytes) -> bytes:
    """One-way chain function F: K_{i-1} = F(K_i)."""
    return hashlib.sha256(b"F" + key).digest()[: len(key)]


def derive_mac_key(key: bytes) -> bytes:
    """MAC key K'_i = F'(K_i), distinct from the chain function."""
    return hashlib.sha256(b"M" + key).digest()[: max(len(key), 16)]


def mac_tag(key: bytes, msg: bytes, mac_bits: int) -> bytes:
    full = hmac.new(derive_mac_key(key), msg, hashlib.sha256).digest()
    return full[: -(-mac_bits // 8)]


def generate_chain(length: int, key_bytes: int = 7, seed: bytes | None = None) -> list[bytes]:
    """Return keys [K_0 .. K_length]; K_0 is the anchor, K_length the random seed."""
    last = seed if seed is not None else os.urandom(key_bytes)
    if len(last) != key_bytes:
        raise ValueError("seed length must equal key_bytes")
    keys = [last]
    for _ in range(length):
        keys.append(chain_hash(keys[-1]))
    keys.reverse()
    return keys


def verify_chain_key(key: bytes, index: int, known_key: bytes, known_index: int) -> bool:
    """Check that `key` (claimed index) hashes down to an already-authentic key."""
    if index < known_index or len(key) != len(known_key):
        return False
    k = key
    for _ in range(index - known_index):
        k = chain_hash(k)
    return hmac.compare_digest(k, known_key)


@dataclass(frozen=True)
class TeslaParams:
    t0: float  # chain start time (s)
    interval_s: float  # interval duration
    delay: int  # disclosure delay d, in intervals
    length: int  # number of intervals
    key_bytes: int = 7
    mac_bits: int = 32

    def interval(self, t: float) -> int:
        return int((t - self.t0) // self.interval_s)


class TeslaSender:
    def __init__(self, params: TeslaParams, seed: bytes | None = None):
        self.params = params
        self.keys = generate_chain(params.length, params.key_bytes, seed)

    @property
    def anchor(self) -> bytes:
        return self.keys[0]

    def authenticate(self, msg: bytes, t: float) -> tuple[int, bytes]:
        """MAC `msg` with the key of the current interval; return (interval, tag)."""
        i = self.params.interval(t)
        if not 1 <= i <= self.params.length:
            raise ValueError("outside chain lifetime")
        return i, mac_tag(self.keys[i], msg, self.params.mac_bits)

    def disclosure(self, t: float) -> tuple[int, bytes] | None:
        """Key disclosed during the interval containing t: K_{i-d}."""
        j = self.params.interval(t) - self.params.delay
        if j < 1 or j > self.params.length:
            return None
        return j, self.keys[j]


@dataclass
class TeslaReceiver:
    """Receiver bootstrapped with an authentic anchor (e.g. from a verified PQ bootstrap)."""

    params: TeslaParams
    anchor: bytes
    max_clock_error: float = 0.1  # seconds; loose synchronization bound
    _key: bytes = field(init=False)
    _key_index: int = field(init=False, default=0)
    _buffer: list[tuple[bytes, bytes, int]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._key = self.anchor

    def receive(self, msg: bytes, tag: bytes, interval: int, t_recv: float) -> bool:
        """Buffer msg if the TESLA security condition holds; else reject it.

        Safe iff the sender cannot yet have disclosed K_interval, assuming the sender's clock is at
        most max_clock_error ahead of ours: interval_max(t_recv) < interval + d.
        """
        latest = self.params.interval(t_recv + self.max_clock_error)
        if latest >= interval + self.params.delay or interval > self.params.length:
            return False
        self._buffer.append((msg, tag, interval))
        return True

    def on_key(self, index: int, key: bytes) -> list[bytes]:
        """Process a disclosed key; return messages that are now authenticated."""
        if not verify_chain_key(key, index, self._key, self._key_index):
            return []
        if index > self._key_index:
            self._key, self._key_index = key, index
        ok: list[bytes] = []
        keep: list[tuple[bytes, bytes, int]] = []
        for msg, tag, i in self._buffer:
            if i > index:
                keep.append((msg, tag, i))
                continue
            k = key
            for _ in range(index - i):
                k = chain_hash(k)
            if hmac.compare_digest(mac_tag(k, msg, self.params.mac_bits), tag):
                ok.append(msg)
        self._buffer = keep
        return ok
