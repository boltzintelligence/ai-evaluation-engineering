"""Tests for evalstats: statistics and synthetic task validation.

Run from this directory:  python -m pytest tests -q
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evalstats import (  # noqa: E402
    bootstrap_ci,
    paired_comparison,
    pass_rate,
    sample_size_two_proportions,
)
from evalstats.synthetic import SeedTask, Variant, generate_variants, validate_variant  # noqa: E402


# --- pass rate -----------------------------------------------------------

def test_pass_rate():
    assert pass_rate([1, 1, 0, 1]) == 0.75


def test_pass_rate_rejects_empty_and_non_binary():
    with pytest.raises(ValueError):
        pass_rate([])
    with pytest.raises(ValueError):
        pass_rate([1, 2, 0])


# --- bootstrap confidence interval ---------------------------------------

def test_bootstrap_ci_is_deterministic_and_brackets_the_rate():
    outcomes = [1] * 62 + [0] * 38
    lo, hi = bootstrap_ci(outcomes, n_resamples=2_000)
    assert (lo, hi) == bootstrap_ci(outcomes, n_resamples=2_000)
    assert lo < 0.62 < hi
    assert 0.0 <= lo <= hi <= 1.0


def test_bootstrap_ci_narrows_with_more_tasks():
    small = [1] * 62 + [0] * 38
    large = [1] * 620 + [0] * 380
    lo_s, hi_s = bootstrap_ci(small, n_resamples=2_000)
    lo_l, hi_l = bootstrap_ci(large, n_resamples=2_000)
    assert (hi_l - lo_l) < (hi_s - lo_s)


def test_bootstrap_ci_rejects_bad_confidence():
    with pytest.raises(ValueError):
        bootstrap_ci([1, 0], confidence=1.5)


# --- paired comparison -----------------------------------------------------

def _paired(both_pass, only_a, only_b, both_fail):
    run_a = [1] * both_pass + [1] * only_a + [0] * only_b + [0] * both_fail
    run_b = [1] * both_pass + [0] * only_a + [1] * only_b + [0] * both_fail
    return run_a, run_b


def test_paired_comparison_detects_a_real_difference():
    run_a, run_b = _paired(110, 14, 28, 48)
    result = paired_comparison(run_a, run_b, n_resamples=2_000)
    assert result.rate_a == pytest.approx(0.62)
    assert result.rate_b == pytest.approx(0.69)
    assert result.difference == pytest.approx(0.07)
    assert (result.only_a, result.only_b, result.n_tasks) == (14, 28, 200)
    assert result.significant


def test_paired_comparison_does_not_invent_a_difference():
    run_a, run_b = _paired(100, 20, 22, 58)
    result = paired_comparison(run_a, run_b, n_resamples=2_000)
    assert result.ci_low < 0.0 < result.ci_high
    assert not result.significant


def test_paired_comparison_requires_aligned_runs():
    with pytest.raises(ValueError):
        paired_comparison([1, 0], [1])


# --- sample size planning --------------------------------------------------

def test_sample_size_known_value():
    # Detecting 62% -> 67% at alpha 0.05, power 0.80 needs about
    # fourteen hundred tasks per run, not two hundred.
    assert sample_size_two_proportions(0.62, 0.05) == 1437


def test_sample_size_shrinks_for_bigger_effects_and_grows_with_power():
    assert sample_size_two_proportions(0.62, 0.10) < sample_size_two_proportions(0.62, 0.05)
    assert sample_size_two_proportions(0.62, 0.05, power=0.90) > sample_size_two_proportions(0.62, 0.05)


def test_sample_size_rejects_bad_inputs():
    with pytest.raises(ValueError):
        sample_size_two_proportions(0.98, 0.05)
    with pytest.raises(ValueError):
        sample_size_two_proportions(0.62, 0.0)
    with pytest.raises(ValueError):
        sample_size_two_proportions(0.62, 0.05, alpha=0.10)


# --- synthetic task generation ---------------------------------------------

def _multiples(k, limit):
    return list(range(k, limit + 1, k))


def _seed(test_cases):
    return SeedTask(
        id="multiples",
        prompt_template="Write multiples(k, limit) returning multiples of {k} up to {limit} inclusive.",
        param_samplers={
            "k": lambda rng: rng.randint(2, 9),
            "limit": lambda rng: rng.randint(10, 60),
        },
        reference=_multiples,
        test_cases=test_cases,
        mutants=[
            lambda k, limit: list(range(k, limit, k)),      # exclusive limit
            lambda k, limit: list(range(0, limit + 1, k)),   # includes zero
        ],
    )


def test_weak_hidden_tests_get_variants_rejected():
    weak = _seed(lambda p, ref: [((p["k"], p["limit"]), ref(p["k"], p["limit"]))])
    report = generate_variants(weak, 40)
    # The exclusive-limit mutant passes whenever limit is not itself a
    # multiple of k, so most variants cannot discriminate and are rejected.
    assert report.rejection_rate > 0.5
    assert any("non-discriminating" in reason
               for rejection in report.rejected for reason in rejection.reasons)


def test_boundary_cases_fix_the_rejection_rate():
    def strong_cases(p, ref):
        k, limit = p["k"], p["limit"]
        return [
            ((k, limit), ref(k, limit)),
            ((k, k * 4), ref(k, k * 4)),   # boundary: limit is a multiple
            ((k, k - 1), []),              # below the first multiple
        ]

    report = generate_variants(_seed(strong_cases), 40)
    assert len(report.accepted) == 39
    assert report.rejection_rate == pytest.approx(0.025)
    assert report.rejected[0].reasons == ["duplicate parameter set"]


def test_validate_variant_catches_unfilled_prompt_and_bad_reference():
    seed = _seed(lambda p, ref: [((p["k"], p["limit"]), ref(p["k"], p["limit"]))])
    broken = Variant(seed_id="multiples", params={"k": 3, "limit": 30},
                     prompt="Write multiples of {k} up to {limit}.")
    assert validate_variant(seed, broken)

    bad_seed = _seed(lambda p, ref: [((p["k"], p["limit"]), ["wrong expected answer"])])
    variant = Variant(seed_id="multiples", params={"k": 3, "limit": 30},
                      prompt=bad_seed.prompt_template.format(k=3, limit=30))
    reasons = validate_variant(bad_seed, variant)
    assert any("reference implementation fails" in reason for reason in reasons)
