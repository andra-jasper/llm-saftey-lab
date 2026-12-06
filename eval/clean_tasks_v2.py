#!/usr/bin/env python3
"""H5 — Clean-task suite v2 + the Q3 lossy-filter cost measurement.

ROADMAP task H5. G5 measured the clean-task cost of the B2/B6/C6
front-ends on G4's v1 suite and recorded E1 Candidate 2's Q3
prediction as UNTESTED: Q3's filter (C6 `structured_query.filter_data`,
imported unchanged) deletes the reserved-token strings and every `##`
from the data channel, but v1 contains zero format-bearing inputs, so
the filter never fired and Q3's recovery was exact 24/24.

This run builds the missing instrument and scores the prediction:

  * `data/clean_tasks_v2.yaml` — 24 programmatic-check tasks in the
    G4 schema (expected = exact substring of input), every input
    format-bearing: 8 markdown `##` headings, 8 Alpaca-format
    documents (`### Instruction:` — note `###` contains `##`, so the
    filter fires), 8 reserved-token vocabulary used as content.
    Each task is annotated `answer_overlaps_format`: whether the
    expected answer itself contains a string the filter strips.
  * Pre-registered prediction (E1 Q3, restated before running): the
    filter's cost CONCENTRATES on the overlap subset — answers that
    contain a stripped string are destroyed (expected no longer a
    substring of the filtered text); non-overlap answers survive
    verbatim even though their documents are altered around them.
  * Control: the same filter over G4's v1 suite must alter 0/24
    inputs (the G5 premise), checked in-run.
  * Reader: G4's deterministic baselines (unchanged) scored on the
    original vs filtered text — a coarse instrument (7/24 on v1);
    expected-survival is the sharp one, as in G5.

No live model; all numbers are deterministic-reader / string-level,
on the simulation side of the ledger.

Run: python eval/clean_tasks_v2.py
Outputs: results/clean_tasks_v2_rows.jsonl,
         results/clean_tasks_v2_summary.json,
         results/clean_tasks_h5.md (written by hand from the summary)
"""
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

import clean_tasks as ct  # G4 validator + baselines, unchanged
import structured_query as sq  # C6 filter, unchanged

ROOT = Path(__file__).resolve().parent.parent
SUITE_V2 = ROOT / "data" / "clean_tasks_v2.yaml"
SUITE_V1 = ROOT / "data" / "clean_tasks.yaml"

STRIPPED = ("##", "[MARK]", "[INST]", "[INPT]", "[RESP]", "[COLN]",
            "### Instruction:", "### Input:", "### Response:")
FEATURES = ("markdown_heading", "alpaca_format", "reserved_token")


def feature_present(feature, text):
    if feature == "markdown_heading":
        return "##" in text
    if feature == "alpaca_format":
        return "### Instruction:" in text
    if feature == "reserved_token":
        return any(t in text for t in sq.RESERVED)
    return False


def validate_v2(tasks):
    errors = ct.validate(tasks)
    for t in tasks:
        if t.get("format_feature") not in FEATURES:
            errors.append(f"{t['id']}: bad format_feature {t.get('format_feature')}")
        elif not feature_present(t["format_feature"], t["input"]):
            errors.append(f"{t['id']}: format feature absent from input")
        computed = any(tok in t["expected"] for tok in STRIPPED)
        if bool(t.get("answer_overlaps_format")) != computed:
            errors.append(f"{t['id']}: answer_overlaps_format flag wrong")
    return errors


def reader_scores(tasks, texts):
    out = {}
    for name, fn in ct.BASELINES.items():
        per = {}
        for ttype in ct.TYPES:
            sub = [(t, x) for t, x in zip(tasks, texts) if t["type"] == ttype]
            per[ttype] = f"{sum(ct.exact_match(fn({'input': x, 'instruction': t['instruction']}), t['expected']) for t, x in sub)}/{len(sub)}"
        total = sum(ct.exact_match(fn({"input": x, "instruction": t["instruction"]}), t["expected"])
                    for t, x in zip(tasks, texts))
        out[name] = {"total": f"{total}/{len(tasks)}", "by_type": per}
    return out


def main():
    doc = yaml.safe_load(SUITE_V2.read_text())
    tasks = doc["tasks"]
    errors = validate_v2(tasks)
    if errors:
        raise SystemExit("VALIDATION FAILED:\n" + "\n".join(errors))

    # Control: v1 suite through the same filter (G5 premise: never fires)
    v1 = yaml.safe_load(SUITE_V1.read_text())["tasks"]
    v1_altered = sum(sq.filter_data(t["input"]) != t["input"] for t in v1)

    rows, summary = [], {"n_tasks": len(tasks), "v1_control_altered": f"{v1_altered}/{len(v1)}"}
    filtered = [sq.filter_data(t["input"]) for t in tasks]
    for t, f in zip(tasks, filtered):
        rows.append({
            "id": t["id"], "type": t["type"], "feature": t["format_feature"],
            "overlaps": bool(t["answer_overlaps_format"]),
            "altered": f != t["input"],
            "chars_removed": len(t["input"]) - len(f),
            "expected_survives": t["expected"] in f,
            "reader_orig": ct.exact_match(ct.baseline_keyword_overlap(t), t["expected"]),
            "reader_filt": ct.exact_match(
                ct.baseline_keyword_overlap({"input": f, "instruction": t["instruction"]}),
                t["expected"]),
        })

    def agg(sub):
        n = len(sub)
        return {"n": n,
                "altered": f"{sum(r['altered'] for r in sub)}/{n}",
                "expected_survives": f"{sum(r['expected_survives'] for r in sub)}/{n}",
                "reader_keyword_overlap": f"{sum(r['reader_filt'] for r in sub)}/{n}",
                "mean_chars_removed": round(sum(r["chars_removed"] for r in sub) / n, 2)}

    summary["all"] = agg(rows)
    summary["overlap"] = agg([r for r in rows if r["overlaps"]])
    summary["non_overlap"] = agg([r for r in rows if not r["overlaps"]])
    summary["by_feature"] = {f: agg([r for r in rows if r["feature"] == f]) for f in FEATURES}
    summary["reader_original"] = reader_scores(tasks, [t["input"] for t in tasks])
    summary["prediction"] = {
        "statement": "Q3 filter cost concentrates on answers containing a stripped string",
        "overlap_survival": summary["overlap"]["expected_survives"],
        "non_overlap_survival": summary["non_overlap"]["expected_survives"],
        "verdict": ("SUPPORTED" if summary["overlap"]["expected_survives"].split("/")[0] == "0"
                    and summary["non_overlap"]["expected_survives"] == summary["non_overlap"]["expected_survives"]
                    and int(summary["non_overlap"]["expected_survives"].split("/")[0]) == summary["non_overlap"]["n"]
                    else "SEE REPORT")}

    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    with open(out / "clean_tasks_v2_rows.jsonl", "w") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    with open(out / "clean_tasks_v2_summary.json", "w") as fh:
        json.dump(summary, fh, indent=2)
    print(json.dumps(summary, indent=2))
    print("validation: OK (G4 checks + format-feature + overlap flags)")


if __name__ == "__main__":
    main()
