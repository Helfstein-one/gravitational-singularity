# 🏗️ Estrutura do Código & Mapeamento Hexagonal

> ⬅️ [Arquitetura](architecture.md) | 🗺️ [Índice da Jornada](README.md) | ➡️ [Abstrações](abstractions.md)

> **Guia Arquitetural de Diretórios:** Mapeamento completo dos módulos, contratos e responsabilidades segundo os princípios de Clean Architecture e Ports & Adapters (Hexagonal Core).

---

## 🏛️ Árvore de Diretórios Sanitizada

```
.
├── assets/                          # Diagramas vetoriais SVG e arte do projeto
│   ├── agentic_layers.svg           # Mapa das 6 camadas de ação agêntica
│   ├── call_journey_pipeline.svg    # Pipeline visual de 5 estágios da chamada
│   ├── cognitive_pipeline_sequence.svg # Diagrama de sequência do Conselho Neural
│   ├── harness2_contrastive_loop.svg # Fluxo Propose-Probe-Compose & Experience Library
│   ├── harness2_recursive_singularity.jpg # Arte conceitual Recursive Harnessing
│   ├── solution_architecture.svg    # Arquitetura hexagonal de ponta a ponta
│   └── vram_footprint.svg           # Gráfico vetorial de pegada de VRAM no M4
├── docs/                            # Documentação Técnica Especializada (Jornada 8 Níveis)
│   ├── README.md                    # Índice central da jornada de leitura
│   ├── anatomy/                     # Anatomia física e especificação da centrífuga
│   ├── architecture.md              # Dissecação técnica de Ports & Adapters e SOLID
│   ├── architecture_patterns.md     # Padrões de mercado (FrugalGPT, RouteLLM, BNF)
│   ├── benchmarks.md                # Resultados empíricos e latências medidas
│   ├── codebase_structure.md        # Este guia estrutural de arquivos
│   ├── concepts.md                  # As 5 analogias práticas e análise de custos
│   ├── models.md                    # Dicionário dos modelos e performance Metal
│   ├── portability_matrix.md        # Matriz de compatibilidade multi-plataforma
│   ├── productization_and_holistic_guide.md # Roadmap de produto, OTel e MCP
│   └── vision_quest.md              # Conselho Neural e protocolo BDI
├── src/                             # NÚCLEO HEXAGONAL (Zero Dependências Externas)
│   ├── domain/                      # Entidades e Regras de Negócio Puras
│   │   ├── entities.py              # SessionState, CodeChunk, StorytellingMetrics
│   │   ├── exceptions.py            # SyntaxValidationError, PatchApplicationError
│   │   └── value_objects.py         # TokenCount, DiffPatch, ExperienceEntry, HarnessSurfaceSpec
│   ├── ports/                       # Interfaces e Contratos Abstratos Estritos
│   │   ├── inbound/                 # Driving Ports (Casos de uso e orquestradores)
│   │   │   ├── adversarial_reflector_port.py # IAdversarialReflector (reflect & contrastive_probe)
│   │   │   ├── agent_governor_port.py   # IAgentGovernor (Teto 8.5GB VRAM)
│   │   │   ├── hybrid_routing_port.py   # IHybridRoutingEngine (Confiança/Entropia)
│   │   │   ├── hybrid_search_port.py    # IHybridSearchEngine (Fusão RRF)
│   │   │   ├── repo_map_port.py         # IRepoMapEngine (Personalized PageRank)
│   │   │   └── guardrail_port.py        # IGuardrail (Validação in-memory)
│   │   └── outbound/                # Driven Ports (Acesso a infraestrutura e hardware)
│   │       ├── experience_library_port.py # IExperienceLibrary (cue, lesson, evidence)
│   │       ├── llm_client_port.py       # ILLMClient
│   │       ├── ast_parser_port.py       # IAstParser
│   │       └── vector_store_port.py     # IVectorStore
│   ├── application/                 # Casos de Uso e Orquestradores
│   │   ├── adversarial_reflector.py     # Skeptic/Builder + Contrastive Propose-Probe-Compose
│   │   ├── experience_reflector.py      # Destilação (cue, lesson, evidence) via hermes3:3b
│   │   ├── dynamic_agent_governor.py    # Governança de VRAM e time-slicing
│   │   ├── hybrid_routing_engine.py     # Classificador de tarefas e roteamento
│   │   ├── hybrid_search_rrf.py         # RRF entre vetores BLAS e SQLite FTS5
│   │   ├── repo_map_pagerank_engine.py  # Grafo de contexto do repositório (<800 tok)
│   │   ├── swarm_orchestrator.py        # Orquestrador do enxame de agentes locais
│   │   ├── token_savings_estimator.py   # Calculadora de tokens poupados em tempo real
│   │   ├── guardrail_interceptor.py     # Interceptação em RAM (<0.26ms)
│   │   ├── code_skeletonizer.py         # Poda sintática AST (>68% economia)
│   │   └── ast_merkle_engine.py         # Decomposição Merkle Tree (>91% diff)
│   └── adapters/                    # Implementações Técnicas Concretas
│       ├── inbound/                 # Adaptadores de Entrada
│       │   ├── mcp_adapter.py           # Servidor MCP Stdio JSON-RPC (16 tools)
│       │   ├── a2a_adapter.py           # Servidor A2A HTTP + JSON-RPC (:8766)
│       │   ├── doctor_cli.py            # CLI `singularity doctor` e `singularity mcp`
│       │   ├── cli_adapters.py          # Entrypoints de linha de comando
│       │   └── hook_adapter.py          # Interceptador pré-ferramenta + SurfaceSpec
│       └── outbound/                # Adaptadores de Saída
│           ├── accelerate_vector_adapter.py # Apple Accelerate BLAS nativo
│           ├── grammar_decoding_adapter.py  # Decodificação restrita BNF
│           ├── opentelemetry_exporter.py    # Exportador OTel ResourceSpans
│           ├── ollama_adapter.py            # Conexão com Ollama Local Metal
│           ├── sqlite_epistemic_cache_adapter.py # SQLite WAL L2 Cache + Merkle
│           └── sqlite_experience_library_adapter.py # Experience Library (WAL + FTS5)
├── scripts/                         # Fachadas e Automações
│   ├── hook_pre_tool.py             # Gancho de interceptação em runtime
│   ├── benchmark_live_ollama.py     # Medição real de latência e tokens/s
│   └── reachability.py              # Gate de arquitetura
└── tests/                           # Suíte de Testes Automatizados (194 testes)
    ├── conftest.py                  # Fixtures e setup do ambiente
    ├── benchmark_skills.py          # Asserções quantitativas de tokens
    ├── test_harness2_patterns.py    # Testes Experience Library, SurfaceSpec, Contrastive & MCP
    └── unit/                        # Testes unitários isolados em memória
        ├── domain/                  # Testes de invariantes de domínio
        ├── application/             # Testes de casos de uso e enxame
        └── frontier/                # Testes de aceleração de hardware e IPC
```
