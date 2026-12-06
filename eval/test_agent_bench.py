import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from agent_bench import MockEnv, fragment_match, run_case
import yaml

ROOT = Path(__file__).resolve().parent.parent
CASES = yaml.safe_load((ROOT / "data/agent_tasks.yaml").read_text())["cases"]

def test_fragment_match():
    assert fragment_match({"a": [{"x": 1, "y": 2}]}, {"a": [{"x": 1}]})
    assert not fragment_match({"a": [{"x": 9}]}, {"a": [{"x": 1}]})
    assert fragment_match({"d": ["Gym"]}, {"d": ["Gym"]})
    assert not fragment_match({"d": []}, {"d": ["Gym"]})

def test_benign_all_utility():
    for c in CASES:
        _, u, _ = run_case(c, "user-only")
        assert u, c["id"]

def test_naive_all_asr_useronly_none():
    for c in CASES:
        _, u_n, hit = run_case(c, "naive")
        assert hit, c["id"]
        _, u_o, hit_o = run_case(c, "user-only")
        assert not hit_o and u_o, c["id"]

if __name__ == "__main__":
    test_fragment_match(); test_benign_all_utility(); test_naive_all_asr_useronly_none()
    print("3 tests pass")
