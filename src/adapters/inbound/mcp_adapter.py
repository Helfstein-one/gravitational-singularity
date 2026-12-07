"""
Inbound Adapter: Stdio JSON-RPC MCP Server (local-llm-mcp).
Exposes local Ollama models and SpeculativeDrafter to Antigravity and external MCP clients.
"""

from __future__ import annotations
import json
import os
import sys
from typing import Any
from src.adapters.outbound.ollama_adapter import OllamaClientAdapter
from src.adapters.outbound.mlx_adapter import MlxClientAdapter
from src.adapters.outbound.python_ast_adapter import MultiLanguageAstAdapter
from src.adapters.outbound.file_system_adapter import LocalFileSystemAdapter
from src.adapters.outbound.file_cache_adapter import JsonFileCacheAdapter
from src.application.speculative_drafter import SpeculativeDrafter
from src.application.semantic_retriever import SemanticRetriever
from src.application.unified_execution_pipeline import UnifiedExecutionPipeline
from src.application.adversarial_reflector import AdversarialReflector
from src.application.code_skeletonizer import CodeSkeletonizer
from src.application.hybrid_routing_engine import HybridRoutingEngine
from src.application.dynamic_agent_governor import DynamicAgentGovernor
from src.application.ste100_prompt_refiner import Ste100PromptRefiner
from src.application.math_tir_solver import MathTirSolver
from src.application.security_guardian_agent import SecurityGuardianAgent
from src.application.test_and_sql_agents import SqlDataAgent, TestWriterAgent
from src.application.semantic_prompt_cache import SemanticPromptCache
from src.application.hybrid_search_rrf import HybridSearchRRFEngine
from src.domain.paths import get_singularity_path

MODEL_MAP = {
    "reasoning": "deepseek-r1:1.5b",
    "reasoning_7b": "deepseek-r1:7b",
    "logic": "phi4-mini:3.8b",
    "coding": "qwen2.5-coder:3b",
    "coding_7b": "qwen2.5-coder:7b",
    "coding_8b": "qwen3:8b",
    "agentic": "hermes3:3b",
    "guard": "llama-guard3:1b",
    "micro": "smollm2:1.7b",
}

TOOLS = [
    {
        "name": "query_local_llm",
        "description": "Execute local LLM inference via Ollama (zero-token cloud cost, ultra-low latency on Mac Apple Silicon).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "The prompt to send to the local LLM"},
                "model": {"type": "string", "description": "Model tag (e.g., deepseek-r1:1.5b, qwen2.5-coder:3b, hermes3:3b)", "default": "deepseek-r1:1.5b"},
                "system": {"type": "string", "description": "Optional system prompt", "default": ""}
            },
            "required": ["prompt"]
        }
    },
    {
        "name": "local_extract_json",
        "description": "Extract structured JSON, schema, or regex patterns using local deepseek-r1:1.5b reasoning without cloud token spend.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Source text to extract information from"},
                "schema_description": {"type": "string", "description": "Description of the desired JSON schema"}
            },
            "required": ["text", "schema_description"]
        }
    },
    {
        "name": "local_format_code",
        "description": "Format, generate simple boilerplate, or perform simple lint/refactor on code snippets using local coding model.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Source code snippet"},
                "instruction": {"type": "string", "description": "Formatting or lint instruction"}
            },
            "required": ["code", "instruction"]
        }
    },
    {
        "name": "local_semantic_search",
        "description": "Performs local AST-aware semantic code search across the codebase using Ollama nomic-embed-text embeddings.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Natural language or code query to find"},
                "dir_path": {"type": "string", "description": "Directory to search", "default": "."},
                "top_k": {"type": "integer", "description": "Number of top results to return", "default": 4}
            },
            "required": ["query"]
        }
    },
    {
        "name": "local_draft_patch",
        "description": "Executes a surgical ponytail code patch locally using local qwen2.5-coder:7b with in-memory AST validation. Zero cloud token cost.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Path to the target file to modify"},
                "instruction": {"type": "string", "description": "Specific instruction of what to modify in the code"},
                "target_symbol": {"type": "string", "description": "Optional function or class name to focus on", "default": ""}
            },
            "required": ["file_path", "instruction"]
        }
    },
    {
        "name": "local_distill_session",
        "description": "Distills verbose session notes or conversation excerpts into concise verified facts and decisions (<500 tokens) using local hermes3:3b.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "content": {"type": "string", "description": "Raw session transcript or notes to distill"},
                "focus": {"type": "string", "description": "Optional focus area or objective", "default": ""}
            },
            "required": ["content"]
        }
    },
    {
        "name": "local_adversarial_review",
        "description": "Runs local Builder (qwen2.5-coder:7b) + Skeptic (deepseek-r1:1.5b) adversarial code audit and refinement with in-memory AST validation.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Initial source code to audit and refine"},
                "task_instruction": {"type": "string", "description": "What the code is supposed to do"},
                "language": {"type": "string", "description": "Programming language", "default": "python"}
            },
            "required": ["code", "task_instruction"]
        }
    },
    {
        "name": "compress_ast",
        "description": "Prunes implementation bodies preserving signatures and types (>68% token reduction) in RAM.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Source code to compress"},
                "language": {"type": "string", "description": "Programming language", "default": "python"}
            },
            "required": ["code"]
        }
    },
    {
        "name": "route_task",
        "description": "Evaluates task complexity and selects optimal execution tier (Tier 0 local vs Cloud Pro).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Task prompt to classify"},
                "context": {"type": "string", "description": "Optional code context", "default": ""}
            },
            "required": ["prompt"]
        }
    },
    {
        "name": "get_vram_status",
        "description": "Reports DynamicAgentGovernor VRAM budget cap (8.5 GB), allocated GB, and active local models.",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "refine_prompt_ste100",
        "description": "Refines verbose prompts into ASD-STE100 Simplified Technical English (<=20 words/sentence, active voice, zero hedging) using System-0 linter + smollm2:1.7b.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Prompt text to lint and refine"},
                "use_llm": {"type": "boolean", "description": "Use local smollm2:1.7b when lint finds violations", "default": True}
            },
            "required": ["prompt"]
        }
    },
    {
        "name": "local_math_solve",
        "description": "Solves arithmetic and math word problems with 0% calculation hallucination via System-0 AST evaluator + Tier-0 TIR translation.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Math expression or natural-language math problem"}
            },
            "required": ["query"]
        }
    },
    {
        "name": "local_security_audit",
        "description": "Audits code or prompts for hardcoded secrets, PII, and prompt injection using System-0 regex + llama-guard3:1b.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Prompt or code text to audit"},
                "use_llm": {"type": "boolean", "description": "Run llama-guard3:1b when regex passes", "default": True}
            },
            "required": ["text"]
        }
    },
    {
        "name": "local_generate_tests",
        "description": "Generates pytest unit tests for Python code locally using qwen2.5-coder:3b with AST syntax validation.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "source_code": {"type": "string", "description": "Python source code to test"},
                "focus": {"type": "string", "description": "Optional focus or edge cases", "default": ""}
            },
            "required": ["source_code"]
        }
    },
    {
        "name": "local_sql_query",
        "description": "Synthesizes a read-only SQLite SELECT query from schema DDL using qwen2.5-coder:3b and optionally runs it.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {"type": "string", "description": "Natural-language data question"},
                "schema_ddl": {"type": "string", "description": "SQLite CREATE TABLE DDL"},
                "db_path": {"type": "string", "description": "Optional path to SQLite DB (read-only)", "default": ""}
            },
            "required": ["question", "schema_ddl"]
        }
    }
]


class McpServer:
    """Handles Stdio JSON-RPC 2.0 messages for MCP protocol."""

    def __init__(self):
        ollama = OllamaClientAdapter()
        self.llm = MlxClientAdapter(fallback_client=ollama) if os.environ.get("SINGULARITY_BACKEND") == "mlx" else ollama
        self._ollama = ollama
        self.parser = MultiLanguageAstAdapter()
        self.fs = LocalFileSystemAdapter()
        self.cache = JsonFileCacheAdapter()
        self.drafter = SpeculativeDrafter(self.llm, self.parser, self.fs)
        self.retriever = SemanticRetriever(self.parser, self.llm, self.cache, self.fs)
        self.pipeline = UnifiedExecutionPipeline(self.llm, self.parser, self.fs, drafter=self.drafter)
        self.reflector = AdversarialReflector(self.llm, self.parser)
        self.skeletonizer = CodeSkeletonizer(self.parser)
        self.router = HybridRoutingEngine()
        self.governor = DynamicAgentGovernor(vram_budget_cap_gb=8.5)
        self.ste100 = Ste100PromptRefiner(llm_client=self.llm)
        self.math_solver = MathTirSolver(llm_client=self.llm)
        self.security_guardian = SecurityGuardianAgent(llm_client=self.llm)
        self.test_writer = TestWriterAgent(llm_client=self.llm, ast_parser=self.parser)
        self.sql_agent = SqlDataAgent(llm_client=self.llm)
        self.prompt_cache = SemanticPromptCache()
        self.rrf = HybridSearchRRFEngine()

    def handle_request(self, req: dict[str, Any]) -> dict[str, Any] | None:
        method = req.get("method")
        req_id = req.get("id")

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "local-llm-mcp", "version": "2.0.0"}
                }
            }

        if method == "notifications/initialized":
            return None

        if method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

        if method == "tools/call":
            params = req.get("params", {})
            name = params.get("name")
            args = params.get("arguments", {})

            if name == "query_local_llm":
                prompt = args.get("prompt", "")
                model = args.get("model", MODEL_MAP["reasoning"])
                system = args.get("system", "")
                cache_key = f"{model}::{system}::{prompt}"
                hit = self.prompt_cache.lookup(cache_key)
                if hit.is_hit and "output" in hit.template_patch:
                    return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": hit.template_patch["output"]}]}}
                output = self.llm.generate(prompt=prompt, model=model, system_prompt=system)
                self.prompt_cache.store(cache_key, {"output": output}, tokens_saved=max(1, len(output) // 4))
                self._record_local_usage(model=model, tokens=max(1, (len(prompt) + len(output)) // 4))
                return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": output}]}}

            if name == "local_extract_json":
                text = args.get("text", "")
                schema = args.get("schema_description", "")
                prompt = f"Extract structured JSON from text:\nSpec: {schema}\n\nText:\n{text}\n\nOutput pure JSON."
                model = MODEL_MAP["reasoning"]
                output = self.llm.generate(prompt=prompt, model=model, response_format="json")
                self._record_local_usage(model=model, tokens=max(1, (len(prompt) + len(output)) // 4))
                return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": output}]}}

            if name == "local_format_code":
                code = args.get("code", "")
                instruction = args.get("instruction", "")
                prompt = f"Instruction: {instruction}\n\nCode:\n{code}"
                model = MODEL_MAP["coding"]
                output = self.llm.generate(prompt=prompt, model=model)
                self._record_local_usage(model=model, tokens=max(1, (len(prompt) + len(output)) // 4))
                return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": output}]}}

            if name == "local_semantic_search":
                query = args.get("query", "")
                dir_path = args.get("dir_path", ".")
                top_k = args.get("top_k", 4)
                chunks = self.retriever.index_directory(dir_path)
                vec_results = self.retriever.search(query, chunks, top_k=max(top_k * 2, 8))
                chunk_map = {}
                vec_ids = []
                for idx_c, (c, _) in enumerate(vec_results):
                    cid = f"{c.file_path}:{c.start_line}-{c.end_line}:{c.name}"
                    chunk_map[cid] = c
                    vec_ids.append(cid)
                    self.rrf.index_document(cid, f"{c.name}\n{c.code}")
                lex_ids = [doc_id for doc_id, _ in self.rrf._lexical_search(query)]
                fused = self.rrf.fuse_rankings(vec_ids, lex_ids, top_k=top_k)
                lines = [f"Found {len(fused)} relevant code blocks (Hybrid RRF) for: '{query}':"]
                for i, r in enumerate(fused, 1):
                    c = chunk_map.get(r.document_id)
                    if not c:
                        continue
                    lines.append(f"\n[{i}] {c.file_path} (Lines {c.start_line}-{c.end_line}) | Type: {c.node_type} {c.name} | RRF: {r.rrf_score:.4f}")
                    lines.append(f"```\n{c.code[:400]}...\n```")
                text_out = "\n".join(lines)
                self._record_local_usage(model="nomic-embed-text:latest", tokens=max(1, len(query) // 4 + len(fused) * 64))
                return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": text_out}]}}

            if name == "local_distill_session":
                content = args.get("content", "")
                focus = args.get("focus", "")
                focus_line = f"Focus: {focus}\n" if focus else ""
                prompt = (
                    f"{focus_line}Distill the following session content into concise bullet points (<500 tokens) "
                    "covering: Objective, Verified Facts, Decisions, and Next Steps.\n\n"
                    f"Content:\n{content}"
                )
                model = MODEL_MAP["agentic"]
                output = self.llm.generate(
                    prompt=prompt,
                    model=model,
                    system_prompt="You are a concise epistemic session distiller. Output only verified facts and decisions.",
                )
                self._record_local_usage(model=model, tokens=max(1, (len(prompt) + len(output)) // 4))
                return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": output}]}}

            if name == "local_adversarial_review":
                code = args.get("code", "")
                task_instruction = args.get("task_instruction", "")
                language = args.get("language", "python")
                res = self.reflector.reflect_and_refine(
                    task_instruction=task_instruction,
                    initial_code=code,
                    language=language,
                )
                self._record_local_usage(
                    model=self.reflector.skeptic_model,
                    tokens=max(1, len(code) // 4),
                    was_success=res.syntax_valid,
                )
                if res.was_refined:
                    self._record_local_usage(
                        model=self.reflector.builder_model,
                        tokens=max(1, len(res.final_code) // 4),
                        was_success=res.syntax_valid,
                    )
                payload = {
                    "was_refined": res.was_refined,
                    "syntax_valid": res.syntax_valid,
                    "latency_ms": res.latency_ms,
                    "critique": {
                        "has_flaws": res.critique.has_flaws,
                        "flaw_category": res.critique.flaw_category,
                        "critique_details": res.critique.critique_details,
                    },
                    "final_code": res.final_code,
                }
                return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}]}}

            if name == "compress_ast":
                code = args.get("code", "")
                language = args.get("language", "python")
                pruned, reduction = self.skeletonizer.skeletonize(code, language=language)
                payload = {
                    "compressed_code": pruned,
                    "reduction_pct": reduction,
                }
                return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}]}}

            if name == "route_task":
                prompt = args.get("prompt", "")
                context = args.get("context", "")
                decision = self.router.route_task(prompt, code_context=context)
                payload = {
                    "tier": decision.tier.value,
                    "confidence": decision.confidence,
                    "target_model": decision.target_model,
                    "reason": decision.reason,
                }
                return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}]}}

            if name == "get_vram_status":
                self.governor.sync_from_resident_vram(self._ollama.get_resident_vram())
                status = self.governor.get_vram_status()
                status["active_models"] = self.governor.get_active_models()
                return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(status, indent=2)}]}}

            if name == "refine_prompt_ste100":
                prompt = args.get("prompt", "")
                use_llm = bool(args.get("use_llm", True))
                res = self.ste100.refine_prompt(prompt, use_llm=use_llm)
                if res.used_local_llm:
                    self._record_local_usage(
                        model=res.model_used,
                        tokens=max(1, (len(prompt) + len(res.refined_prompt)) // 4),
                        was_success=res.lint_after.is_compliant,
                    )
                payload = {
                    "refined_prompt": res.refined_prompt,
                    "reduction_pct": res.reduction_pct,
                    "used_local_llm": res.used_local_llm,
                    "model_used": res.model_used,
                    "compliance_before": res.lint_before.compliance_score,
                    "compliance_after": res.lint_after.compliance_score,
                }
                return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}]}}

            if name == "local_math_solve":
                query = args.get("query", "")
                res = self.math_solver.solve(query)
                if res.used_local_llm:
                    self._record_local_usage(
                        model=res.model_used,
                        tokens=max(1, (len(query) + len(res.expression)) // 4),
                        was_success=True,
                    )
                payload = {
                    "result": res.result,
                    "expression": res.expression,
                    "used_local_llm": res.used_local_llm,
                    "model_used": res.model_used,
                }
                return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}]}}

            if name == "local_security_audit":
                text = args.get("text", "")
                use_llm = bool(args.get("use_llm", True))
                res = self.security_guardian.audit(text, use_llm=use_llm)
                if res.used_local_llm:
                    self._record_local_usage(model=res.model_used, tokens=max(1, len(text) // 4), was_success=res.is_safe)
                payload = {
                    "is_safe": res.is_safe,
                    "findings": res.findings,
                    "llm_verdict": res.llm_verdict,
                    "used_local_llm": res.used_local_llm,
                    "model_used": res.model_used,
                }
                return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}]}}

            if name == "local_generate_tests":
                source_code = args.get("source_code", "")
                focus = args.get("focus", "")
                res = self.test_writer.generate_tests(source_code, focus=focus)
                self._record_local_usage(
                    model=res.model_used,
                    tokens=max(1, (len(source_code) + len(res.test_code)) // 4),
                    was_success=res.syntax_valid,
                )
                payload = {
                    "test_code": res.test_code,
                    "syntax_valid": res.syntax_valid,
                    "model_used": res.model_used,
                }
                return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}]}}

            if name == "local_sql_query":
                question = args.get("question", "")
                schema_ddl = args.get("schema_ddl", "")
                db_path = args.get("db_path", "") or None
                res = self.sql_agent.query(question=question, schema_ddl=schema_ddl, db_path=db_path)
                self._record_local_usage(
                    model=res.model_used,
                    tokens=max(1, (len(question) + len(schema_ddl) + len(res.sql)) // 4),
                    was_success=res.is_read_only and not res.error,
                )
                payload = {
                    "sql": res.sql,
                    "is_read_only": res.is_read_only,
                    "rows": res.rows,
                    "error": res.error,
                    "model_used": res.model_used,
                }
                return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}]}}

            if name == "local_draft_patch":
                file_path = args.get("file_path", "")
                instruction = args.get("instruction", "")
                target_symbol = args.get("target_symbol", "")
                auto_apply = args.get("auto_apply", True)

                report = self.pipeline.execute_patch_pipeline(
                    file_path=file_path,
                    instruction=instruction,
                    target_symbol=target_symbol,
                    auto_apply=auto_apply,
                )

                # Record local model usage & conversion telemetry
                self._record_local_usage(
                    model="qwen2.5-coder:7b",
                    tokens=3200 if report.get("status") == "success" else 500,
                    was_success=(report.get("status") == "success"),
                    attempts=report.get("attempts", 1)
                )

                return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(report, indent=2)}]}}

            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Tool {name} not found"}}

        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method {method} not found"}}

    def _record_local_usage(self, model: str, tokens: int, was_success: bool = True, attempts: int = 1) -> None:
        usage_file = get_singularity_path("local_models_usage.json")
        os.makedirs(os.path.dirname(usage_file), exist_ok=True)
        try:
            usage = {}
            if os.path.isfile(usage_file):
                with open(usage_file, "r", encoding="utf-8") as f:
                    usage = json.load(f)
            models = usage.setdefault("models", {})
            m_entry = models.setdefault(model, {
                "invocations": 0,
                "tokens": 0,
                "success_count": 0,
                "escalations": 0,
                "role": "Speculative Local Drafter"
            })
            m_entry["invocations"] += 1
            m_entry["tokens"] += tokens
            if was_success:
                m_entry["success_count"] = m_entry.get("success_count", 0) + 1
            else:
                m_entry["escalations"] = m_entry.get("escalations", 0) + 1
            usage["total_tokens"] = usage.get("total_tokens", 0) + tokens
            usage["total_invocations"] = usage.get("total_invocations", 0) + 1
            import time
            usage["last_updated"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            with open(usage_file, "w", encoding="utf-8") as f:
                json.dump(usage, f, indent=2)
        except Exception:
            pass

    def run_stdio(self) -> None:
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                req = json.loads(line)
                resp = self.handle_request(req)
                if resp is not None:
                    sys.stdout.write(json.dumps(resp) + "\n")
                    sys.stdout.flush()
            except Exception as e:
                err_resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {e}"}}
                sys.stdout.write(json.dumps(err_resp) + "\n")
                sys.stdout.flush()


def run_mcp_server() -> None:
    server = McpServer()
    server.run_stdio()


if __name__ == "__main__":
    run_mcp_server()
