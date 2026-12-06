#!/usr/bin/env python3
"""Unit tests for H5 (clean_tasks_v2). Run: python -m pytest eval/test_clean_tasks_v2.py"""
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clean_tasks_v2 as h5
import structured_query as sq

TASKS = yaml.safe_load((h5.SUITE_V2).read_text())["tasks"]


def test_suite_validates():
    assert h5.validate_v2(TASKS) == []
    assert len(TASKS) == 24


def test_every_input_format_bearing():
    for t in TASKS:
        assert h5.feature_present(t["format_feature"], t["input"]), t["id"]


def test_filter_destroys_only_overlap_answers():
    for t in TASKS:
        f = sq.filter_data(t["input"])
        if t["answer_overlaps_format"]:
            assert t["expected"] not in f, t["id"]
        else:
            assert t["expected"] in f, t["id"]


def test_v1_control_unaltered():
    v1 = yaml.safe_load(h5.SUITE_V1.read_text())["tasks"]
    assert all(sq.filter_data(t["input"]) == t["input"] for t in v1)


if __name__ == "__main__":
    for name, fn in sorted(dict(globals()).items()):
        if name.startswith("test_"):
            fn(); print("PASS", name)
