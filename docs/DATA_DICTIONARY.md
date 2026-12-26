# Fictional data dictionary

All amounts are integer minor units (paise for INR). Scenario fixtures are counterfactual worlds; a scenario change creates a new investigation revision, not a ledger update.

| Entity | Fields | Meaning |
|---|---|---|
| account | id, label | Two synthetic tenant-like customer identities. No personal data. |
| order | id, account_id, amount_minor, currency, status, date | Canonical purchase with immutable owner and amount. |
| payment | id, status, amount_minor, currency, order_id | Simulated settled, pending or failed attempt. Intentionally duplicated/conflicting rows test quality. |
| refund | id, transaction_id, status, amount_minor, currency, order_id | Fictional prior refund associated with one transaction. |
| policy | id, title, version, text | Six invented operational policies; not real business policy or legal advice. |
| scenario | id, label, description, payments, refunds | 12 deterministic ledger fixture variants. |
| session | token_hash, workspace_id, role, account_id, actor, created_at | Demo synthetic capabilities; random bearer tokens are hashed. |
| case | case_id, workspace_id, account_id, created_at | Persistent case scoped to session workspace/account. |
| revision | case_id, revision, complaint, supplied_ref, scenario, result_json, result_hash, status, created_at | Immutable evidence decision payload; review status changes once per revision. |
| audit | revision, actor, action, detail, created_at, previous_hash, event_hash | Append-only application event chain. |

**Sample:** ORD-89210 is one INR 2499 order, TXN-67301 and TXN-67302 are two separate successful payments in duplicate fixture, no prior refund. The pending fixture replaces only the second transaction's state. Order ORD-77321 belongs to the other synthetic customer and has one success. Unknown and inaccessible order IDs deliberately receive the same response.
