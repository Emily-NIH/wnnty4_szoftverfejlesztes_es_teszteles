# TDD iteration log

This log records test runs performed while implementing the missing stages.
The initial Stage 1 source and tests were already present in the cloned
repository, so no earlier RED/GREEN history is claimed for that baseline.

## Stage 1 baseline

- Command: `python -m pytest -q` from `stage_one`.
- Result: `6 passed`.
- Note: this verifies the supplied Stage 1 implementation; it is not evidence
  of how that pre-existing code was developed.

## Stage 2: File-backed weighted quiz

### Original implementation run

- The first Stage 2 RED run used `unittest` before pytest was available.
- This historical run is retained accurately; it is not presented as pytest.

### Pytest RED/GREEN replay

- Converted the Stage 2 suite to pytest-style functions, fixtures, and
  parametrized cases. Re-ran the tests against incomplete API stubs before
  restoring the implementation.
- RED command: `python -m pytest -v` from `stage_two`.
- RED result: `13 failed, 2 passed`; the failures showed the missing loader,
  answer checking, scoring, and quiz behavior.
- GREEN command: `python -m pytest -v` from `stage_two`.
- GREEN result: `15 passed`.
- Raw outputs: `stage_two/pytest_log(before_modification).txt` and
  `stage_two/pytest_log(after_modification).txt`.

### Additional regression checks

- Added malformed-JSON and non-string field cases; the loader reports invalid
  data with `QuizDataError`.

## Stage 3: Timed adaptive rounds

### RED — tests before the engine

- Added tests for round summaries, next-round weights, minimum pool size,
  shuffled question order, response timing, and replay.
- Command: `python -m pytest -q stage_three/tests/test_quiz_engine.py` from
  the repository root.
- Result: collection failed with `ModuleNotFoundError` because
  `stage_three.quiz_engine` did not exist yet.

### GREEN — implement the tested behavior

- Implemented round timing, scoring, shuffling, adaptive weights, retirement
  rules, and replay.
- Command: `python -m pytest -q stage_three/tests` from the repository root.
- Result: `8 passed`.

### REFACTOR / regression

- Extended the tests to check that invalid answers are timed and scored as
  incorrect, and that a missed-and-slow answer increases weight only once.
  Added an integration check that confirms the previous round's miss/slow
  result changes the next round's displayed weight. These were regression
  checks after implementation, not separate RED runs.
- Command: `python -m pytest -q stage_three/tests` from the repository root.
- Result: `10 passed`.

## Full regression checks

- `python -m pytest -q` from `stage_one`: `6 passed`.
- `python -m pytest -q` from `stage_two`: `15 passed`.
- `python -m pytest -q stage_three/tests` from the repository root: `10 passed`.

The raw final pytest outputs are saved beside each stage's tests. Stage 1 is
labelled as a baseline because its supplied implementation was not changed.
