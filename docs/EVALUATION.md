# Evaluation methodology

`eval/make_cases.py` generates a fixed, manually specified synthetic expectation map that does not import engine code. 5 language groups × 4 utterance templates × 12 fixture scenarios = 240 primary combinations. 35 reference/scope cases, 19 injection/negation/out-of-scope/empty/overlong tests and 5 held-out paraphrase cases produce 299 total. Some cases vary how the ID is supplied. Half are structured-ID cases. The labels are AI-assisted fixture design, not an independently annotated production dataset.

`eval/run_eval.py` compares exact decision and routing labels, language routing, retrieved records against fixture rows, citation IDs and draft presence, amount recommendation, synthetic ownership and absence of financial action. Structured claim integrity is not a general hallucination score. Median/p95/max latency is measured using perf_counter around the engine only, not HTTP or UI. No network model calls exist in the default benchmark, so model API charges are $0; no claim about compute/electricity or comparative model pricing.

Result: 294/299 decisions and routing (98.33%); 299/299 language label agreement on this fixed set; zero unsupported structured claim/reference failures. Exact timings are in `results.json` and vary with hardware. Five intentionally retained held-out phrases (one in each language group) were expected to signal duplicate payment but instead receive a safe unsupported-intent escalation. The failures are evidence of bounded lexicon coverage, not hidden; see raw results and UI Evaluation.

| Language grouping | Correct / total |
|---|---:|
| English | 64/65 |
| Hindi | 58/59 |
| Telugu | 58/59 |
| Mixed roman Telugu + English | 58/59 |
| Mixed roman Hindi + English | 56/57 |

Future evaluation should involve native-speaker independently labelled varied dialects, negation/paraphrases, true hold-out record distributions, policy versions, partial/late settlement, multi-currency, accessibility and a live model regression harness. Avoid optimizing the lexicon against the same held-out set.
