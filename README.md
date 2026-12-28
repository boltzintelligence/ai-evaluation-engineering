# AI Evaluation Engineering

A working portfolio of AI evaluation engineering: benchmark design,
hidden tests, grading standards, trajectory review, and regression
detection for LLM-generated code and agents.

Built by Boltz Automation as public proof of work. Every project here
runs end to end.

## Projects

| Project | What it proves |
| --- | --- |
| [Evaluation Harness](#evaluation-harness) (repo root) | Benchmark tasks with hidden tests, isolated candidate execution, scoring, and a CI regression gate |
| [Trajectory Claim Checker](projects/trajectory-claim-checker/) | Verifying the numbers in an agent's final message against the run's ground truth |
| [Differential Tester](projects/differential-tester/) | Separating two implementations with generated inputs instead of opinions |
| [RAG Eval Mini](projects/rag-eval-mini/) | Measuring retrieval against known answers, with a written failure analysis |
| [Evaluation Statistics and Synthetic Tasks](projects/eval-statistics/) | Bootstrap confidence intervals, paired model comparison, benchmark sample-size planning, and synthetic task generation validated against planted mutants |
| [Repository Benchmark Pack](projects/repo-benchmark-pack/) | SWE-bench-style tasks over a real codebase: issues, gold fixes, FAIL_TO_PASS and PASS_TO_PASS grading, and a failure analysis |

See `docs/skills-evidence-map.md` for how each project maps to a skill
from real AI evaluation work.

## For hiring teams and buyers

- Hiring for AI evaluation or quality engineering: start with the
  project table above and the skills-to-evidence map. Everything here
  runs; clone it and check.
- Buying evaluation services: Boltz Automation's capability statement
  is at `docs/boltz-capability-statement.md`, with the engagement model
  and contact route. Data handling practices are in `SECURITY.md`.
- Source of truth: the Boltz Automation organization account at
  https://github.com/boltzintelligence/ai-evaluation-engineering
  (mirrors elsewhere are copies of that repository).

## Evaluation Harness

The flagship. A small, honest harness for evaluating AI coding models
and agents the way a test engineer would: with real tasks, hidden tests,
reference solutions, and regression gates.

- Loads benchmark tasks from JSONL. Each task has a prompt, a reference
  solution, and hidden tests that candidates never see.
- Runs candidate solutions in isolated subprocesses with timeouts, one
  process per test, so a hanging or crashing candidate cannot poison a
  run.
- Scores candidates on test outcomes and aggregates results overall and
  per tag.
- Renders a Markdown and JSON report for every run.
- Compares a run against a saved baseline and fails the gate when the
  pass rate regresses.
- Ships a mutation check: one realistic flawed variant per task, and
  every task's hidden tests must catch theirs. A test suite is judged by
  what it catches, not by how many tests it holds.

```bash
pip install -e .
pytest
python examples/run_demo.py
python examples/run_mutation_check.py
```

The demo evaluates two built-in candidates: the reference solutions
(48 of 48 hidden tests) and a flawed candidate (44 of 48) whose three
planted defects are named by the report.

### Run your own candidates

Candidates are JSONL, one record per task attempt:

```json
{"model": "my-model", "task_id": "binary-search", "code": "def binary_search(arr, target):\n    ..."}
```

```bash
python -m evalharness.cli run --tasks tasks/sample_tasks.jsonl --candidates my_candidates.jsonl --out reports/
python -m evalharness.cli gate --current reports/report.json --baseline reports/baseline.json --max-drop 0.0
```

### Design notes

- Hidden tests are the source of truth. A candidate that passes every
  visible example can still fail, which is the point of a benchmark.
- Scoring starts from test outcomes, not vibes. An LLM-as-judge
  interface is included for rubric dimensions tests cannot cover, with
  the rule that judge scores never override test results and any use of
  a judge must be reported with its calibration.
- Every run is reproducible: tasks are data, candidates are data, and
  the report records both.

## Layout

- `src/evalharness/` the harness package: task loading, runner, scoring, reports, CLI
- `tasks/sample_tasks.jsonl` starter benchmark, 10 tasks with hidden tests
- `examples/` demo run, flawed variants, mutation check
- `projects/` the standalone projects in the table above
- `tests/` the harness tested with pytest, like any serious test tool should be
- `docs/` the skills-to-evidence map and a sample report
- `.github/workflows/ci.yml` CI: unit tests, demo run, mutation check

## License

MIT
