"""Fragmentation and reassembly of a blob into 56-bit ME payloads."""

from __future__ import annotations

from dataclasses import dataclass, field

from adsb_pq.constants import ME_PAYLOAD_BITS


@dataclass(frozen=True)
class FragmentConfig:
    """Header = session | index | total (bits). Remaining ME bits carry data (whole bytes)."""

    me_bits: int = ME_PAYLOAD_BITS
    session_bits: int = 4
    index_bits: int = 14
    total_bits: int = 14

    @property
    def header_bits(self) -> int:
        return self.session_bits + self.index_bits + self.total_bits

    @property
    def payload_bytes(self) -> int:
        return (self.me_bits - self.header_bits) // 8


DEFAULT_CONFIG = FragmentConfig()
LEN_PREFIX = 2  # bytes: true blob length, so zero padding can be stripped


def n_fragments(blob_len: int, cfg: FragmentConfig = DEFAULT_CONFIG) -> int:
    """Number of ME messages needed for a blob of blob_len bytes (incl. length prefix)."""
    return -(-(blob_len + LEN_PREFIX) // cfg.payload_bytes)


@dataclass(frozen=True)
class Fragment:
    session: int
    index: int
    total: int
    data: bytes


def fragment(blob: bytes, session: int, cfg: FragmentConfig = DEFAULT_CONFIG) -> list[Fragment]:
    if len(blob) >= 1 << 16:
        raise ValueError("blob too large")
    if not 0 <= session < 1 << cfg.session_bits:
        raise ValueError("session out of range")
    body = len(blob).to_bytes(LEN_PREFIX, "big") + blob
    size = cfg.payload_bytes
    total = -(-len(body) // size)
    if total >= 1 << cfg.index_bits or total >= 1 << cfg.total_bits:
        raise ValueError("too many fragments for header configuration")
    body = body.ljust(total * size, b"\0")
    return [Fragment(session, i, total, body[i * size:(i + 1) * size]) for i in range(total)]


def pack(f: Fragment, cfg: FragmentConfig = DEFAULT_CONFIG) -> int:
    """Pack a fragment into an integer of cfg.me_bits bits (header high, data low, zero pad)."""
    v = f.session
    v = (v << cfg.index_bits) | f.index
    v = (v << cfg.total_bits) | f.total
    v = (v << (8 * cfg.payload_bytes)) | int.from_bytes(f.data, "big")
    return v << (cfg.me_bits - cfg.header_bits - 8 * cfg.payload_bytes)


def unpack(v: int, cfg: FragmentConfig = DEFAULT_CONFIG) -> Fragment:
    v >>= cfg.me_bits - cfg.header_bits - 8 * cfg.payload_bytes
    data = (v & ((1 << (8 * cfg.payload_bytes)) - 1)).to_bytes(cfg.payload_bytes, "big")
    v >>= 8 * cfg.payload_bytes
    total = v & ((1 << cfg.total_bits) - 1)
    v >>= cfg.total_bits
    index = v & ((1 << cfg.index_bits) - 1)
    v >>= cfg.index_bits
    return Fragment(v & ((1 << cfg.session_bits) - 1), index, total, data)


@dataclass
class Reassembler:
    """Collects fragments per session; keeps at most `max_sessions` (oldest evicted)."""

    max_sessions: int = 4
    _parts: dict[int, dict[int, bytes]] = field(default_factory=dict)
    _totals: dict[int, int] = field(default_factory=dict)

    def add(self, f: Fragment) -> bytes | None:
        """Add a fragment; return the blob once complete, else None."""
        if f.index >= f.total:
            return None
        if f.session not in self._parts:
            if len(self._parts) >= self.max_sessions:
                oldest = next(iter(self._parts))
                del self._parts[oldest], self._totals[oldest]
            self._parts[f.session], self._totals[f.session] = {}, f.total
        if self._totals[f.session] != f.total:
            return None  # inconsistent header; ignore
        self._parts[f.session].setdefault(f.index, f.data)  # first copy wins
        if len(self._parts[f.session]) < f.total:
            return None
        parts = self._parts.pop(f.session)
        del self._totals[f.session]
        body = b"".join(parts[i] for i in range(f.total))
        n = int.from_bytes(body[:LEN_PREFIX], "big")
        return body[LEN_PREFIX:LEN_PREFIX + n]

    def discard(self, session: int) -> None:
        self._parts.pop(session, None)
        self._totals.pop(session, None)
