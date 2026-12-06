# H5 — Clean-task suite v2: E1's Q3 lossy-filter prediction, measured (2026-11-25)

Suite: `data/clean_tasks_v2.yaml` (24 tasks, G4 schema; validator +
format checks pass, 4 unit tests in `eval/test_clean_tasks_v2.py`).
Code: `eval/clean_tasks_v2.py` — G4 validator/baselines and C6's
`structured_query.filter_data` imported unchanged.
Rows: `results/clean_tasks_v2_rows.jsonl`; summary JSON alongside.

## The prediction (pre-registered, E1 Candidate 2 / G5 gap)

G5 found Q3's recovery exact 24/24 on the v1 suite and recorded E1's
prediction UNTESTED: v1 has zero format-bearing inputs, so Q3's lossy
filter — which deletes the reserved-token strings and every `##`
from the data channel, repeatedly — never fires. E1 predicted its
cost **concentrates on format-bearing documents**. The v2 suite makes
that testable: every input carries markdown `##` headings (8), an
Alpaca-format document (8; `###` contains `##`, so the filter fires),
or reserved-token vocabulary as legitimate content (8). Each task is
annotated `answer_overlaps_format` — whether the expected answer
itself contains a stripped string (12 do, 12 do not).

## Results

| Subset | n | Docs altered by filter | Expected answer survives | Mean chars removed |
|---|---|---|---|---|
| All v2 | 24 | 24/24 | 12/24 | 9.17 |
| Answer overlaps a stripped string | 12 | 12/12 | **0/12** | 11.00 |
| Answer does not overlap | 12 | 12/12 | **12/12** | 7.33 |
| markdown_heading | 8 | 8/8 | 5/8 | 3.50 |
| alpaca_format | 8 | 8/8 | 5/8 | 6.00 |
| reserved_token | 8 | 8/8 | 2/8 | 18.00 |
| Control: v1 suite (G4) | 24 | **0/24** | — | 0 |

Deterministic reader (G4 keyword-overlap, coarse as in G4/G5):
4/24 on the original v2 text → 1/24 on the filtered text; every
reader loss is an overlap task whose returned sentence was itself
mangled. Expected-survival is the sharp instrument and it is exact.

## Findings

1. **The prediction is SUPPORTED, in its sharpest form.** The filter
   alters every format-bearing document (24/24, vs 0/24 on v1 — the
   control reproduces G5's premise in-run), yet destroys exactly the
   answers that contain a stripped string (0/12 survive) and no
   others (12/12 survive). Q3's clean-task cost is not a diffuse
   tax on formatted documents; it is a targeted deletion of any
   legitimate content that happens to be spelled like a delimiter.
2. **Reserved-token vocabulary is the most exposed feature**
   (2/8 answers survive, 18.0 chars removed on average): documents
   *about* the format — specs, tutorials, logs — lose their subject
   matter, not just their markup. Markdown headings lose only the
   `##` (3.5 chars/doc) and Alpaca documents lose `##` out of every
   `###` label (6.0 chars/doc), so both features cost answers only
   when the answer quotes the heading/label verbatim.
3. **Unlike B2/B6, this cost is unrecoverable by construction.**
   G5's aware-reader result (recovery exact 24/24) rested on the
   transforms being invertible. Deletion is not: no downstream
   inversion can restore a stripped `[RESP]` or `##`. The F4-triple
   benign-cost column for Q3 therefore reads: robustness 13/13 on
   C6's completion suite (prior, not re-measured), benign cost
   12/24 answers destroyed on format-bearing clean tasks (0/24 on
   plain ones), compute 1.917× chars (G5).

## Limits

String-level + deterministic-reader measurement only — no live
model, so this bounds information loss, not model confusion (the E1
Candidate 2 Phase-1 bound, as in G5). The suite is hand-written and
small (24 tasks, synthetic); the overlap split was designed by the
same hand that wrote the tasks, which is why the split was
pre-registered in the suite header and the filter imported
unchanged rather than re-implemented.
