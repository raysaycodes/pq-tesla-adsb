"""Loss models for the 1090ES channel. Each yields a boolean success mask per transmission.

Simplification (to be validated against real traces, Stage 3): pure-ALOHA collisions
P(success) = exp(-2G), G = N * rate * duration, plus independent and burst (Gilbert-Elliott) loss.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Protocol

import numpy as np

from adsb_pq.constants import DEFAULT_TX_RATE_HZ, MESSAGE_DURATION_US


class Channel(Protocol):
    def success_mask(self, n: int, rng: np.random.Generator) -> np.ndarray: ...

    def mean_success(self) -> float: ...


@dataclass(frozen=True)
class IndependentLoss:
    loss: float

    def success_mask(self, n: int, rng: np.random.Generator) -> np.ndarray:
        return rng.random(n) >= self.loss

    def mean_success(self) -> float:
        return 1.0 - self.loss


@dataclass(frozen=True)
class AlohaCollision:
    n_aircraft: int
    msg_rate_hz: float = DEFAULT_TX_RATE_HZ
    duration_us: float = MESSAGE_DURATION_US

    @property
    def offered_load(self) -> float:
        return self.n_aircraft * self.msg_rate_hz * self.duration_us * 1e-6

    def mean_success(self) -> float:
        return math.exp(-2.0 * self.offered_load)

    def success_mask(self, n: int, rng: np.random.Generator) -> np.ndarray:
        return rng.random(n) < self.mean_success()


@dataclass(frozen=True)
class GilbertElliott:
    """Two-state burst loss: good state never loses, bad state always loses."""

    p_gb: float  # P(good -> bad)
    p_bg: float  # P(bad -> good)

    @staticmethod
    def from_mean(loss: float, burst_len: float) -> GilbertElliott:
        p_bg = 1.0 / max(burst_len, 1.0)
        p_gb = p_bg * loss / max(1.0 - loss, 1e-9)
        return GilbertElliott(min(p_gb, 1.0), p_bg)

    def mean_success(self) -> float:
        return self.p_bg / (self.p_gb + self.p_bg)

    def success_mask(self, n: int, rng: np.random.Generator) -> np.ndarray:
        # Alternate geometric run lengths (good, bad, good, ...), vectorised.
        mean_cycle = 1.0 / max(self.p_gb, 1e-12) + 1.0 / self.p_bg
        runs = int(n / mean_cycle * 1.5) + 64
        while True:
            good = rng.geometric(max(self.p_gb, 1e-12), runs)
            bad = rng.geometric(self.p_bg, runs)
            lengths = np.empty(2 * runs, dtype=np.int64)
            lengths[0::2], lengths[1::2] = good, bad
            if lengths.sum() >= n:
                break
            runs *= 2
        state = np.repeat(np.tile([True, False], runs), lengths)[:n]
        # Randomise the starting phase so the stream is stationary.
        shift = int(rng.integers(0, max(int(mean_cycle), 1)))
        return np.roll(state, shift)


@dataclass(frozen=True)
class Composite:
    """Receive succeeds only if every component channel succeeds (independent causes)."""

    parts: tuple[Channel, ...]

    def success_mask(self, n: int, rng: np.random.Generator) -> np.ndarray:
        m = np.ones(n, dtype=bool)
        for p in self.parts:
            m &= p.success_mask(n, rng)
        return m

    def mean_success(self) -> float:
        out = 1.0
        for p in self.parts:
            out *= p.mean_success()
        return out


def build_channel(n_aircraft: int, base_loss: float, burst_len: float = 0.0,
                  msg_rate_hz: float = DEFAULT_TX_RATE_HZ) -> Channel:
    parts: list[Channel] = [AlohaCollision(n_aircraft, msg_rate_hz)]
    if base_loss > 0:
        parts.append(GilbertElliott.from_mean(base_loss, burst_len) if burst_len > 1
                     else IndependentLoss(base_loss))
    return parts[0] if len(parts) == 1 else Composite(tuple(parts))
