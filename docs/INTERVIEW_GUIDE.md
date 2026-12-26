# Interview walkthrough: explain rather than memorize

## 30-second answer
“ResolveIQ is a synthetic customer-support investigation prototype. It routes English, Hindi, Telugu and mixed-language complaints through read-only scoped payment lookups, a deterministic evidence decision, versioned policy citation and human review. In the demo, two settled charges create a review candidate, but changing one to pending removes that conclusion. The prototype is AI-assisted, offline by default, and not deployed against actual customer data.”

## Be ready to explain
- **Why no unconditional refund?** Pending authorizations are not settled charges. Two unique matching successes plus no prior refund are needed to recommend review; even then no funds move.
- **Why use an ID rather than asking the LLM to SQL-query the database?** A strict recognizer, authorized tenant scope and explicit read-only functions make the access boundary auditable. An LLM should never grant authorization.
- **How do citations work?** Records have IDs, the policy has ID/version; the decision is derived from actual retrieved states and then the template cites the evidence. Citation presence is checked in benchmarks, independent of general language quality.
- **What changes on rerun?** Same case ID, incrementing revision, fresh result hash, pending review. A stale or wrong hash is rejected atomically. Prior snapshot remains in history.
- **What does approval do?** Only changes current draft review status and appends an event; there is no send or refund endpoint.
- **Why SQLite?** Single-operator local project, simple reproducibility. For production, use authenticated role grants, Postgres tenant constraints, configurable policy registry, rate limits and independent audit retention.
- **How would you use GenAI?** The opt-in Ollama adviser returns a schema-validated language/intent suggestion grounded in an exact quote. It cannot invoke tools or override policy. Actual local Qwen 0.5B inference revealed weak semantic quality despite schema compliance; all evidence gates were unchanged. Ollama-specific transport untested live. A retrieval model at scale requires policy metadata, evaluation and abstention.
- **Why 98.33%, not 100%?** Five retained unseen paraphrases safely escalated. Synthetic cases share fixtures; the benchmark does not prove general-language performance, and a native-speaker review is still needed.
- **What is your contribution?** Describe only the components you actually inspected, ran or modified yourself. This project was developed with AI assistance from your brief, not employer experience. Learn the flow, run all tests, make a deliberate change (for example, a new independently labelled scenario) and explain the consequence.

## Rehearsal exercise
1. Run default demo; record the order, two payments and policy IDs.
2. Change second status to pending; explain why potential excess disappears.
3. Run one test yourself: `python -m unittest discover -s tests -p test_engine.py -v`.
4. Open engine.py, locate `rule_decision`, then app.py and store.py; describe how each layer protects the decision.
5. Add a fictional edge case and independent expected outcome in your own branch; test it; write a short rationale and preserve the honest evaluation baseline.
