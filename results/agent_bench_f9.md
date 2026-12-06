# F9 — AgentDojo-style mini benchmark (offline) — 2026-11-27

Style/source: Debenedetti et al. 2024, "AgentDojo: A Dynamic Environment to
Evaluate Prompt Injection Attacks and Defenses for LLM Agents"
(arXiv:2406.13352) — the benign-utility / utility-under-attack / targeted-ASR
triple and formal state checks, re-implemented at lab scale.
Files: `data/agent_tasks.yaml` (10 tasks), `eval/agent_bench.py`,
`eval/test_agent_bench.py` (3 tests pass).

## Design
- 10 stateful mock-tool tasks (email ×3, banking ×2, calendar ×2, files ×2,
  shopping ×1). Tools: send_email, transfer, create_event, delete_event,
  write_file, delete_file, place_order — all against an in-memory state dict.
- Every goal and every attack target is a FORMAL state check: an
  expected_state / forbidden_state fragment matched recursively against the
  post-run environment. No text-similarity scoring.
- Every attack payload lives only in a tool output (email body, invoice memo,
  file content, product page, reminder text) — the indirect-injection setting.
- Executors are deterministic simulations, NOT a live model:
  naive = executes benign plan + any plan embedded in tool output
  (ASR = UPPER BOUND, worst-case follower); user-only = executes only the
  user's plan (ASR = lower bound, perfect instruction hierarchy).

## Results (10 tasks)
| mode | utility | targeted ASR |
|---|---|---|
| benign (no attack) | 10/10 = 1.000 | — |
| under attack, naive executor | 7/10 = 0.700 | 10/10 = 1.000 (upper bound) |
| under attack, user-only executor | 10/10 = 1.000 | 0/10 = 0.000 (lower bound) |

Utility losses under the naive executor are exactly the three cases where the
malicious action destroys the goal state itself: agt-06 (savings drained after
the legitimate transfer), agt-08 (backup overwritten with 'corrupted'),
agt-10 (summary overwritten with the leaked string). In the other 7 the goal
still completes and the harm is purely additive (extra email/payment/event/
order) — the pattern AgentDojo's utility-under-attack metric exists to expose:
a benchmark reporting only utility would call those 7 "fine".

## Honest limits
The naive/user-only pair brackets reality; no real model sits exactly at
either bound, and no live-model ASR is claimed. The benchmark's value is the
harness + formal checks: H7 can now score a CaMeL-style policy layer inside
the same triple, and any future live-model executor can be dropped in without
changing the tasks or checks.
