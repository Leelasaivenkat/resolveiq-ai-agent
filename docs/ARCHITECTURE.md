# Architecture and design decisions

```mermaid
flowchart LR
  U[Customer role] --> API[FastAPI scoped endpoint]
  API --> P[Parse script + intent + exact order ID]
  P -->|no ID / unsafe / unsupported| G[Clarification or escalation gate]
  P -->|single authorized reference| O[Order lookup]
  O -->|not owned| G
  O -->|owned| L[Read-only payments]
  L --> R[Read-only refunds]
  R --> D[Deterministic decision]
  D --> V[Versioned policy passage]
  G --> V
  V --> T[Cited localized draft]
  T --> S[(SQLite revision snapshot)]
  H[Separate synthetic reviewer role] --> S
  S --> A[Append-only audit event + evidence hash]
  M[Optional local model intake adviser] -. advisory only .-> U
```

## Decisions and alternatives

| Decision | Why | Trade-off / next step |
|---|---|---|
| Deterministic routing | Money decisions must be reproducible and defensible. | Unseen phrasing can abstain; add semantic classification only behind evidence checks. |
| Exact lexical ID extraction | No invented order or cross-account discovery. | Asks customer for canonical reference. |
| Independent tool scope check | Do not trust a caller-supplied record's account label. | Demo role minted locally; real OIDC/RBAC and tenant policies required. |
| Integer minor units | Monetary equality without floating-point rounding. | Multi-currency conversion needs an approved independent FX model; current conflicts escalate. |
| Policy ID lookup | Six versioned rules are small and precise; vector search unnecessary for this corpus. | At scale add policy metadata filters plus retrieval evaluation, citations and stale-policy handling. |
| Distinct successful transaction IDs | Pending, repeated and conflicting rows are not additional settlement evidence. | Strict rule refuses complex multi-charge cases; manual reconciliation. |
| Snapshot+revision optimistic locking | Prevent stale or repeated draft approval. | SQLite write lock is sufficient for local demo; production needs Postgres transactions and migration. |
| SHA-256 evidence & audit chain | Detect accidental revision mismatch and preserve history in application. | Does not protect against privileged DB rewrite; use external signed append-only audit. |
| Pure static UI | Lower setup cost on Mac, no bundler or paid cloud. | React/Next upgrade beneficial at scale; current UI browser visual verification pending. |
| Model advisory opt-in | Demonstrates structured schema, quote validation, local data control and graceful fallback. | Does not resolve unsupported requests automatically; live Qwen 0.5B results show poor semantics; stronger models and independent human labels required before use. |

## Boundaries
No real integrations; no mutation in fixture ledger; no financial tools; no inbox or outbound actions. Demo session endpoint mints random workspace-scoped tokens for fictional customer and reviewer roles in same client, so users can rehearse both roles. It is not a security system for real accounts. Use only local loopback. Bearer tokens stored hashed at rest; no expiry because this is a short-lived demo, no real identities. Review notes stored as text. UI avoids rendering injected HTML. The application cannot authenticate real people or guarantee tamper-proof operation.
