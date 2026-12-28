"""Statistics for benchmark evaluation results.

Everything here works on the simplest honest unit of evaluation: a
list of per-task outcomes (1 = pass, 0 = fail) for one model run, or
two aligned lists for a paired comparison on the same tasks.

Methods:
- pass_rate: the observed proportion.
- bootstrap_ci: percentile bootstrap confidence interval for a pass
  rate. Resampling tasks with replacement is the right unit because
  tasks, not tokens, are the independent observations.
- paired_comparison: for two runs over the SAME task set. Reports the
  observed difference, a paired bootstrap interval for that
  difference, and the discordant counts (tasks only A passed, tasks
  only B passed). Pairing removes task-difficulty noise, which is why
  it detects smaller real differences than comparing two independent
  intervals.
- sample_size_two_proportions: normal-approximation planning number
  for "how many tasks per run do we need to detect a difference of
  delta between two pass rates", the question to answer BEFORE
  spending money on a bigger benchmark run.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass


def pass_rate(outcomes: list[int]) -> float:
    """Observed pass proportion of a run."""
    if not outcomes:
        raise ValueError("outcomes must not be empty")
    if any(o not in (0, 1) for o in outcomes):
        raise ValueError("outcomes must be 0/1")
    return sum(outcomes) / len(outcomes)


def bootstrap_ci(
    outcomes: list[int],
    confidence: float = 0.95,
    n_resamples: int = 10_000,
    seed: int = 12345,
) -> tuple[float, float]:
    """Percentile bootstrap CI for the pass rate of one run."""
    if not 0.0 < confidence < 1.0:
        raise ValueError("confidence must be between 0 and 1")
    n = len(outcomes)
    if n == 0:
        raise ValueError("outcomes must not be empty")
    rng = random.Random(seed)
    rates = []
    for _ in range(n_resamples):
        total = 0
        for _ in range(n):
            total += outcomes[rng.randrange(n)]
        rates.append(total / n)
    rates.sort()
    alpha = 1.0 - confidence
    lo_idx = int((alpha / 2) * n_resamples)
    hi_idx = min(n_resamples - 1, int((1 - alpha / 2) * n_resamples))
    return rates[lo_idx], rates[hi_idx]


@dataclass
class PairedResult:
    rate_a: float
    rate_b: float
    difference: float  # rate_b - rate_a
    ci_low: float
    ci_high: float
    only_a: int  # tasks A passed and B failed
    only_b: int  # tasks B passed and A failed
    n_tasks: int

    @property
    def significant(self) -> bool:
        """True when the interval for the difference excludes zero."""
        return self.ci_low > 0.0 or self.ci_high < 0.0


def paired_comparison(
    run_a: list[int],
    run_b: list[int],
    confidence: float = 0.95,
    n_resamples: int = 10_000,
    seed: int = 12345,
) -> PairedResult:
    """Paired comparison of two runs over the same tasks.

    run_a and run_b must be aligned: index i is the same task in both.
    The bootstrap resamples TASKS (pairs), preserving the pairing.
    """
    if len(run_a) != len(run_b):
        raise ValueError("paired runs must cover the same number of tasks")
    n = len(run_a)
    if n == 0:
        raise ValueError("runs must not be empty")
    rate_a = pass_rate(run_a)
    rate_b = pass_rate(run_b)
    only_a = sum(1 for a, b in zip(run_a, run_b) if a == 1 and b == 0)
    only_b = sum(1 for a, b in zip(run_a, run_b) if a == 0 and b == 1)

    rng = random.Random(seed)
    diffs = []
    for _ in range(n_resamples):
        total = 0
        for _ in range(n):
            i = rng.randrange(n)
            total += run_b[i] - run_a[i]
        diffs.append(total / n)
    diffs.sort()
    alpha = 1.0 - confidence
    lo_idx = int((alpha / 2) * n_resamples)
    hi_idx = min(n_resamples - 1, int((1 - alpha / 2) * n_resamples))
    return PairedResult(
        rate_a=rate_a,
        rate_b=rate_b,
        difference=rate_b - rate_a,
        ci_low=diffs[lo_idx],
        ci_high=diffs[hi_idx],
        only_a=only_a,
        only_b=only_b,
        n_tasks=n,
    )


# z-values for the common (alpha, power) pairs used in planning.
_Z = {
    0.05: 1.959964,  # two-sided alpha = 0.05
    0.01: 2.575829,  # two-sided alpha = 0.01
}
_Z_POWER = {
    0.80: 0.841621,
    0.90: 1.281552,
}


def sample_size_two_proportions(
    baseline_rate: float,
    delta: float,
    alpha: float = 0.05,
    power: float = 0.80,
) -> int:
    """Tasks per run needed to detect a pass-rate difference of delta.

    Normal approximation for two independent proportions, equal group
    sizes. This is a planning estimate, not a guarantee: real
    benchmarks also carry task-correlation and grading noise, so treat
    the result as a floor and round up.
    """
    if alpha not in _Z:
        raise ValueError(f"alpha must be one of {sorted(_Z)}")
    if power not in _Z_POWER:
        raise ValueError(f"power must be one of {sorted(_Z_POWER)}")
    if not 0.0 < baseline_rate < 1.0:
        raise ValueError("baseline_rate must be between 0 and 1")
    p1 = baseline_rate
    p2 = baseline_rate + delta
    if not 0.0 < p2 < 1.0:
        raise ValueError("baseline_rate + delta must be between 0 and 1")
    if delta == 0:
        raise ValueError("delta must be non-zero")
    p_bar = (p1 + p2) / 2
    z_a = _Z[alpha]
    z_b = _Z_POWER[power]
    numerator = (
        z_a * math.sqrt(2 * p_bar * (1 - p_bar))
        + z_b * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))
    ) ** 2
    return math.ceil(numerator / (delta**2))
