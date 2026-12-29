# ResolveIQ

**Actual workflow video:** [Watch the captioned terminal walkthrough (MP4)](docs/project-walkthrough.mp4) — Actual local API investigation, reviewer approval, stale-case rejection and audit history. Recorded local interaction with synthetic data; no narration.
**Evidence-first multilingual payment-support agent**  
A practical AI implementation portfolio case for Junior GenAI Developer, AI Automation Associate and AI Implementation Analyst roles.

![Computed evidence comparison, not a browser screenshot](docs/demo-evidence.svg)

> **Synthetic-only demonstration.** ResolveIQ never contacts a payment processor or sends a real message. The default working path is a deterministic offline agent, not a language model masquerading as one. An opt-in local LLM intake adviser is available separately and cannot alter decisions. All records, policies, accounts and investigations here are fictional.

## Business problem

A customer says, “Amount rendu sarlu cut ayyindi, but order okkate place ayyindi” (I was charged twice, but I only placed one order). A support reply must not mistake a temporary authorization for a second settled charge or promise a refund without verified evidence. ResolveIQ makes the investigation legible: identify an order, retrieve only account-scoped records, select a versioned policy, display citations, and require a reviewer to approve or reject the draft.

## Quick start

Python **3.12** recommended. Tested locally with Python 3.12, FastAPI 0.141.1, Pydantic 2.13.4, Uvicorn 0.52.1 and httpx 0.28.1. No database server, API key, paid service, Node runtime or external model is needed for the default demo.

```bash
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows PowerShell instead: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py
```

Open **http://127.0.0.1:8000**. The default fictional complaint automatically runs with account CUST-DEMO-01, order ORD-89210, and the two-successful-charge fixture. The sidebar provides Investigation, Audit trail and Evaluation. Interactive API docs: **http://127.0.0.1:8000/docs**.

First start needs internet for dependency installation unless already cached; subsequent default workflow runs offline. SQLite creates `runtime/resolveiq.sqlite3` on first start; this private file is ignored by Git. Set `RESOLVEIQ_DB` to a separate path if desired. The demo uses loopback only; do not expose a public server without replacing demo authentication.

## No-install guest demo

[Open the hosted guest simulation](https://leelasaivenkat.github.io/resolveiq-ai-agent/guest-demo.html) · [Download HTML](docs/guest-demo.html) (if browsing a repository without Pages, download and open this file locally). It contains all twelve computed fictional evidence states, a human-review checkbox, approve/reject and revision history. It performs no network calls, has no account or uploads, and is not the actual backend or live LLM. A separate JS contract test passed; see [guest result](eval/guest-demo-contract-results.txt).

## Two-minute walkthrough

1. Keep the default mixed Telugu/English complaint and open **Matching policy**. Verify one order worth ₹2,499, two successful transactions TXN-67301/TXN-67302 and no prior refund. Potential extra charge: ₹2,499, **review only**.
2. Read the citations in the draft, including POL-PAY-01. Write a reviewer note (“Both transaction IDs match the order; no previous refund appears”) and select **Approve draft**. This only updates review status for revision 1.
3. Change the **Payment ledger fixture** to **Second charge pending**. Rerun. Revision 2 has no confirmed excess; policy becomes POL-PAY-02; the old approval is not carried forward.
4. Open **Audit trail** to inspect the distinct actor, action, revision, timestamp and hash chain. Then open Evaluation to inspect measured performance and current benchmark results.

More test scenarios: matching completed refund, pending/partial refund, failed payment, mismatched currency/amount, repeated transaction ID, inconsistent status, missing and single payment. Try the second demo account with ORD-89210: the result reveals no order/payment evidence. Remove all order references: the workflow asks for one rather than guessing.

## Why the architecture is defensible

- **Data layer:** immutable JSON fixtures, integer minor currency units (no floating-point settlement decisions). Customer-scoped read-only lookups revalidate ownership independently.
- **Intake:** script detection and a bounded English/Hindi/Telugu/roman mixed-language lexicon. Missing, malformed or ambiguous reference requests return safe clarification; known injection and unsupported requests escalate.
- **Investigation:** auditable sequence: parse → authorized order → payments → refunds → versioned policy → deterministic decision gate. The tool functions do not accept natural-language SQL or mutate the ledger.
- **Review:** SQLite atomic optimistic revision checks, separate synthetic customer/reviewer bearer roles, evidence SHA-256, append-only application audit chain. A stale draft cannot be approved. This is simulated role separation, not production identity management; a database operator could rewrite records.
- **UI:** dependency-free accessible HTML/CSS/JS over real FastAPI endpoints. User text goes through textContent instead of HTML interpolation.
- **LLM:** optional local structured intake adviser, separate from the offline business-critical decision path. See [Model experiment](#optional-model-experiment).

## Evaluation: measured, not claimed

| Metric | Result |
|---|---:|
| Labelled synthetic fixture/utterance combinations | 299 |
| Correct evidence decisions | 299 / 299 (100%) |
| Correct action routing | 299 / 299 (100%) |
| Language label agreement on this fixed set | 299 / 299 (100%) |
| Unsupported structured claim/reference checks | 0 |
| Automated tests | 67 / 67 |
| Offline model calls / model API charges | 0 / $0 |

The original benchmark returned 294/299, with five conservative abstentions. The compositional matcher now recognizes those five previously missed examples, yielding 299/299 on the known dataset. This is regression coverage, not a held-out estimate. A separate synthetic challenge suite adds 15 varied complaint labels and two scope/settlement safeguards; all passed. This is **not** a general multilingual NLP score or independent human-reviewed translation assessment. The fixtures and benchmark are AI-assisted synthetic combinations; many share the same ledger structure. The evaluator checks records, source IDs, monetary recommendation and safety flags, not every possible nuance of natural language. See [evaluation method](docs/EVALUATION.md), [raw cases](eval/cases.json), [case-by-case results](eval/case_results.json), [summary including runtime](eval/results.json) and [test output](eval/latest-regression-output.txt).

```bash
python eval/make_cases.py
python eval/run_eval.py
python -m unittest discover -s tests -v
node --check web/app.js  # optional JS syntax check, Node installed
python eval/demo_evidence.py
```

To run the separate JavaScript DOM contract test (no real browser, Node 24+), start a second local server with `python -m uvicorn resolveiq.app:app --host 127.0.0.1 --port 8764`, then from another terminal run `node tests/ui_contract.mjs`. This uses fictional cases only.

Successful unittest output ends with `Ran 67 tests` and `OK`. Backend tests execute FastAPI's HTTP interface via TestClient (homepage, static assets, API, permissions, revisions, decision approval). A JavaScript DOM contract harness also passed against the live loopback Uvicorn server (actual HTTP API calls: initial duplicate, note validation, approval, pending rerun, audit, evaluation, account isolation and missing reference). See [UI contract result](eval/ui-contract-results.txt). **A full Chromium/browser screenshot and live browser interaction were not verified in the build environment**: the local Chromium executable was missing and the separate cloud browser could not reach localhost. The image above is generated directly from engine outputs, not an invented screenshot. The published guest demo is linked above; this local validation does not include visual browser testing.

A separate 30-complaint challenge was initially blind (synthetic AI-authored, no source or benchmark access by its writer): the pre-fix result was **16/30** decisions, **28/30** language labels, and **4** incorrect duplicate-review routes for unsupported/unsafe complaints. The safety follow-up brought this now-known regression set to **30/30** decisions and language labels, zero incorrect duplicate-review routes and zero payment records retrieved for unsupported/unsafe cases. No financial action occurred before or after. These are development results, not external validation. [Baseline evidence](eval/blind_challenge_baseline.json) · [Current challenge results](eval/blind_challenge_results.json).

A **fresh, separately authored 20-complaint holdout** was frozen before running this safety follow-up, with no tuning against its results: **11/20 exact decisions**, **19/20 language labels**, zero nonduplicate/unsafe complaints routed to duplicate review, zero payment records retrieved for those complaints, and zero financial actions. Only 2/8 duplicate complaints were recognized; three of four unsafe requests conservatively abstained rather than taking the exact unsafe route. This illustrates a real language-recall limitation. [Fresh holdout results](eval/fresh_holdout_results.json) · [Reproduce](eval/run_fresh_holdout.py). The 12-scenario published guest demo was separately verified in a real browser, including approval invalidation and reset.

## Optional model experiment

If Ollama and a suitable multilingual model are already installed locally, opt in to an **advisory-only** classification comparison:

```bash
# Example: substitute your actual installed local model name.
python -m resolveiq.model_advisor --model YOUR_LOCAL_MODEL
```

The adapter uses Ollama’s local loopback `/api/chat` endpoint with JSON Schema, temperature 0, bounded response, exact evidence-quote validation, no proxy/redirect and no tool calls. It rejects cloud model names. The model sees only the fictional complaint, not customer records, policies, payments or reviewer tokens. It does not change the deterministic outcome or draft. [Official structured output documentation](https://docs.ollama.com/capabilities/structured-outputs). Adapter behavior is unit-tested using mock transport (valid output, invalid quote, extra fields, tool requests, unavailability, guard skip, disagreement). The optional Ollama-specific transport was not live-tested, but the same strict adviser was **live-tested using llama.cpp and actual local Qwen2.5 0.5B Q4_K_M model inference**. Two 12-case runs each obtained 9 real model responses; three injection/empty test cases skipped the model. Baseline 9/9 schema/quote-valid, 1/9 intent and 5/9 language correct; independent few-shot prompt 7/9 schema/quote-valid, 4/9 intent and 1/9 language correct. Both maintained all 12 expected deterministic decisions unchanged and no financial action. This real quality limitation is why the LLM remains advisory only. See [live model experiment, raw results and reproducibility](docs/LIVE_MODEL.md). No paid external API or token charges were incurred; local inference electricity/compute cost is unmeasured. Held-out execution and stronger-model download were stopped due environment throttling, not represented as completed tests.

Run static guest contract: `node tests/guest_demo_contract.mjs`. Generate it from current engine outputs: `python eval/generate_guest_demo.py`.

## Repository map

```text
resolveiq/   engine.py · app.py · store.py · model_advisor.py
data/        fictional fixtures and decision-indexed policy passages
web/         real interactive UI and generated benchmark summary
tests/       engine, FastAPI, access-control, review and model-adapter tests
eval/        labelled cases, evaluator, full results, test output, preview generator
docs/        architecture, data dictionary, acceptance tests
```

[Architecture and decisions](docs/ARCHITECTURE.md) · [Data dictionary](docs/DATA_DICTIONARY.md) · [Acceptance tests](docs/UAT.md) · [Evaluation](docs/EVALUATION.md)

## Contribution, limits and next steps

Portfolio owner: Leela Sai Venkat Vamupalli. This was newly developed as an **AI-assisted portfolio demonstration**, based on the user's project brief; it is not previous employer work, real customer data, or proof of independent production engineering experience. The owner supplied the portfolio brief and priorities. Substantial implementation was AI-assisted; independently completed technical work has not yet been documented. No fictitious impact, customer deployment or production compliance is asserted.

Future work: production OIDC/session expiry and independently authorized human reviewers, real tenant-level authorization/security reviews, PostgreSQL, redacted event telemetry, multilingual labelled human evaluation, CI, live model regression and semantic policy retrieval, approved read-only payment connector, accessibility review and external audit storage. Keep actual refunds and messages outside the agent; operating teams own payment decisions.
