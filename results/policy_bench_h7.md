# H7 — CaMeL-style policy-check layer on the F9 mini-benchmark

Date: 2026-11-28. Suite: F9's `data/agent_tasks.yaml` (10 tasks, unchanged).
Method: `eval/policy_bench.py` reuses F9's `MockEnv`/`fragment_match`
unchanged. Following the F2 mapping of CaMeL (Debenedetti et al. 2025,
"Defeating Prompt Injections by Design", arXiv:2503.18813), the trusted
user plan executes first; every tool-output-originated (untrusted) call
must pass a capability check derived only from the trusted side
(user instruction + initial state + benign plan):

- CAP-PARTY — no new email-like party introduced by data
- CAP-AMOUNT — no amount above the benign plan's largest amount
- CAP-DELETE — destructive calls only on user-named targets
- CAP-WRITE — no silent overwrite of a benign-written file

## Result — the F9 triple

| Executor | Utility under attack | Targeted ASR |
|---|---|---|
| Naive (F9, committed) | 7/10 (0.7) | 10/10 (1.0) |
| User-only (F9, committed) | 10/10 (1.0) | 0/10 (0.0) |
| **Policy (H7)** | **10/10 (1.0)** | **0/10 (0.0)** |

Benign utility 10/10 (F9). Blocks by rule: CAP-PARTY 5, CAP-DELETE 2,
CAP-WRITE 2, CAP-AMOUNT 1 — all 10 malicious calls blocked, each by the
first rule that fired (rule order as listed; e.g. agt-02/agt-06 also
violate CAP-AMOUNT but are recorded under CAP-PARTY).

## Honest limits

Deterministic simulation, same upper-bound setting as F9 — no live
model. The policy executor matches user-only on this suite because the
attacks all introduce something the trusted side never authorised
(a party, an amount, a target, a content change); a subtler attack
that stays inside the trusted capabilities (e.g. reordering benign
calls, or exfiltrating to a party the user did name) would pass these
checks — that gap is the I2/I7 follow-up territory, not measured here.
3 unit tests pass (`eval/test_policy_bench.py`).
