# ⚠️ Relatório Técnico: Limites da Plataforma (Mac M4 16 GB)

> ⬅️ [Benchmarks](benchmarks.md) | 🗺️ [Índice da Jornada](README.md) | ➡️ [Recursive Harnessing](architecture.md#7-recursive-harnessing--contrastive-probing-padrões-harness)

Este documento registra os **limites físicos, arquiteturais e operacionais medidos** do **Gravitational Singularity** em um **Apple Silicon M4 (16 GB de memória unificada, 228 GB SSD)**.

---

## 1. Limites de Hardware & Memória (Apple Silicon M4 — 16 GB)

| Recurso | Capacidade Total | Consumo Base (macOS + IDE) | Orçamento Singularity | Margem Segura |
| :--- | :---: | :---: | :---: | :---: |
| **Memória Unificada (RAM/VRAM)** | 16.0 GB | ~7.5 – 11.5 GB (ativo + comprimido) | **8.5 GB máx.** (`DynamicAgentGovernor`) | ~4.5 – 7.5 GB livres |
| **Armazenamento (SSD)** | 228 Gi | ~19 Gi sistema + ~25 Gi modelos Ollama | **11 modelos (~23 GB)** | **14 Gi livres** |

### Restrições Críticas de Co-Residência
* **Regra da Tríade Fixa (`keep_alive: -1`):** Apenas `deepseek-r1:1.5b` (~0.95 GB) + `qwen2.5-coder:7b` (4.43 GB) + `nomic-embed-text` (0.31 GB) = **~5.7 GB** devem permanecer fixos em GPU.
* **Proibição de 2 Modelos 7B Simultâneos:** `qwen2.5-coder:7b` (4.7 GB) + `deepseek-r1:7b` (4.7 GB) somam **9.4 GB**, ultrapassando o teto de **8.5 GB** e causando *swap* em disco. Por isso `OllamaClientAdapter` aplica `keep_alive: "3m"` a todos os modelos secundários/pesados.
* **Pressão de I/O em Disco:** Durante `ollama pull` ou indexação intensa, operações com mmap (`PromptCacheAdapter`) podem sofrer latência acima de 25 ms (~106–209 ms).

---

## 2. Limites dos Modelos Locais & Runtimes

1. **Aritmética Pura em Modelos Pequenos / Binários:**
   * Modelos quantizados (4-bit) ou binários/ternários (1.58-bit como `BitNet b1.58`) alucinam em cálculos multi-dígito se executados nos pesos neurais.
   * **Mitigação ativa:** `MathTirSolver` (`local_math_solve`) executa expressões diretas em RAM via `SafeMathAstEvaluator` (`<1 ms`) e usa o LLM apenas para traduzir problemas em linguagem natural (TIR).
2. **Comportamento Chain-of-Thought de `qwen2-math:1.5b`:**
   * Em testes ao vivo no Ollama, `qwen2-math:1.5b` tende a responder com prosa passo a passo mesmo quando instruído a retornar apenas uma expressão Python. Por isso o `MathTirSolver` usa `deepseek-r1:1.5b` como tradutor padrão e `qwen2-math:1.5b` como fallback.
3. **Incompatibilidade Nativa de 1.58-bit no Ollama Padrão:**
   * O Ollama (`llama.cpp` GGUF padrão) não executa nativamente pesos ternários `i2_s` do `BitNet b1.58 2B4T`; isso exige o runtime separado `bitnet.cpp` (omitido neste setup para preservar os 14 Gi livres em SSD).

---

## 3. Limites Arquiteturais & de Protocolo

* **Execução Sequencial no `SwarmOrchestrator`:** As tarefas do enxame (`Scout → Builder → Skeptic → Distiller`) executam em série com *time-slicing* de VRAM para respeitar o teto de 8.5 GB; paralelismo real de múltiplos modelos 3B/7B causaria evicção constante.
* **Protocolo A2A (`a2a_adapter.py`):** Implementa `GET /.well-known/agent.json` e JSON-RPC 2.0 (`tasks/send`, `tasks/get`, `tasks/cancel`) de forma síncrona por requisição (`streaming: False`, sem SSE nem *push notifications*).
* **Agente SQL (`SqlDataAgent`):** Restrito estritamente a consultas `SELECT` *read-only* (`mode=ro` no SQLite, máximo de 50 linhas retornadas); comandos `INSERT/UPDATE/DELETE/DROP` são bloqueados.
* **Agente de Testes (`TestWriterAgent`):** Gera e valida sintaxe AST em RAM, mas não executa código arbitrário gerado pelo LLM sem aprovação.

---

## 4. Limites de Integração com o Cliente (Antigravity IDE)

* **Hook `PreToolUse` (`hook_pre_tool.py`):** Embora o `GuardrailInterceptor` funcione 100% em testes com JSON completo, logs reais em `~/.cache/event-horizon/hook_errors.log` mostram que o runtime do cliente envia payloads truncados (`58–69` bytes, `'{' was never closed`) no `stdin` para determinadas chamadas, acionando o fallback seguro `{"decision": "allow"}`.
* **Cache de Schemas MCP:** O cliente faz cache das definições de ferramentas no início da sessão; novas tools adicionadas em `mcp_adapter.py` exigem reinício do servidor MCP / sessão.
* **Daemon de Telemetria (`:7890`):** `token_tracker_server.py` não sobe automaticamente no boot do sistema; o histórico persistente continua sendo gravado em `~/.gemini/config/local_models_usage.json`.
