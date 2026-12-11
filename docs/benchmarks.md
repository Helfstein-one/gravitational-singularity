# Empirical Benchmarks & Real-World Telemetry

> ⬅️ [Produtização](productization_and_holistic_guide.md) | 🗺️ [Índice da Jornada](README.md) | ➡️ [Limites da Plataforma](platform_limits.md)

This document records **measured, empirical benchmarks** captured directly from local **Apple Silicon M4 (16 GB)** hardware and automated test runs.

## 1. Local Model Inference Speeds (Apple Silicon M4, Ollama API)

Measured via `scripts/benchmark_live_ollama.py` on local hardware:

| Model | Role in Singularity | Measured Throughput (tok/s) | TTFT (Time to First Token) | Resident VRAM / Disk |
| :--- | :--- | :---: | :---: | :---: |
| **`deepseek-r1:1.5b`** | Skeptic Audit & Math TIR | **73.38 tok/s** | 127.92 ms | ~0.95 GB |
| **`smollm2:1.7b`** | ASD-STE100 Prompt Refiner | **44.03 tok/s** | 53.86 ms | 1.8 GB disk |
| **`qwen2.5-coder:3b`** | Tests, SQL & Code Formatting | **38.63 tok/s** | 97.22 ms | 1.9 GB disk |
| **`qwen2.5-coder:7b`** | Builder & Local Patch Drafter | **17.69 tok/s** | 210.43 ms | 4.43 GB |
| **`nomic-embed-text`** | Semantic RAG & Merkle Index | **528.85 ms / doc** | N/A (Embedding) | 0.31 GB |

---

## 2. Live Optimization & Agentic Measurements

| Optimization Mechanism | Implementation | Measured Result | Cloud Cost Impact |
| :--- | :--- | :---: | :---: |
| **System 0 AST Compression** | `compress_ast` on `adversarial_reflector.py` | **82.2% reduction** (`6,262 -> 1,082 chars`) | Eliminates full-file prefill |
| **ASD-STE100 Prompt Refiner** | `refine_prompt_ste100` (`smollm2:1.7b`) | **46.0% reduction** (`0.25 -> 1.0` compliance) | Cuts input tokens & retries |
| **MCP Schema Pruning (STE-100)** | `TOOLS` in `mcp_adapter.py` | **23.0% reduction** (`6,551 -> 5,043 chars`) | Saves ~377 fixed tokens/turn |
| **L0 Semantic Cache + SMT Gate** | `SemanticPromptCache` + `SmtFormalVerificationGate` | **`<1 ms` bypass** on cache/SMT hits | Skips redundant local inference |
| **Deterministic TIR Math** | `SafeMathAstEvaluator` + `deepseek-r1:1.5b` | **0% arithmetic hallucination** (`<1 ms` pure AST) | $0.00 |
| **Local Security Guard** | Regex + `llama-guard3:1b` | Verified `safe` / secret interception | $0.00 |
| **Terminal Output Slicing** | `scripts/test-slicer` & RTK | **>90%** (<80 tokens retained) | Suppresses build/test logs |
| **Per-Domain Experience Library** | `SqliteExperienceLibraryAdapter` (WAL + FTS5) | **0.236 ms** query / **0.700 ms** record (median) | Reuses domain lessons locally ($0.00) |
| **SurfaceSpec Harness Guardrail** | `HarnessSurfaceSpec` in `GuardrailInterceptor` | **0.004 ms** median check | Blocks full-file harness rewrites |
| **Contrastive Probe–Compose (`k=2`)** | `AdversarialReflector.contrastive_probe_and_compose` | **0.411 ms** median AST/SMT probe overhead | Eliminates cloud rollouts ($0.00) |

---

## 3. Test Suite, Protocols & Architecture Integrity

- **Total Automated Unit, Integration & E2E Tests**: **194 tests** passing (`pytest -q`).
- **Architecture Reachability**: **All modules reachable**, 0 isolated modules (`scripts/reachability.py`).
- **Protocols**: **16 MCP tools** (`src/adapters/inbound/mcp_adapter.py`) + **9 A2A skills** (`src/adapters/inbound/a2a_adapter.py`).
- **Hardware Limits**: See [`docs/platform_limits.md`](platform_limits.md) for M4 16 GB VRAM cap (8.5 GB) and runtime constraints.
