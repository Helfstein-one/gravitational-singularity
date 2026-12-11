# 🗺️ Jornada da Documentação — Gravitational Singularity

Guia estruturado em **8 níveis progressivos** para percorrer a plataforma desde o setup inicial até a arquitetura hexagonal, otimização em Apple Silicon M4 e o ciclo de **Recursive Harnessing (Harness²)**.

```mermaid
flowchart LR
    N0[Nível 0<br/>Quickstart & CLI] --> N1[Nível 1<br/>Conceitos]
    N1 --> N2[Nível 2<br/>Padrões Híbridos]
    N2 --> N3[Nível 3<br/>Arquitetura Hexagonal]
    N3 --> N35[Nível 3.5<br/>Código & Abstrações]
    N35 --> N4[Nível 4<br/>Conselho Neural]
    N4 --> N5[Nível 5<br/>Produtização]
    N5 --> N6[Nível 6<br/>Benchmarks & Limites]
    N6 --> N7[Nível 7<br/>Recursive Harnessing]
```

---

## 🧭 Trilha Gradativa de Leitura

| Nível | Documento | Público-Alvo / Objetivo |
| :---: | :--- | :--- |
| **0** | [**Quickstart & CLI**](quickstart_and_cli.md) · [**Portabilidade**](portability_matrix.md) | Subir o ambiente em 1 comando (`./start-here.sh`), configurar MCP/A2A e validar saúde (`singularity doctor`). |
| **1** | [**Conceitos & Análise de Custos**](concepts.md) | Entender as 5 analogias práticas, economia de 88.5% em nuvem e eliminação de desperdício de contexto. |
| **2** | [**Padrões de Arquitetura Híbrida**](architecture_patterns.md) | RouteLLM, FrugalGPT, Speculative Decoding e decodificação restrita por gramática BNF. |
| **3** | [**Arquitetura Hexagonal & SOLID**](architecture.md) | Ports & Adapters, contratos estritos, 6 camadas agênticas e pipeline E2E dos 5 estágios. |
| **3.5** | [**Estrutura do Código**](codebase_structure.md) · [**Catálogo de Abstrações**](abstractions.md) | Mapeamento dos diretórios `src/`, portas, adaptadores e abstrações de alta contenção. |
| **4** | [**Protocolo Vision Quest**](vision_quest.md) · [**Modelos Apple Silicon**](models.md) | Dinâmica adversarial Builder vs. Skeptic, Conselho Neural e perfilamento dos 9 modelos no M4. |
| **5** | [**Produtização & Governança**](productization_and_holistic_guide.md) | Teto rígido de 8.5 GB VRAM (`DynamicAgentGovernor`), OpenTelemetry e integração em IDEs. |
| **6** | [**Resultados & Benchmarks**](benchmarks.md) · [**Limites da Plataforma**](platform_limits.md) | Latências medidas ao vivo no Mac M4, redução AST, taxas de acerto e limites físicos de RAM/SSD. |
| **7** | [**Recursive Harnessing (Harness²)**](architecture.md#7-recursive-harnessing--contrastive-probing-padrões-harness) | Experience Library L2 (`cue, lesson, evidence`), `SurfaceSpec` Guardrail e Propose–Probe–Compose (`k=2`). |

---

## 🎨 Mapa de Diagramas & Visualizações

| Artefato | Conteúdo |
| :--- | :--- |
| [**`assets/singularity_hero_v2.jpg`**](../assets/singularity_hero_v2.jpg) | Capa principal do projeto (fluxo de entrada bruto → feixe AST e nós de memória). |
| [**`assets/neural_council_v2.jpg`**](../assets/neural_council_v2.jpg) | Ilustração do Conselho Neural (5 agentes ao redor da árvore Merkle + Experience Library). |
| [**`assets/solution_architecture.svg`**](../assets/solution_architecture.svg) | Arquitetura Hexagonal End-to-End (16 Tools MCP, A2A, PreToolUse `SurfaceSpec`, SQLite WAL/FTS5). |
| [**`assets/call_journey_pipeline.svg`**](../assets/call_journey_pipeline.svg) | Jornada de uma chamada em 5 estágios com Experience Library e Propose–Probe–Compose (`k=2`). |
| [**`assets/cognitive_pipeline_sequence.svg`**](../assets/cognitive_pipeline_sequence.svg) | Diagrama de sequência do Conselho Neural com Probe AST/SMT e `SurfaceSpec`. |
| [**`assets/harness2_contrastive_loop.svg`**](../assets/harness2_contrastive_loop.svg) | Fluxo detalhado do loop contrastivo Tier 0 + Experience Reflector (`hermes3:3b`). |
| [**`assets/agentic_layers.svg`**](../assets/agentic_layers.svg) | As 6 camadas da arquitetura agêntica (Orquestração → Hardware Metal). |
| [**`assets/vram_footprint.svg`**](../assets/vram_footprint.svg) | Pegada de memória unificada no Apple Silicon M4 (16 GB RAM · 8.5 GB teto VRAM). |
| [**`docs/anatomy/singularity_centrifuge.html`**](anatomy/singularity_centrifuge.html) | Visualização interativa da centrífuga de tokens. |
