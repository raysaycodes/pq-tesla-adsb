"""Merkle tree over epoch bootstrap payloads: one PQ signature covers many chain anchors."""

from __future__ import annotations

import hashlib

HASH_LEN = 16  # truncated SHA-256 (128-bit) to keep proofs small


def _h(prefix: bytes, data: bytes) -> bytes:
    return hashlib.sha256(prefix + data).digest()[:HASH_LEN]


def leaf_hash(payload: bytes) -> bytes:
    return _h(b"\x00", payload)


def _node(left: bytes, right: bytes) -> bytes:
    return _h(b"\x01", left + right)


def build_tree(payloads: list[bytes]) -> list[list[bytes]]:
    """Return levels, level[0] = leaves, level[-1] = [root]. Odd nodes are promoted."""
    if not payloads:
        raise ValueError("no leaves")
    level = [leaf_hash(p) for p in payloads]
    levels = [level]
    while len(level) > 1:
        nxt = [_node(level[i], level[i + 1]) if i + 1 < len(level) else level[i]
               for i in range(0, len(level), 2)]
        levels.append(nxt)
        level = nxt
    return levels


def root(levels: list[list[bytes]]) -> bytes:
    return levels[-1][0]


def prove(levels: list[list[bytes]], index: int) -> list[tuple[bytes, bool]]:
    """Return the audit path as (sibling, sibling_is_right) pairs."""
    path: list[tuple[bytes, bool]] = []
    for level in levels[:-1]:
        sib = index ^ 1
        if sib < len(level):
            path.append((level[sib], sib > index))
        index //= 2
    return path


def verify_proof(payload: bytes, path: list[tuple[bytes, bool]], expected_root: bytes) -> bool:
    h = leaf_hash(payload)
    for sib, sib_right in path:
        h = _node(h, sib) if sib_right else _node(sib, h)
    return h == expected_root


def proof_bytes(n_leaves: int) -> int:
    """Worst-case audit-path size in bytes for a tree with n_leaves leaves."""
    depth = max(1, (n_leaves - 1).bit_length()) if n_leaves > 1 else 0
    return depth * HASH_LEN
