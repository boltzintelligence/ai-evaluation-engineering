# Skills to Evidence Map

Each skill from professional AI evaluation work, and the artifact in this
repository that demonstrates it.

| Skill | Artifact in this repo |
| --- | --- |
| Authoring benchmark tasks on real code with pinned scope and a proven defect or gap | `tasks/sample_tasks.jsonl`: tasks with reference solutions and hidden tests |
| Writing hidden tests that catch what visible examples miss | Every task ships tests beyond its stated examples; the demo's flawed candidate passes the obvious cases and fails the hidden ones |
| Grading with a standard frozen before any model output exists | Reports are generated from test outcomes only; scoring rules live in code, not in per-run judgment |
| Screening candidate tasks and rejecting the ungradable ones | Task validation in `tasks.py` (a task with no hidden tests or a reference that does not define its entry point is rejected at load) |
| Building the obvious wrong fix to expose a hidden failure path | `examples/flawed_variants.py` plus the mutation check: one realistic flawed variant per task, and the suite must catch every one |
| Judging a test suite by what it catches, not how many tests it holds | Mutation score per task in `examples/run_mutation_check.py` |
| Running candidates in isolation so one bad run cannot poison the rest | `runner.py`: one subprocess per test, with timeouts |
| Regression detection across model or prompt changes | The `gate` command compares a run against a saved baseline and fails on a pass-rate drop |
| Reproducibility: one command re-derives every reported figure | `python examples/run_demo.py` and `python examples/run_mutation_check.py` regenerate all numbers in the reports |
| Trajectory and write-up review: checking a final message's claims against the session log | `projects/trajectory-claim-checker/`: verifies numbers quoted in a summary against the run data that produced them |
| Differential and exhaustive testing against a trusted baseline | `projects/differential-tester/`: two implementations, thousands of generated inputs, every disagreement reported with its reproducer |
| Retrieval evaluation with failure analysis, not just averages | `projects/rag-eval-mini/`: recall metrics plus a written analysis that names the failure class and the fix |
| Rubric design and judge calibration | `judge.py`: an LLM-as-judge interface with the rule that judge scores never override test results, and calibration must be reported |
