"""Core data types describing a vanilla equity option and its market."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Sequence


class OptionType(str, Enum):
    CALL = "call"
    PUT = "put"

    @property
    def sign(self) -> int:
        """+1 for a call payoff, -1 for a put payoff."""
        return 1 if self is OptionType.CALL else -1


class ExerciseStyle(str, Enum):
    EUROPEAN = "european"   # exercisable only at maturity
    BERMUDAN = "bermudan"   # exercisable on a discrete set of dates
    AMERICAN = "american"   # exercisable at any time up to maturity


@dataclass(frozen=True)
class Option:
    """A vanilla option plus the flat Black-Scholes-Merton market around it.

    Times are expressed in years; rates and volatility are continuously
    compounded / annualised.  A Bermudan option additionally carries the set of
    exercise times (as year fractions) at which early exercise is permitted.
    """
    option_type: OptionType
    strike: float
    spot: float
    maturity: float                 # T, in years
    volatility: float               # sigma
    rate: float                     # continuously-compounded risk-free rate r
    dividend: float = 0.0           # continuous dividend yield q
    exercise: ExerciseStyle = ExerciseStyle.EUROPEAN
    exercise_times: Sequence[float] = field(default_factory=tuple)

    def payoff(self, spot_at_exercise):
        """Intrinsic value given the underlying level at exercise."""
        return __import__("numpy").maximum(
            self.option_type.sign * (spot_at_exercise - self.strike), 0.0
        )

    def with_(self, **changes) -> "Option":
        """Return a copy with selected fields overridden (handy for sweeps)."""
        from dataclasses import replace
        return replace(self, **changes)
