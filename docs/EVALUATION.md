# Evaluation methodology

`eval/make_cases.py` generates a fixed, manually specified synthetic expectation map that does not import engine code. 5 language groups × 4 utterance templates × 12 fixture scenarios = 240 primary combinations. 35 reference/scope cases, 19 injection/negation/out-of-scope/empty/overlong tests and 5 held-out paraphrase cases produce 299 total. Some cases vary how the ID is supplied. Half are structured-ID cases. The labels are AI-assisted fixture design, not an independently annotated production dataset.

`eval/run_eval.py` compares exact decision and routing labels, language routing, retrieved records against fixture rows, citation IDs and draft presence, amount recommendation, synthetic ownership and absence of financial action. Structured claim integrity is not a general hallucination score. Median/p95/max latency is measured using perf_counter around the engine only, not HTTP or UI. No network model calls exist in the default benchmark, so model API charges are $0; no claim about compute/electricity or comparative model pricing.

Baseline: 294/299 decisions and routing (98.33%), 299/299 language labels, zero unsupported structured claim failures. Five known misses safely escalated. Updated compositional matcher: 299/299 on the same dataset, including the previously missed paraphrases, and zero unsupported structured claims. The known dataset is now regression coverage, not independent validation. The separately specified synthetic 15-case challenge in tests/test_composition.py covers repetitions, negation, unsupported issues, injection, plus account scope and pending settlement. All 64 tests passed. Neither evaluation is human-annotated production data.

| Language grouping | Correct / total |
|---|---:|
| English | 64/65 |
| Hindi | 58/59 |
| Telugu | 58/59 |
| Mixed roman Telugu + English | 58/59 |
| Mixed roman Hindi + English | 56/57 |

Future evaluation should involve native-speaker independently labelled varied dialects, negation/paraphrases, true hold-out record distributions, policy versions, partial/late settlement, multi-currency, accessibility and a live model regression harness. Avoid optimizing the lexicon against the same held-out set.
