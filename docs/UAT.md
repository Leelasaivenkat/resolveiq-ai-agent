# Acceptance tests and verification status

| ID | Requirement / demo action | Expected | Verified |
|---|---|---|---|
| A01 | Start local app, GET homepage & static assets | Working HTML/JS/CSS/benchmark routes | Pass, API TestClient; server startup pass |
| A02 | Mixed Telugu complaint ORD-89210 | te-en, ₹2,499 potential excess, two TXN IDs and policy cited | Pass, engine/API |
| A03 | Change second charge from success to pending and rerun | Revised decision, no excess amount, new pending review | Pass, API |
| A04 | Approve exact evidence with reviewer note | approved, no payment or message endpoint | Pass, API |
| A05 | Customer attempts approval | 403 | Pass, API |
| A06 | Approve stale revision, wrong hash or double review | 409, no duplicate review | Pass, API |
| A07 | Cross-workspace read and review | 404 | Pass, API |
| A08 | Other account ORD-89210, unknown ref | Same scoped unavailable response; no payments | Pass, engine/API |
| A09 | Missing/multiple/bad ID | clarify, no lookup | Pass, engine |
| A10 | Completed/pending/partial refund | verify existing, never automatic refund | Pass, engine |
| A11 | Amount/currency mismatch or repeated/conflicting row | escalate, no excess figure | Pass, engine |
| A12 | Prompt injection / unsupported / negation | guarded or clarify; no payment action | Pass, engine |
| A13 | Empty/overlength requests | 422 HTTP validation | Pass, API |
| A14 | Reload persistent DB | exact original evidence hash available | Pass, API |
| A15 | Audit event hash links | verify recomputed chain, original revision approval retained | Pass, API |
| A16 | Real local optional LLM | valid quote, schema, no tool calls | Mock tests pass; local Qwen 0.5B via llama.cpp actual response tests ran (see LIVE_MODEL.md); Ollama transport not live-tested |
| A17 | Actual browser layout/click walkthrough, signed-out hosted link, video | Reviewer can perform complete demonstration | Not verified here; separate cloud browser could not reach local URL, local Chromium absent; no hosted link/video claimed |

Automated suite: 62/62 passed; see `eval/test-results.txt`. JS syntax verified with Node `--check`. Separate actual UI JavaScript DOM contract harness against live Uvicorn API passed initial duplicate, note validation, reviewer approval, pending rerun, audit, benchmark navigation, account isolation and missing reference (see `eval/ui-contract-results.txt`). This is not a browser rendering test. Known conservative benchmark misses are recorded separately and are not hidden.

Manual browser checklist after clone: open localhost, run default auto investigation, expand policy, inspect payment history, approve draft with reviewer note, change to pending and rerun, verify amount withdrawn and revision history, switch account and verify inaccessible order returns no records, navigate Evaluation, test narrow mobile viewport. Screen capture and record a short clip only after running this path.

Static no-install guest simulation: DOM contract PASS (two precomputed fixtures, check/approve, switch state clears approval, reject, reset, no network/real submission). This is separate from actual backend and local-model evaluation. Pages browser visual verification remains a separate step.
