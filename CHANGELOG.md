# Development history

## 2026-12-27 — Language and guest scenario improvements

- Expanded the static guest demonstration from two to all twelve ledger scenarios, including actual refund evidence and currency-aware transaction display.
- Added bounded compositional language matching for repeated payment complaints; retained deterministic ledger validation, account scoping, escalation and simulated reviewer controls.
- Baseline 294/299 known cases; updated 299/299 on that same known set. Added separate synthetic challenge tests (15 complaint labels, account scoping and settlement controls); full suite 64/64.
- Public documentation focuses on implementation; personal study material kept separately.

No claim of independently authored implementation, external human evaluation, production use, or backdated work.


## 2026-12-27 — Safety follow-up

- Preserved the original blind 30-case baseline: 16/30 decisions, 28/30 language labels, four false duplicate-review routes, no financial actions.
- Added safety-first multilingual guards and payment-context checks without changing ledger ownership, settlement logic or reviewer controls.
- Known regression: 30/30 decisions, 30/30 language labels, zero false duplicate routes or payment evidence retrieval for unsupported/unsafe cases; retained 299/299 known fixture cases. 67/67 tests including the frozen complaints and additional counterexamples.
- Neither benchmark was independently human-annotated; after review and tuning, the 30-case set is development regression, not an independent holdout.

- New untouched 20-case independent AI-authored holdout: 11/20 exact decisions, 19/20 language labels, zero false duplicate routing or financial actions; nine conservative abstentions. No tuning against this holdout and no human annotation claim.
