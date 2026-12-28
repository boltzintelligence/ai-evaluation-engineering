"""Synthetic benchmark task generation with hidden-test validation.

Hand-written benchmark tasks do not scale, and unvalidated synthetic
tasks are worse than none: a generated task with a wrong expected
answer or a test that cannot fail teaches the benchmark to lie. This
pipeline applies the same discipline used for hand-written tasks:

1. A seed task defines a prompt template, parameter samplers, a
   reference implementation, a hidden-test generator, and a set of
   mutant implementations with planted bugs.
2. Each generated variant is validated before it is accepted:
   - the prompt renders completely (no unfilled slots),
   - the reference implementation passes every generated hidden test,
   - every mutant FAILS at least one hidden test. A variant whose
     tests a known-buggy solution can pass is non-discriminating and
     is rejected, however nice its prompt looks.
3. Duplicate parameter sets are rejected, and the pipeline reports
   its rejection rate and the reasons. A pipeline that accepts
   everything it generates is not validating anything.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Callable

Sampler = Callable[[random.Random], Any]
TestCase = tuple[tuple, Any]  # (args, expected)


@dataclass
class SeedTask:
    id: str
    prompt_template: str  # str.format fields filled from params
    param_samplers: dict[str, Sampler]
    reference: Callable[..., Any]
    test_cases: Callable[[dict, Callable[..., Any]], list[TestCase]]
    mutants: list[Callable[..., Any]] = field(default_factory=list)


@dataclass
class Variant:
    seed_id: str
    params: dict
    prompt: str


@dataclass
class Rejection:
    params: dict
    reasons: list[str]


@dataclass
class GenerationReport:
    seed_id: str
    requested: int
    accepted: list[Variant]
    rejected: list[Rejection]

    @property
    def rejection_rate(self) -> float:
        total = len(self.accepted) + len(self.rejected)
        return len(self.rejected) / total if total else 0.0


def _run_cases(fn: Callable[..., Any], cases: list[TestCase]) -> int:
    """Number of cases fn gets wrong. Exceptions count as failures."""
    failures = 0
    for args, expected in cases:
        try:
            got = fn(*args)
        except Exception:
            failures += 1
            continue
        if got != expected:
            failures += 1
    return failures


def validate_variant(seed: SeedTask, variant: Variant) -> list[str]:
    """Return rejection reasons for a variant; empty list = accepted."""
    reasons: list[str] = []
    try:
        rendered = seed.prompt_template.format(**variant.params)
    except (KeyError, IndexError) as exc:
        return [f"prompt does not render: {exc}"]
    if rendered != variant.prompt:
        reasons.append("prompt does not match its template rendering")
    if "{" in variant.prompt or "}" in variant.prompt:
        reasons.append("prompt contains unfilled slots")

    cases = seed.test_cases(variant.params, seed.reference)
    if not cases:
        reasons.append("no hidden tests generated")
        return reasons
    if _run_cases(seed.reference, cases) > 0:
        reasons.append("reference implementation fails its own hidden tests")
    for idx, mutant in enumerate(seed.mutants):
        if _run_cases(mutant, cases) == 0:
            reasons.append(
                f"mutant {idx} passes every hidden test; variant is non-discriminating"
            )
    return reasons


def generate_variants(
    seed: SeedTask, count: int, rng_seed: int = 20261227
) -> GenerationReport:
    """Generate and validate `count` variants of a seed task."""
    rng = random.Random(rng_seed)
    accepted: list[Variant] = []
    rejected: list[Rejection] = []
    seen: set[tuple] = set()
    for _ in range(count):
        params = {name: sampler(rng) for name, sampler in seed.param_samplers.items()}
        key = tuple(sorted(params.items()))
        if key in seen:
            rejected.append(Rejection(params, ["duplicate parameter set"]))
            continue
        seen.add(key)
        try:
            prompt = seed.prompt_template.format(**params)
        except (KeyError, IndexError) as exc:
            rejected.append(Rejection(params, [f"prompt does not render: {exc}"]))
            continue
        variant = Variant(seed_id=seed.id, params=params, prompt=prompt)
        reasons = validate_variant(seed, variant)
        if reasons:
            rejected.append(Rejection(params, reasons))
        else:
            accepted.append(variant)
    return GenerationReport(
        seed_id=seed.id, requested=count, accepted=accepted, rejected=rejected
    )
