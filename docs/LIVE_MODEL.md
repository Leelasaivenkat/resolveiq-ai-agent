# Live local-model experiment: real inference, not fabricated outputs

The separate advisory model gap was tested on **actual local CPU inference**. This does not replace the reliable offline agent or assert production-quality LLM behavior. The model can classify complaint intake only; it never receives ledger records, policies, account tokens or review permissions.

## Provenance

| Item | Verified source / recorded identity |
|---|---|
| Model | Qwen2.5-0.5B-Instruct, official Qwen GGUF Q4_K_M; Apache-2.0 |
| Pinned model repo revision | `9217f5db79a29953eb74d5343926648285ec7e67` |
| Model file SHA-256 | `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db` |
| Source | [Official Qwen model](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF), [pinned weight](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf) |
| Runtime | llama.cpp 1.2.0-dev build 13714, commit `26d4e0308` |
| Official release | [b13714](https://github.com/ggml-org/llama.cpp/releases/tag/b13714), downloaded CPU Ubuntu x64 archive SHA-256 `bae7c0b5fb88203158e48c78875c14a8e80181492e216987e08e392c50e48add` |
| Runtime endpoint | Local loopback 127.0.0.1:8765, 4 CPU threads, context 2048, GPU disabled, one slot |
| Cost | No paid APIs or keys; local model inference API charge $0; electricity/compute costs unmeasured |

The official model weight was ~469 MiB on disk; official CPU runtime archive ~24 MiB. Neither binary nor weights are distributed in this repository. No account sign-in, private information or external inference provider was involved.

## Actual results (12 representative cases per run)

| Metric | Baseline | Few-shot V1 |
|---|---:|---:|
| Cases | 12 | 12 |
| Actual model responses | 9 | 9 |
| Guarded prompts skipped before model | 3 | 3 |
| Schema + exact quote accepted | 9/9 | 7/9 |
| Correct intent (over ALL inference attempts) | 1/9 | 4/9 |
| Correct language (over ALL inference attempts) | 5/9 | 1/9 |
| Evidence gate unchanged and expected | 12/12 | 12/12 |
| Financial actions exposed | 0 | 0 |
| Median attempt runtime | 3,564.55 ms | 3,755.25 ms |

[Raw baseline](../eval/live-model-baseline.json) · [Raw few-shot run](../eval/live-model-few-shot.json) retain all actual captured local outputs, latency, token counts, rejection and evidence results. The baseline was captured before prompt changes; the prompt version is not present in its original raw JSON. Few-shot prompts use independently phrased examples, but this table compares the same fixed representative cases and is **development-only**. It does not establish generalization.

**Important distinction:** Schema and exact-quote validity are not semantic correctness. The tiny model often called an obvious duplicate complaint unsupported, and the few-shot version misclassified several languages. Two few-shot outputs failed quote/schema checks and were rejected. A structurally valid model suggestion remains advisory only, even if wrong; the actual lookup/decision gate and cited support draft remain deterministic. A missing reference, pending transaction, inaccessible account and injection guards were correctly handled regardless of model output. Both runs preserve all expected evidence decisions, with no model influence over money or action.

A further disjoint held-out suite was specified before inspecting few-shot results. Cloud execution became severely throttled; its first two requests timed out (~70s each), so the run was stopped rather than report incomplete metrics as a successful evaluation. No held-out live-result file exists. A stronger 1.5B Q4_K_M download was also stopped within the configured time/size budget (partial ~138 MiB, no inference). Both artifacts were removed from the ignored runtime folder. The runnable independent held-out suite remains available. No claim is made that 1.5B was tested or that model semantics are ready for deployment.

## Reproduce on a Mac with free local Ollama

No further user action is required for the above actual llama.cpp run. To test an optional different runtime or a stronger model yourself, download and open the official [Ollama macOS app](https://ollama.com/download/mac), follow its CLI setup, and use a local model (no sign-in or API key required for local inference).

From this repository's folder after activating its Python virtual environment:

```bash
ollama pull qwen2.5:0.5b
python eval/live_model_eval.py --backend ollama --model qwen2.5:0.5b --suite held_out --prompt-variant few_shot_v1 --output eval/own-local-model-results.json
```

Official [0.5B model card](https://ollama.com/library/qwen2.5:0.5b) lists ~398 MB (Ollama's quantized artifact differs from the original Qwen GGUF above). For the ~986 MB Apache-2.0 [1.5B model](https://ollama.com/library/qwen2.5:1.5b), use `ollama pull qwen2.5:1.5b` and replace model argument; results may differ. [Ollama structured output docs](https://docs.ollama.com/capabilities/structured-outputs). The Ollama transport is mock-tested but was not live-tested here. No model pull is initiated by the benchmark itself; it checks that the local model already exists and records local version/digest.

Use a distinct output filename, not the committed evidence. If no actual model response is captured, the evaluator exits nonzero and does not produce a misleading result file.

## Reproduce tested llama.cpp route (Linux / equivalent runtime)

Install the CPU binary from the official release above, download only pinned GGUF, and verify its digest before starting. On Linux paths depend on unpack location. Example:

```bash
llama-server -m /path/to/qwen2.5-0.5b-instruct-q4_k_m.gguf \
  --alias qwen2.5-0.5b-q4km --host 127.0.0.1 --port 8765 -ngl 0 -t 4 -tb 4 -c 2048 -np 1
# In another terminal, from the project folder:
python eval/live_model_eval.py --backend llama_cpp --model qwen2.5-0.5b-q4km \
  --model-sha256 74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db \
  --runtime-version "llama.cpp 1.2.0-dev build 13714 commit 26d4e0308" \
  --suite representative --prompt-variant baseline --output eval/own-llama-results.json
```

The benchmark accepts only pinned loopback endpoints and fixed fictional complaints. It validates JSON Schema and exact substring, rejects tool calls, collects only safe raw output, and checks the business decision before/after. Source: [llama.cpp server structured formats](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md). Keep server loopback-only and stop it after testing; do not expose simulated auth or inference publicly.

The no-install [guest simulation](guest-demo.html) is intentionally different: it embeds two deterministic engine snapshots and a local in-memory review state, with no backend or model calls.
