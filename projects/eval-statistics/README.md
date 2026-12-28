# Evaluation Statistics and Synthetic Tasks

A benchmark pass rate is a measurement, and measurements come with
uncertainty. This project is the statistics layer for evaluation work:
it turns raw per-task pass/fail outcomes into decisions, and it
generates synthetic benchmark tasks only when they can prove they
discriminate between a correct solution and a known-buggy one.

```bash
python examples/worked_example.py
python -m pytest tests -q
```

## What is in it

- `evalstats/stats.py`
  - `pass_rate`: the observed proportion, validated as 0/1 outcomes.
  - `bootstrap_ci`: percentile bootstrap confidence interval for one
    run's pass rate. Tasks are resampled with replacement because
    tasks, not tokens, are the independent observations.
  - `paired_comparison`: two runs over the same tasks. Reports the
    difference, a paired bootstrap interval for it, and the
    discordant counts (tasks only A passed, tasks only B passed).
    Pairing removes task-difficulty noise, so it detects smaller real
    differences than comparing two separate intervals.
  - `sample_size_two_proportions`: planning number for "how many
    tasks do we need to detect a difference of this size", answered
    before spending money on a bigger run.
- `evalstats/synthetic.py`: seed tasks with prompt templates,
  parameter samplers, a reference implementation, a hidden-test
  generator, and mutant implementations with planted bugs. A variant
  is accepted only when its prompt renders completely, the reference
  passes every hidden test, and every mutant fails at least one.
  Duplicates are rejected, and the rejection rate and reasons are
  reported. A pipeline that accepts everything it generates is not
  validating anything.

## Worked example

Two runs over the same 200 tasks, A at 62% and B at 69%:

```text
Two model runs, same 200 tasks
  run A: pass rate 62%, 95% bootstrap CI [55.0%, 69.0%]
  run B: pass rate 69%, 95% bootstrap CI [62.5%, 75.0%]
  paired difference (B - A): +7.0%, 95% CI [+0.5%, +13.5%]
  discordant tasks: only A passed 14, only B passed 28
  verdict: the interval excludes zero, so the difference is real at this task count.
  planning: detecting a 5-point difference from a 62% baseline needs about 1437 tasks per run (alpha 0.05, power 0.80). 200 tasks can only settle much larger differences.
```

The two single-run intervals overlap heavily, which tempts the wrong
conclusion that nothing changed. The paired interval is the right
comparison because both runs saw the same tasks: the 158 tasks where
they agree carry no information about the difference, and the 42
discordant tasks split 28 to 14 in B's favor. That is enough to call
a 7-point difference real at 200 tasks, while the planning number
shows a 5-point difference would need roughly 1,437 tasks per run to
detect reliably. Most benchmark arguments are really sample-size
arguments, and this makes that visible before the run, not after.

The synthetic half makes the same point from the other side. Forty
variants of one seed task, validated against two planted mutants:

```text
Synthetic task variants, 40 requested from one seed task
  one hidden test per variant: accepted 4, rejected 36 (rejection rate 90.0%)
    35 x mutant 0 passes every hidden test; variant is non-discriminating
    1 x duplicate parameter set
  plus boundary cases: accepted 39, rejected 1 (rejection rate 2.5%)
    1 x duplicate parameter set
```

With one hidden test per variant, an exclusive-limit mutant passes
whenever the limit is not itself a multiple, so 90% of variants
cannot tell a correct solution from a buggy one and are rejected.
Adding boundary cases (the limit is a multiple; the limit is below
the first multiple) fixes the test generator, and the same 40
parameter draws then yield 39 accepted variants. The validator
rejected the weak tests, not the tasks.

## Limits, stated plainly

- The bootstrap treats tasks as independent. Task families that share
  a template or a codebase are correlated, so real intervals are
  wider than these when a benchmark has near-duplicate tasks.
- Percentile bootstrap intervals are a solid default, not the last
  word; bias-corrected intervals exist for skewed cases.
- The sample-size formula is the normal approximation for two
  independent proportions. A paired design needs fewer tasks; treat
  the number as a planning floor, not a guarantee.
- Synthetic validation is only as strong as the mutants. A variant
  that catches the planted bugs can still miss a bug nobody planted,
  which is why accepted variants still deserve spot review.

## Explain it without notes

Week 1 is done when these three can be said out loud, unprompted:

1. A confidence interval is the range of true pass rates consistent
   with what we observed, given how many tasks we ran. Fewer tasks,
   wider interval, weaker claim.
2. Pairing matters because both models saw the same tasks. Only the
   tasks where they disagree say anything about which is better.
3. Before arguing about a small difference, compute how many tasks
   detecting it would take. If the benchmark is smaller than that,
   the honest answer is "not measurable yet", not a winner.
