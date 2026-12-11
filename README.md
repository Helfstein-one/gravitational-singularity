<div align="center">
  <img src="assets/singularity_hero_v2.jpg" alt="Gravitational Singularity — Otimizador Cognitivo Híbrido & Recursive Harnessing" width="100%" style="border-radius: 12px; margin-bottom: 20px;" />

  # Antigravity Supercharged: Gravitational Singularity
  ### Fábrica Local de Tokens & Otimizador Cognitivo Híbrido para Apple Silicon (Mac M4 16GB)

  [![Status](https://img.shields.io/badge/Status-Active%20Production-22c55e?style=for-the-badge)](#)
  [![Tests](https://img.shields.io/badge/Tests-194%20Passed-38bdf8?style=for-the-badge)](#)
  [![Architecture](https://img.shields.io/badge/Architecture-Hexagonal%20Zero--Cloud-8b5cf6?style=for-the-badge)](#)
  [![Hardware](https://img.shields.io/badge/Hardware-Apple%20Silicon%20%7C%20CPU%20Stdlib-f59e0b?style=for-the-badge)](#)
  [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=for-the-badge)](LICENSE)
</div>

---

> **Visão Geral:** Framework agêntico de alta contenção para o Antigravity IDE e ambientes de desenvolvimento modernos, otimizado para hardware Apple Silicon (MacBook M-Series, 16GB RAM). Opera em arquitetura híbrida assimétrica: **Tier 0 Local (Metal GPU / Ollama)** para mecânica, AST e rascunhos com custo zero de nuvem, reservando o **Cloud SaaS (Gemini 2.0 Pro)** estritamente para planejamento macro e raciocínio de alta ordem. Redução comprovada de **8.7x** no consumo de tokens e **88.5%** de economia global.

---

## 🚀 A Jornada de Uma Chamada: Do Prompt ao Código

<div align="center">
  <img src="assets/call_journey_pipeline.svg" alt="Pipeline Visual de 5 Estágios" width="100%" style="margin: 15px 0;" />
</div>

A arquitetura opera em 5 estágios progressivos com aprendizado contínuo (**Harness²**):
1. **Entrada Bruta:** Interceptação da tarefa e contexto (~50k tokens).
2. **Roteador Híbrido, AST & Experience L2:** Classificação determinística (Sistema 0), lookup `(cue, lesson)` em SQLite FTS5 (**0.24 ms**) e poda AST/Repo-Map (**&gt;68% de corte**).
3. **Execução Híbrida & Propose–Probe–Compose (`k=2`):** Rascunho contrastivo no **Qwen 7B** e auditoria/seleção no **DeepSeek R1** locais (**\$0.00**), escalando ao Gemini apenas decisões arquiteturais.
4. **Guardrail In-Memory & SurfaceSpec:** Validação AST + SMT em RAM (**&lt;0.26 ms**) e contrato *omitted-is-inherited* em arquivos de harness (**0.004 ms**, fail-closed).
5. **Persistência Limpa & Experience Reflector:** Aplicação cirúrgica de diff no SSD, destilação de lição via `hermes3:3b` e commit sem ruídos.

---

## 🌌 O Conceito & As 5 Analogias Práticas

| Analogia Prática | O Que Faz no Sistema | Modelo / Componente | Ganho de Eficiência |
| :--- | :--- | :--- | :---: |
| **1. Oficina de Artesãos Locais** | Resolve tarefas mecânicas em RAM | `smollm2:1.7b`, `deepseek-r1`, `qwen 7B` | **$0.00** custo de nuvem |
| **2. Raio-X do Esqueleto AST** | Poda corpos imperativos mantendo tipos | `ast-search` + Merkle Engine | **>68% a 92%** menos tokens |
| **3. Guarda-Costas com Detector** | Barra quebras de sintaxe antes do SSD | `hook_pre_tool.py` (0.26ms) | **5k a 15k** tokens poupados/erro |
| **4. Fita Métrica Cirúrgica** | Proíbe reescrita integral de arquivos | `replace_file_content` (Ponytail) | **Zero** retrabalho de diff |
| **5. Destilador de Memória** | Condensa histórico de 2M tokens em fatos | `session-distiller` (`hermes3:3b`) | **<500 tokens** de memória pura |

---

## 📚 Jornada do Conhecimento (Trilha em 8 Níveis)

Para uma curva de aprendizado progressiva, a documentação está organizada como uma jornada contínua — comece pelo [**Índice Central da Jornada (`docs/README.md`)**](docs/README.md):

```
Nível 0 (Setup) ──> Nível 1 (Conceitos) ──> Nível 2 (Patterns) ──> Nível 3 (Hexagonal) ──> Nível 4 (Conselho) ──> Nível 5 (Produto) ──> Nível 6 (Benchmarks) ──> Nível 7 (Harness²)
```

| Nível | Guia Especializado | Foco Técnico |
| :--- | :--- | :--- |
| ⚪ **Nível 0** | 🚀 [**Índice da Jornada**](docs/README.md) · [**Quickstart & CLI**](docs/quickstart_and_cli.md) | Setup em 1 comando, CLI `singularity`, MCP e A2A |
| 🟢 **Nível 1** | 💡 [**Conceitos & Análise de Custos**](docs/concepts.md) | As 5 analogias, estudo de caso de Genebra e eliminação de desperdício |
| 🟡 **Nível 2** | 🧩 [**Padrões de Arquitetura Híbrida**](docs/architecture_patterns.md) | RouteLLM, FrugalGPT, Speculative Decoding e BNF Grammar |
| 🟠 **Nível 3** | 🏛️ [**Arquitetura Hexagonal & SOLID**](docs/architecture.md) | Ports & Adapters, contratos estritos e fluxo E2E de execução |
| 📁 **Nível 3.5** | 🏗️ [**Estrutura do Código**](docs/codebase_structure.md) · [**Abstrações**](docs/abstractions.md) | Mapeamento de módulos, árvore de diretórios e catálogo de abstrações |
| 🟣 **Nível 4** | 👥 [**Protocolo Vision Quest**](docs/vision_quest.md) · [**Modelos M4**](docs/models.md) | Mente sintética, dinâmica adversarial e Conselho de Agentes |
| 🔵 **Nível 5** | 📦 [**Produtização & Governança**](docs/productization_and_holistic_guide.md) | Benchmark (Aider/Continue), Teto 8.5GB VRAM no M4 e OpenTelemetry |
| 📊 **Nível 6** | 📈 [**Resultados & Benchmarks**](docs/benchmarks.md) · [**Limites**](docs/platform_limits.md) | 194 testes, redução AST 82.2%, latências e limites de RAM/SSD |
| 🔁 **Nível 7** | 🧠 [**Recursive Harnessing (Harness²)**](docs/architecture.md#7-recursive-harnessing--contrastive-probing-padrões-harness) | Experience Library L2 (`cue, lesson, evidence`), `SurfaceSpec` e Propose–Probe–Compose (`k=2`) |
| ⚙️ **Anatomia** | 🔬 [**Anatomia da Centrífuga de Tokens**](docs/anatomy/singularity_centrifuge.html) | Visualização interativa e mapeamento mecânico laboratorial |

---

## ⚡ Apple Silicon M4: Co-Residência & Governança de Memória (16 GB)

<div align="center">
  <img src="assets/vram_footprint.svg" alt="Pegada de Memória Unificada dos Modelos Locais" width="100%" style="margin: 15px 0;" />
</div>

Em máquinas com 16 GB de RAM, o sistema operacional e aplicativos ocupam 6-8 GB. O **`DynamicAgentGovernor`** assegura um **teto rígido de 8.5 GB de VRAM**, mantendo mais de **7.5 GB livres** e impedindo swap de disco a todo custo.

* **Tríade Ativa Fixa (`keep_alive: -1`):** `deepseek-r1:1.5b` (~0.95 GB) + `qwen2.5-coder:7b` (4.43 GB) + `nomic-embed-text` (0.31 GB) = **~5.7 GB VRAM**.
* **Modelos Sob Demanda (`keep_alive: 3m`):** `qwen3:8b`, `phi4-mini:3.8b`, `smollm2:1.7b`, `qwen2.5-coder:3b`, `hermes3:3b` e `llama-guard3:1b` carregam sob demanda e expiram após 3 minutos para preservar os 16 GB de RAM e **15 Gi livres** em SSD (veja [**Limites da Plataforma**](docs/platform_limits.md)).
* **Velocidades Medidas ao Vivo (Mac M4):**
  - `deepseek-r1:1.5b`: **73.38 tokens/s** (TTFT: 127.92 ms).
  - `smollm2:1.7b`: **44.03 tokens/s** (TTFT: 53.86 ms).
  - `qwen2.5-coder:3b`: **38.63 tokens/s** (TTFT: 97.22 ms).
  - `qwen2.5-coder:7b`: **17.69 tokens/s** (TTFT: 210.43 ms, 4.43 GB VRAM).
  - `nomic-embed-text`: **528.85 ms** (768 dimensões, 0.31 GB VRAM).

---

## 👥 O Conselho Neural: Papéis Assimétricos

<div align="center">
  <img src="assets/neural_council_v2.jpg" alt="O Conselho Neural — 5 Papéis Assimétricos" width="100%" style="border-radius: 12px; margin: 15px 0;" />
</div>

| Agente / Papel | Modelo Local / Nuvem | Função Estrutural no Chassi Neural | Custo Cloud |
| :--- | :---: | :--- | :---: |
| **1. O Orquestrador (Mente)** | `Gemini 2.0 / 2.5 Pro` | Decomposição macro e invariantes de sistema (Tier 3) | Base (\$1.50/M) |
| **2. O Construtor (Builder)** | `qwen2.5-coder:7b` | Síntese cirúrgica + Propose `k=2` sob gramática BNF | **\$0.00** |
| **3. O Auditor (Skeptic)** | `deepseek-r1:1.5b` | Red-team adversarial + seleção contrastiva a ~73 tok/s | **\$0.00** |
| **4. O Explorador (Scout)** | `nomic-embed-text` | RAG vetorial e busca híbrida RRF em RAM | **\$0.00** |
| **5. O Escriba (Distiller / Reflector)** | `hermes3:3b` | Destilação BDI + Experience Library `(cue, lesson, evidence)` | **\$0.00** |

---

## 🏛️ Arquitetura da Solução de Ponta a Ponta

<div align="center">
  <a href="assets/solution_architecture.svg">
    <img src="assets/solution_architecture.svg" alt="Arquitetura de Execução Agêntica" width="100%" style="border-radius: 12px; margin: 15px 0; border: 1px solid #30363d;" />
  </a>
  <p><em>Figura 1: Arquitetura completa da solução — Do prompt à gravação em disco com validação in-memory. [<a href="assets/solution_architecture.svg">Abrir SVG Vetorial em Alta Resolução</a>]</em></p>
</div>

---

## 🚀 Instalação & Início Rápido

O setup é totalmente automatizado e idempotente:

```bash
# Setup em 1 comando (cria .venv, instala dependências e executa diagnóstico)
./start-here.sh

# Auto-configurar MCP portátil e perfil de modelos por RAM (8GB / 16GB / 32GB+)
singularity init --client print --ram auto

# Validar saúde do chassi e hardware
singularity doctor

# Iniciar servidor MCP Unificado (16 tools para Antigravity, Cursor, Claude e VS Code)
singularity mcp

# Iniciar servidor A2A (Google Agent2Agent HTTP + JSON-RPC na porta 8766)
singularity a2a

# Executar suíte completa de testes
pytest -q
```

> 📖 **Instruções Detalhadas de Instalação:** Veja o guia completo com todas as flags e modos isolados em [**`docs/quickstart_and_cli.md`**](docs/quickstart_and_cli.md).

---

## 🛠️ Ferramentas MCP Locais (`local-llm-mcp`)

O servidor `src/adapters/inbound/mcp_adapter.py` expõe **16 ferramentas** via Stdio JSON-RPC com telemetria automática em `~/.gemini/config/local_models_usage.json`:

| Tool MCP | Modelo Local Padrão | Função |
| :--- | :---: | :--- |
| `query_local_llm` | `deepseek-r1:1.5b` | Inferência local genérica com custo zero em nuvem |
| `local_extract_json` | `deepseek-r1:1.5b` | Extração estruturada JSON / regex |
| `local_format_code` | `qwen2.5-coder:3b` | Formatação, boilerplate e refatoração leve |
| `local_semantic_search` | `nomic-embed-text` | Busca semântica AST-aware em RAM |
| `local_draft_patch` | `qwen2.5-coder:7b` | Patch cirúrgico via `UnifiedExecutionPipeline` + AST |
| `local_distill_session` | `hermes3:3b` | Destilação epistêmica de sessão (<500 tokens) |
| `local_adversarial_review` | `deepseek-r1:1.5b` + `qwen2.5-coder:7b` | Auditoria Skeptic + refinamento Builder com validação AST |
| `local_contrastive_refine` | `qwen2.5-coder:7b` + `deepseek-r1:1.5b` + `hermes3:3b` | Propose–Probe–Compose (`k=2`) + Experience Library L2 |
| `compress_ast` | AST In-Memory | Poda corpos mantendo assinaturas (>68% redução) |
| `route_task` | `HybridRoutingEngine` | Classifica complexidade (Tier 0 local vs Cloud) |
| `get_vram_status` | `DynamicAgentGovernor` | Estado do teto de 8.5 GB VRAM e modelos ativos |
| `refine_prompt_ste100` | `smollm2:1.7b` / System 0 | Linter e reescrita ASD-STE100 (<=20 palavras/frase, voz ativa) |
| `local_math_solve` | System 0 AST + `deepseek-r1:1.5b` | Cálculo determinístico AST e tradução TIR para linguagem natural |
| `local_security_audit` | System 0 Regex + `llama-guard3:1b` | Auditoria de segredos, PII e *prompt injection* |
| `local_generate_tests` | `qwen2.5-coder:3b` + AST | Geração local de testes `pytest` validados em RAM |
| `local_sql_query` | `qwen2.5-coder:3b` + `sqlite3` | Síntese e execução read-only de queries SQLite |

---

## 🔁 Recursive Harnessing & Contrastive Probing (Padrões Harness²)

<div align="center">
  <img src="assets/harness2_recursive_singularity.jpg" alt="Recursive Harnessing & Contrastive Probing" width="100%" style="border-radius: 12px; margin: 15px 0;" />
</div>

Incorporando os 3 mecanismos centrais do `google-research/harness2` sob orçamento local Tier 0 (**\$0.00 nuvem**, pico **&lt; 7.4 GB VRAM**):

<div align="center">
  <a href="assets/harness2_contrastive_loop.svg">
    <img src="assets/harness2_contrastive_loop.svg" alt="Fluxo Propose-Probe-Compose e Experience Library" width="100%" style="border-radius: 12px; margin: 15px 0; border: 1px solid #30363d;" />
  </a>
  <p><em>Figura 2: Loop Contrastivo k=2, SurfaceSpec Guardrail e Experience Library L2. [<a href="assets/harness2_contrastive_loop.svg">Abrir SVG Vetorial</a>]</em></p>
</div>

| Componente | Implementação | Latência Mediana (Mac M4) |
| :--- | :--- | :---: |
| **Per-Domain Experience Library** | `SqliteExperienceLibraryAdapter` (`cue`, `lesson`, `evidence` em WAL + FTS5) | **0.24 ms** (query) / **0.70 ms** (record) |
| **SurfaceSpec Guardrail** | `HarnessSurfaceSpec` em `GuardrailInterceptor` (*omitted-is-inherited* + token cap) | **0.004 ms** |
| **Contrastive Probe–Compose** | `AdversarialReflector.contrastive_probe_and_compose(k=2)` + `ExperienceReflector` | **0.41 ms** (overhead AST/SMT) |

---

## 🤝 Protocolo A2A (Google Agent2Agent)

O servidor [a2a_adapter.py](src/adapters/inbound/a2a_adapter.py) expõe o Conselho Neural via HTTP + JSON-RPC 2.0 (`singularity a2a --port 8766`):
* **`GET /.well-known/agent.json`**: Agent Card com as skills `builder`, `skeptic`, `scout`, `distiller`, `ste100`, `math`, `security`, `tests` e `sql`.
* **`POST /`**: Métodos `tasks/send`, `tasks/get` e `tasks/cancel` integrados ao `SwarmOrchestrator` e `AdversarialReflector`.

---

## 📊 Veredito de Qualidade & CI/CD em Produção

* **Status da Suíte:** **194 testes aprovados** (`pytest -q`).
* **Grafo de Arquitetura:** **92/92 módulos rastreados** e alcançáveis (`scripts/reachability.py`).
* **Linter & Qualidade:** **Zero erros ou alertas** (`ruff check src scripts tests`).
* **CI/CD Paralelo:** 29 jobs executados em paralelo com path-filtering e caching de dependências no GitHub Actions.
