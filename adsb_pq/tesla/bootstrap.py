"""Bootstrap object: the signed TESLA commitment delivered over the 1090ES channel."""

from __future__ import annotations

import struct
from dataclasses import dataclass

from adsb_pq.sigs import Signer

DOMAIN = b"PQ-TESLA-ADSB-v1"
# icao(3) | anchor(key_bytes) | chain_len(4) | interval_ms(4) | delay(1) | t0(4)
# | epoch(2) | key_id(2)


@dataclass(frozen=True)
class Bootstrap:
    icao: int  # 24-bit
    anchor: bytes
    chain_length: int
    interval_ms: int
    delay: int
    start_time: int  # unix seconds
    epoch_id: int
    key_id: int

    def encode(self) -> bytes:
        return (
            self.icao.to_bytes(3, "big")
            + self.anchor
            + struct.pack(">IIBIHH", self.chain_length, self.interval_ms, self.delay,
                          self.start_time, self.epoch_id, self.key_id)
        )

    @staticmethod
    def decode(data: bytes, key_bytes: int = 7) -> Bootstrap:
        n = 3 + key_bytes + struct.calcsize(">IIBIHH")
        if len(data) != n:
            raise ValueError("bad bootstrap length")
        icao = int.from_bytes(data[:3], "big")
        anchor = data[3:3 + key_bytes]
        cl, ims, d, t0, ep, kid = struct.unpack(">IIBIHH", data[3 + key_bytes:])
        return Bootstrap(icao, anchor, cl, ims, d, t0, ep, kid)

    @staticmethod
    def size(key_bytes: int = 7) -> int:
        return 3 + key_bytes + struct.calcsize(">IIBIHH")


def sign_bootstrap(signer: Signer, sk: bytes, b: Bootstrap) -> bytes:
    """Return the wire blob: payload || signature."""
    payload = b.encode()
    return payload + signer.sign(sk, DOMAIN + payload)


def verify_bootstrap(
    signer: Signer, pk: bytes, blob: bytes, key_bytes: int = 7
) -> Bootstrap | None:
    """Return the Bootstrap if the signature verifies, else None."""
    n = Bootstrap.size(key_bytes)
    payload, sig = blob[:n], blob[n:]
    if len(payload) != n or not signer.verify(pk, DOMAIN + payload, sig):
        return None
    return Bootstrap.decode(payload, key_bytes)


def is_fresh(b: Bootstrap, now: float, max_age_s: float) -> bool:
    """Replay check: accept only if the chain has started and is within its validity window."""
    end = b.start_time + b.chain_length * b.interval_ms / 1000
    return b.start_time - max_age_s <= now <= end
