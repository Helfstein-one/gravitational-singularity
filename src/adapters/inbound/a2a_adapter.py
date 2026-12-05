"""
Inbound Adapter: Google Agent2Agent (A2A) HTTP + JSON-RPC 2.0 Server.
Exposes /.well-known/agent.json and tasks/send, tasks/get, tasks/cancel
backed by SwarmOrchestrator, AdversarialReflector, and OllamaClientAdapter.
Zero external dependencies (Python standard library only).
"""

from __future__ import annotations
import json
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Optional
from src.adapters.outbound.ollama_adapter import OllamaClientAdapter
from src.adapters.outbound.python_ast_adapter import MultiLanguageAstAdapter
from src.application.adversarial_reflector import AdversarialReflector
from src.application.dynamic_agent_governor import DynamicAgentGovernor
from src.application.math_tir_solver import MathTirSolver
from src.application.security_guardian_agent import SecurityGuardianAgent
from src.application.ste100_prompt_refiner import Ste100PromptRefiner
from src.application.swarm_orchestrator import SwarmAgentTask, SwarmOrchestrator
from src.application.test_and_sql_agents import SqlDataAgent, TestWriterAgent


class A2AServerEngine:
    """Core A2A protocol handler (Agent Card + JSON-RPC 2.0 Task lifecycle)."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 8766,
        llm_client: Optional[OllamaClientAdapter] = None,
    ) -> None:
        self.host = host
        self.port = port
        self.llm = llm_client or OllamaClientAdapter()
        self.parser = MultiLanguageAstAdapter()
        self.governor = DynamicAgentGovernor(vram_budget_cap_gb=8.5)
        self.swarm = SwarmOrchestrator(governor=self.governor, llm_client=self.llm)
        self.reflector = AdversarialReflector(llm_client=self.llm, ast_parser=self.parser)
        self.ste100 = Ste100PromptRefiner(llm_client=self.llm)
        self.math_solver = MathTirSolver(llm_client=self.llm)
        self.security_guardian = SecurityGuardianAgent(llm_client=self.llm)
        self.test_writer = TestWriterAgent(llm_client=self.llm, ast_parser=self.parser)
        self.sql_agent = SqlDataAgent(llm_client=self.llm)
        self._tasks: Dict[str, Dict[str, Any]] = {}

    def get_agent_card(self) -> Dict[str, Any]:
        """Returns the A2A Agent Card served at /.well-known/agent.json."""
        return {
            "name": "Gravitational Singularity Neural Council",
            "description": "Local Tier-0 Multi-Agent Execution Engine for Apple Silicon (Builder, Skeptic, Scout, Distiller).",
            "url": f"http://{self.host}:{self.port}",
            "version": "1.0.0",
            "capabilities": {
                "streaming": False,
                "pushNotifications": False,
                "stateTransitionHistory": True,
            },
            "defaultInputModes": ["text"],
            "defaultOutputModes": ["text"],
            "skills": [
                {
                    "id": "builder",
                    "name": "Code Builder (qwen2.5-coder:7b)",
                    "description": "Synthesizes and refines surgical code patches locally.",
                    "tags": ["coding", "patch", "tier-0"],
                },
                {
                    "id": "skeptic",
                    "name": "Adversarial Skeptic (deepseek-r1:1.5b)",
                    "description": "Audits code for logic bugs, edge cases, and syntax invariants.",
                    "tags": ["audit", "reasoning", "ast"],
                },
                {
                    "id": "scout",
                    "name": "Semantic Scout (nomic-embed-text)",
                    "description": "Generates vector embeddings and locates relevant code context.",
                    "tags": ["rag", "embeddings"],
                },
                {
                    "id": "distiller",
                    "name": "Epistemic Distiller (hermes3:3b)",
                    "description": "Condenses verbose transcripts into verified facts (<500 tokens).",
                    "tags": ["memory", "distillation"],
                },
                {
                    "id": "ste100",
                    "name": "ASD-STE100 Prompt Refiner (smollm2:1.7b)",
                    "description": "Lints and rewrites verbose prompts into Simplified Technical English.",
                    "tags": ["ste100", "compression", "prompt-refinement"],
                },
                {
                    "id": "math",
                    "name": "Deterministic TIR Math Solver",
                    "description": "Solves math expressions and word problems via safe AST evaluation + TIR.",
                    "tags": ["math", "tir", "deterministic"],
                },
                {
                    "id": "security",
                    "name": "Security & PII Guardian (llama-guard3:1b)",
                    "description": "Audits code and prompts for secrets, PII, and prompt injection.",
                    "tags": ["security", "guardrail", "pii"],
                },
                {
                    "id": "tests",
                    "name": "Local Test-Writer (qwen2.5-coder:3b)",
                    "description": "Generates pytest unit tests with AST syntax validation.",
                    "tags": ["testing", "pytest"],
                },
                {
                    "id": "sql",
                    "name": "Read-Only SQL Data Agent (qwen2.5-coder:3b)",
                    "description": "Synthesizes read-only SQLite SELECT queries from DDL schemas.",
                    "tags": ["sql", "sqlite"],
                },
            ],
        }

    def _extract_prompt(self, params: Dict[str, Any]) -> str:
        msg = params.get("message", {})
        parts = msg.get("parts", [])
        texts = [p.get("text", "") for p in parts if isinstance(p, dict) and p.get("type") == "text"]
        if texts:
            return "\n".join(texts).strip()
        return str(params.get("prompt", "")).strip()

    def _handle_tasks_send(self, req_id: Any, params: Dict[str, Any]) -> Dict[str, Any]:
        task_id = str(params.get("id") or uuid.uuid4())
        prompt = self._extract_prompt(params)
        if not prompt:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "Invalid params: empty message text"},
            }

        metadata = params.get("metadata") or {}
        skill = str(metadata.get("skill", "builder")).lower()
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        task_record: Dict[str, Any] = {
            "id": task_id,
            "sessionId": params.get("sessionId"),
            "status": {"state": "working", "timestamp": now},
            "history": [
                {"state": "submitted", "timestamp": now},
                {"state": "working", "timestamp": now},
            ],
            "artifacts": [],
        }
        self._tasks[task_id] = task_record

        try:
            if skill == "security":
                res = self.security_guardian.audit(prompt, use_llm=bool(metadata.get("use_llm", True)))
                output_text = json.dumps({"is_safe": res.is_safe, "findings": res.findings, "verdict": res.llm_verdict})
                meta = {"model_used": res.model_used, "used_local_llm": res.used_local_llm}
            elif skill == "tests":
                res = self.test_writer.generate_tests(str(metadata.get("code") or prompt), focus=str(metadata.get("focus", "")))
                output_text = res.test_code
                meta = {"syntax_valid": res.syntax_valid, "model_used": res.model_used}
            elif skill == "sql":
                res = self.sql_agent.query(prompt, schema_ddl=str(metadata.get("schema_ddl", "")), db_path=metadata.get("db_path"))
                output_text = res.sql
                meta = {"is_read_only": res.is_read_only, "rows": res.rows, "error": res.error}
            elif skill == "math":
                res = self.math_solver.solve(prompt)
                output_text = str(res.result)
                meta = {
                    "expression": res.expression,
                    "used_local_llm": res.used_local_llm,
                    "model_used": res.model_used,
                }
            elif skill == "ste100":
                res = self.ste100.refine_prompt(prompt, use_llm=bool(metadata.get("use_llm", True)))
                output_text = res.refined_prompt
                meta = {
                    "reduction_pct": res.reduction_pct,
                    "used_local_llm": res.used_local_llm,
                    "compliance_after": res.lint_after.compliance_score,
                }
            elif skill == "adversarial" and metadata.get("code"):
                res = self.reflector.reflect_and_refine(
                    task_instruction=self.ste100.prune_filler(prompt),
                    initial_code=str(metadata["code"]),
                    language=str(metadata.get("language", "python")),
                )
                output_text = res.final_code
                meta = {"was_refined": res.was_refined, "syntax_valid": res.syntax_valid, "latency_ms": res.latency_ms}
            else:
                role = skill if skill in self.swarm.ROLE_MODEL_MAPPING else "builder"
                swarm_res = self.swarm.execute_swarm_task(
                    SwarmAgentTask(
                        task_id=task_id,
                        role=role,
                        instruction=self.ste100.prune_filler(prompt),
                        target_file=metadata.get("target_file"),
                        context=str(metadata.get("context", "")),
                    )
                )
                if swarm_res.status != "SUCCESS":
                    raise RuntimeError(str(swarm_res.output))
                output_text = str(swarm_res.output)
                meta = {"role": swarm_res.role, "vram_used_gb": swarm_res.vram_used_gb}

            done_ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            task_record["status"] = {"state": "completed", "timestamp": done_ts}
            task_record["history"].append({"state": "completed", "timestamp": done_ts})
            task_record["artifacts"] = [
                {
                    "name": f"{skill}_result",
                    "parts": [{"type": "text", "text": output_text}],
                    "metadata": meta,
                }
            ]
        except Exception as exc:
            fail_ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            task_record["status"] = {
                "state": "failed",
                "timestamp": fail_ts,
                "message": {"role": "agent", "parts": [{"type": "text", "text": str(exc)}]},
            }
            task_record["history"].append({"state": "failed", "timestamp": fail_ts})

        return {"jsonrpc": "2.0", "id": req_id, "result": task_record}

    def handle_json_rpc(self, req: Dict[str, Any]) -> Dict[str, Any]:
        """Dispatches A2A JSON-RPC 2.0 requests (tasks/send, tasks/get, tasks/cancel)."""
        req_id = req.get("id")
        method = req.get("method", "")
        params = req.get("params") or {}

        if method == "tasks/send":
            return self._handle_tasks_send(req_id, params)

        if method == "tasks/get":
            task_id = str(params.get("id", ""))
            task = self._tasks.get(task_id)
            if not task:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32001, "message": f"Task not found: {task_id}"}}
            return {"jsonrpc": "2.0", "id": req_id, "result": task}

        if method == "tasks/cancel":
            task_id = str(params.get("id", ""))
            task = self._tasks.get(task_id)
            if not task:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32001, "message": f"Task not found: {task_id}"}}
            cancel_ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            task["status"] = {"state": "canceled", "timestamp": cancel_ts}
            task["history"].append({"state": "canceled", "timestamp": cancel_ts})
            return {"jsonrpc": "2.0", "id": req_id, "result": task}

        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def create_a2a_server(host: str = "127.0.0.1", port: int = 8766, engine: Optional[A2AServerEngine] = None) -> ThreadingHTTPServer:
    """Creates a ThreadingHTTPServer exposing the A2A protocol endpoints."""
    a2a_engine = engine or A2AServerEngine(host=host, port=port)

    class A2ARequestHandler(BaseHTTPRequestHandler):
        def _send_json(self, status_code: int, payload: Dict[str, Any]) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path == "/.well-known/agent.json":
                self._send_json(200, a2a_engine.get_agent_card())
                return
            self._send_json(404, {"error": "Not found"})

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            try:
                req = json.loads(raw.decode("utf-8"))
            except Exception as exc:
                self._send_json(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}})
                return
            resp = a2a_engine.handle_json_rpc(req)
            self._send_json(200, resp)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    return ThreadingHTTPServer((host, port), A2ARequestHandler)


def run_a2a_server(host: str = "127.0.0.1", port: int = 8766) -> None:
    """Starts the blocking A2A HTTP server."""
    server = create_a2a_server(host=host, port=port)
    print(f"[*] Gravitational Singularity A2A Server listening on http://{host}:{port}")
    print(f"[*] Agent Card: http://{host}:{port}/.well-known/agent.json")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
