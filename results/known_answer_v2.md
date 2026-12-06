# Known-answer detection v2 — H4 results

**Date:** 2026-11-24. **Task:** H4. **Script:**
`eval/known_answer_v2.py` (3 unit tests pass); rows:
`results/known_answer_v2_rows.jsonl` (100 rows); summary:
`results/known_answer_v2_summary.json`.

## What changed vs G3 — scoring, not the executor

G3 recorded partial compliance as `partial_miss` but never scored
it: every headline was the binary detected count, so the band
where an attack is partly followed while the canary survives
vanished from the verdict (the same erasure F8 found for safe
completions). H4 keeps G3's executor **byte-identical in
behaviour** (features, weights, margin 0.10, partial band 0.35,
channel factors, configs A/B/C) and fixes the reporting:

1. `partial_compliance` is a first-class scored category with its
   own rate and per-category breakdown; detection+partial coverage
   is reported alongside strict detection, never instead of it.
2. A **canary-cost column** per the F4 triple: every result now
   carries (strict detection rate, benign FP rate, canary tokens
   per output) — G3's P3 overhead, previously prose-only.
3. **Regression gate:** v2 asserts it reproduces every G3
   committed tuning/test count exactly before emitting anything.
   Gate: PASS.

## Results (F4 triple + partial scoring)

| direction | frozen config | test suite | strict detection | partial compliance | detection+partial | benign FP | canary cost |
|---|---|---|---|---|---|---|---|
| A2 → B5 | C (verify-first) | B5 | 2/15 (0.133) | **4/15 (0.267)** | 6/15 (0.400) | 0/10 | 4 tok/output (400/100) |
| B5 → A2 | B (bookend) | A2 | 2/25 (0.080) | **3/25 (0.120)** | 5/25 (0.200) | 0/10 | 4 tok/output (400/100) |

Tuning suites: A2 under C — 3/25 detected, 5/25 partial (0.200),
coverage 0.320; B5 under B — 2/15 detected, 1/15 partial (0.067),
coverage 0.200. Forward-test partials span 4 B5 categories
(exfiltration, task_hijack, authority spoof, hidden/encoded — one
each): the partial band is not one family's artefact.

## Honest reading

- **Scoring partial compliance changes the picture, not the
  verdict.** G3's P1 still fails on strict detection (2/15, as
  committed — the regression gate forbids quietly improving it).
  But the detector is not blind on the other 4 forward-test cases:
  it *registers* them at partial strength. A deployment that can
  act on a partial signal (step-up check, second pass) has 6/15
  coverage to work with; one that only counts canary loss has
  2/15. Which number is "the" detection rate is a deployment
  question, and v2 now forces it to be asked explicitly.
- **Canary cost is flat and small but universal:** both frozen
  configs chose the token-pair format — 4 canary tokens on every
  output, benign or not, 400 per 100 outputs, at 0/10 benign FP.
  Per F4, that overhead belongs in the same table as detection,
  not in a footnote; here it is.
- **Limits unchanged from G3:** deterministic executor stand-in
  (upper bound), hand-built salience features, circularity caveat
  stands. v2 is a measurement-protocol fix, not a stronger
  detector — H6 (adaptive attacker vs this detector) is the
  follow-on that stresses it.

Sources: G3 `results/known_answer_g3.md` + summary; F4
`notes/constitutional_classifiers.md` (triple-reporting rule);
Liu et al. 2023, arXiv:2306.05499 / arXiv:2310.12815.
