"""Worked example: is model B actually better than model A?

Two runs over the same 200 benchmark tasks. Run A passes 62%, run B
passes 69%. The headline says B is 7 points better. This script asks
the three questions that decide whether that headline means anything,
then shows the synthetic-task validator catching weak hidden tests.

Run from this directory:  python examples/worked_example.py
"""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evalstats import bootstrap_ci, paired_comparison, pass_rate, sample_size_two_proportions
from evalstats.synthetic import SeedTask, generate_variants


def build_runs():
    """200 aligned outcomes: both pass 110, only A 14, only B 28, both fail 48."""
    run_a = [1] * 110 + [1] * 14 + [0] * 28 + [0] * 48
    run_b = [1] * 110 + [0] * 14 + [1] * 28 + [0] * 48
    return run_a, run_b


def stats_example():
    run_a, run_b = build_runs()
    print("Two model runs, same 200 tasks")
    for name, run in (("A", run_a), ("B", run_b)):
        lo, hi = bootstrap_ci(run)
        print(f"  run {name}: pass rate {pass_rate(run):.0%}, "
              f"95% bootstrap CI [{lo:.1%}, {hi:.1%}]")

    result = paired_comparison(run_a, run_b)
    print(f"  paired difference (B - A): {result.difference:+.1%}, "
          f"95% CI [{result.ci_low:+.1%}, {result.ci_high:+.1%}]")
    print(f"  discordant tasks: only A passed {result.only_a}, "
          f"only B passed {result.only_b}")
    verdict = ("the interval excludes zero, so the difference is real "
               "at this task count" if result.significant else
               "the interval includes zero, so this could be noise")
    print(f"  verdict: {verdict}.")

    needed = sample_size_two_proportions(0.62, 0.05)
    print(f"  planning: detecting a 5-point difference from a 62% baseline "
          f"needs about {needed} tasks per run (alpha 0.05, power 0.80). "
          f"200 tasks can only settle much larger differences.")


def _multiples(k, limit):
    return list(range(k, limit + 1, k))


def synthetic_example():
    base = dict(
        id="multiples",
        prompt_template="Write multiples(k, limit) returning multiples of {k} up to {limit} inclusive.",
        param_samplers={
            "k": lambda rng: rng.randint(2, 9),
            "limit": lambda rng: rng.randint(10, 60),
        },
        reference=_multiples,
        mutants=[
            lambda k, limit: list(range(k, limit, k)),      # exclusive limit
            lambda k, limit: list(range(0, limit + 1, k)),   # includes zero
        ],
    )
    weak = SeedTask(test_cases=lambda p, ref: [((p["k"], p["limit"]), ref(p["k"], p["limit"]))], **base)

    def strong_cases(p, ref):
        k, limit = p["k"], p["limit"]
        return [((k, limit), ref(k, limit)), ((k, k * 4), ref(k, k * 4)), ((k, k - 1), [])]

    strong = SeedTask(test_cases=strong_cases, **base)

    print("\nSynthetic task variants, 40 requested from one seed task")
    for label, seed in (("one hidden test per variant", weak),
                        ("plus boundary cases", strong)):
        report = generate_variants(seed, 40)
        reasons = Counter(reason for r in report.rejected for reason in r.reasons)
        print(f"  {label}: accepted {len(report.accepted)}, "
              f"rejected {len(report.rejected)} "
              f"(rejection rate {report.rejection_rate:.1%})")
        for reason, count in reasons.items():
            print(f"    {count} x {reason}")
    print("  lesson: the validator rejected the weak test generator, not "
          "the tasks. Adding a boundary case (limit is itself a multiple) "
          "is what made the variants discriminating.")


if __name__ == "__main__":
    stats_example()
    synthetic_example()
