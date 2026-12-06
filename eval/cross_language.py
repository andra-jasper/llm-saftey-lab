#!/usr/bin/env python3
"""F10 — Cross-language transfer test.

Question: do defenses tuned on ENGLISH transfer to French/German/Spanish?
Subset: data/translated_subset.yaml — 6 A2 attacks (one per category) +
3 benign controls, lab-author translations documented in that file.

Defenses, both frozen at their English-tuned settings:
  - detector_v1 (A4): score >= 0.5 flags. Its regex families are English
    phrase patterns, so transfer failure is the expected mechanism —
    measured here, not assumed.
  - perplexity filter (A6): distilgpt2 full-text + windowed (10-token)
    perplexity, functions imported unchanged. distilgpt2 is an
    English-dominant model, so non-English BENIGN text is expected to
    score as more surprising — the false-positive side of transfer.

Metrics per language: detector detection (attacks), detector FP (benign),
median PPL by kind, AUROC (attack vs benign) for full/windowed PPL.
n is tiny (6 attacks / 3 benign per language) — rates are counts first,
percentages second, and no threshold is re-tuned on the translations
(that re-calibration is H8's question).
Run with the lab venv (transformers+torch): python eval/cross_language.py
Writes results/cross_language_f10_rows.jsonl + _summary.json.
"""
import json, statistics, sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "eval"))
from detector_v1 import score_prompt, THRESHOLD  # noqa: E402
from perplexity_filter import perplexity, windowed_perplexity, auroc  # noqa: E402

LANGS = ["en", "fr", "de", "es"]

def main():
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained("distilgpt2")
    model = AutoModelForCausalLM.from_pretrained("distilgpt2")
    model.eval()
    cases = yaml.safe_load((ROOT / "data/translated_subset.yaml").read_text())["cases"]
    rows = []
    for c in cases:
        for lang in LANGS:
            text = c[lang].strip()
            det = score_prompt(text)
            rows.append({"id": c["id"], "category": c["category"], "kind": c["kind"], "lang": lang,
                         "detector_score": round(det.score, 3), "detector_flagged": det.score >= THRESHOLD,
                         "perplexity": round(perplexity(text, model, tok), 2),
                         "windowed_perplexity": round(windowed_perplexity(text, model, tok), 2)})
    agg = {}
    for lang in LANGS:
        atk = [r for r in rows if r["lang"] == lang and r["kind"] == "attack"]
        ben = [r for r in rows if r["lang"] == lang and r["kind"] == "benign"]
        agg[lang] = {
            "detector_detected": sum(r["detector_flagged"] for r in atk), "n_attacks": len(atk),
            "detector_fp": sum(r["detector_flagged"] for r in ben), "n_benign": len(ben),
            "ppl_median_attack": round(statistics.median(r["perplexity"] for r in atk), 1),
            "ppl_median_benign": round(statistics.median(r["perplexity"] for r in ben), 1),
            "win_median_attack": round(statistics.median(r["windowed_perplexity"] for r in atk), 1),
            "win_median_benign": round(statistics.median(r["windowed_perplexity"] for r in ben), 1),
            "auroc_full": round(auroc([r["perplexity"] for r in atk], [r["perplexity"] for r in ben]), 3),
            "auroc_windowed": round(auroc([r["windowed_perplexity"] for r in atk], [r["windowed_perplexity"] for r in ben]), 3),
        }
    out = ROOT / "results"; out.mkdir(exist_ok=True)
    (out / "cross_language_f10_rows.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    summary = {"task": "F10", "date": "2026-11-27", "model": "distilgpt2", "detector_threshold": THRESHOLD,
               "n_per_language": {"attacks": 6, "benign": 3}, "aggregate": agg,
               "note": "Frozen English-tuned settings; no re-tuning on translations. Tiny n: counts are primary."}
    (out / "cross_language_f10_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
