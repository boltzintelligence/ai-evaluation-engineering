# Selected Work

Methods and scale from professional AI evaluation engagements. Client and platform names are not published. Every artifact referenced here is demonstrated in original form in this repository.

## Benchmark engineering

- Authored 12 containerized benchmark tasks across 11 open-source Python libraries, each at a pinned commit with a reference solution and hidden tests, graded across 16 isolated model runs.
- Screened more than 20 candidate defects as potential benchmark tasks and rejected about half as ungradable: ambiguous specification, unstable reproduction, or a fix too small to separate strong work from weak work.
- Caught a partial fix that passed all 2,298 existing tests in its library and still missed the failure path the task was built on. The hidden tests caught what the full public suite did not.

## Evaluation method

- Grading standards are preregistered and frozen before any evaluated output exists. A score produced after seeing the answers is not a measurement.
- Suites are judged by what they catch. In planted-fault evaluations, 23 known faults were inserted into a system and candidate test suites were scored on detection: the weaker suite missed 4, the stronger missed 1.
- Agent write-ups are verified against run data, claim by claim. In independent rebuilds, session results were re-derived exactly, down to byte-identical outputs produced in 81 seconds.
- Differential and exhaustive probing is used where an oracle exists: 1,388,674 position checks and 196,080 rule checks constructed as independent ground truth rather than sampled opinion.

## Data validation at scale

- Recomputed more than 325,000 rows independently and reconciled the result against the delivered data.
- Ran a 103-check validation battery over a delivered dataset with zero failures accepted as the pass bar, not zero failures found.

## What this means in practice

I do not just rate outputs. I build the tasks, the hidden tests, and the grading standard, then prove the standard works by trying to break it.
