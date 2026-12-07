import json
import threading
import unittest
import urllib.request
from src.adapters.inbound.a2a_adapter import A2AServerEngine, create_a2a_server
from src.adapters.inbound.hook_adapter import _parse_hook_payload
from src.adapters.inbound.mcp_adapter import McpServer
from src.application.math_tir_solver import MathTirSolver
from src.application.security_guardian_agent import SecurityGuardianAgent
from src.application.ste100_prompt_refiner import Ste100PromptRefiner
from src.application.swarm_orchestrator import SwarmAgentTask, SwarmOrchestrator
from src.application.test_and_sql_agents import SqlDataAgent, TestWriterAgent
from src.adapters.outbound.python_ast_adapter import MultiLanguageAstAdapter
from src.adapters.outbound.mlx_adapter import MlxClientAdapter
from src.application.adversarial_reflector import AdversarialReflector
from src.application.dynamic_agent_governor import DynamicAgentGovernor


class _FakeLLM:
    def generate(self, prompt: str, model: str, system_prompt: str | None = None, **kwargs) -> str:
        return f"ok:{model}"

    def embed(self, text: str, model: str = "nomic-embed-text") -> list[float]:
        return [0.1, 0.2, 0.3]


class TestA2AAndImprovements(unittest.TestCase):
    def test_hook_payload_parser_handles_json_and_single_quotes(self):
        d1 = _parse_hook_payload('{"toolCall": {"name": "write_file", "args": {}}}')
        self.assertEqual(d1["toolCall"]["name"], "write_file")

        d2 = _parse_hook_payload("{'toolCall': {'name': 'edit_file', 'args': {}}}")
        self.assertEqual(d2["toolCall"]["name"], "edit_file")

    def test_swarm_live_llm_client_execution(self):
        swarm = SwarmOrchestrator(llm_client=_FakeLLM())
        tasks = [
            SwarmAgentTask("t1", "builder", "add docstring", "foo.py"),
            SwarmAgentTask("t2", "scout", "find foo", "foo.py"),
        ]
        results = swarm.execute_swarm(tasks)
        self.assertEqual(results[0].status, "SUCCESS")
        self.assertIn("ok:qwen2.5-coder:7b", results[0].output)
        self.assertIn("3 dims", results[1].output)

    def test_a2a_http_agent_card_and_task_lifecycle(self):
        engine = A2AServerEngine(llm_client=_FakeLLM())
        server = create_a2a_server(host="127.0.0.1", port=0, engine=engine)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/.well-known/agent.json", timeout=3) as resp:
                card = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(card["name"], "Gravitational Singularity Neural Council")
                self.assertGreaterEqual(len(card["skills"]), 4)

            send_req = json.dumps({
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tasks/send",
                "params": {
                    "id": "task-a2a-1",
                    "message": {"role": "user", "parts": [{"type": "text", "text": "write hello"}]},
                    "metadata": {"skill": "builder"},
                },
            }).encode("utf-8")
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/",
                data=send_req,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=3) as resp:
                rpc_resp = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(rpc_resp["result"]["status"]["state"], "completed")
                self.assertIn("ok:qwen2.5-coder:7b", rpc_resp["result"]["artifacts"][0]["parts"][0]["text"])

            get_req = json.dumps({
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tasks/get",
                "params": {"id": "task-a2a-1"},
            }).encode("utf-8")
            req2 = urllib.request.Request(
                f"http://127.0.0.1:{port}/",
                data=get_req,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req2, timeout=3) as resp:
                get_resp = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(get_resp["result"]["id"], "task-a2a-1")
        finally:
            server.shutdown()
            server.server_close()

    def test_mcp_unified_tools(self):
        srv = McpServer()
        tools = [t["name"] for t in srv.handle_request({"id": 1, "method": "tools/list"})["result"]["tools"]]
        for expected in ["compress_ast", "route_task", "get_vram_status", "local_distill_session", "local_adversarial_review"]:
            self.assertIn(expected, tools)

        r = srv.handle_request({
            "id": 2,
            "method": "tools/call",
            "params": {"name": "compress_ast", "arguments": {"code": "def f():\n    x = 1\n    return x"}},
        })
        data = json.loads(r["result"]["content"][0]["text"])
        self.assertIn("def f", data["compressed_code"])
        self.assertIn("refine_prompt_ste100", tools)

    def test_ste100_prompt_linter_and_refiner(self):
        refiner = Ste100PromptRefiner(llm_client=_FakeLLM())
        verbose = "Hello, please could you perhaps refactor auth.py because it might be broken when users are validated?"
        lint = refiner.lint(verbose)
        self.assertFalse(lint.is_compliant)
        self.assertGreater(len(lint.hedging_matches), 0)

        res = refiner.refine_prompt(verbose, use_llm=False)
        self.assertGreater(res.reduction_pct, 0.0)
        self.assertNotIn("please", res.refined_prompt.lower())

        res_llm = refiner.refine_prompt(verbose, use_llm=True)
        self.assertTrue(res_llm.used_local_llm)
        self.assertEqual(res_llm.refined_prompt, "ok:smollm2:1.7b")

    def test_math_tir_solver_deterministic_and_safe(self):
        solver = MathTirSolver()
        res = solver.solve("(1200 * 0.885) + sqrt(144)")
        self.assertFalse(res.used_local_llm)
        self.assertEqual(res.result, 1074)
        with self.assertRaises(ValueError):
            solver.evaluator.evaluate("__import__('os').system('ls')")

    def test_security_test_writer_and_sql_agents(self):
        guard = SecurityGuardianAgent(llm_client=_FakeLLM())
        res_bad = guard.audit("api_key = 'sk-1234567890abcdef'", use_llm=False)
        self.assertFalse(res_bad.is_safe)
        self.assertIn("generic_api_key", res_bad.findings)

        res_ok = guard.audit("def add(a, b): return a + b", use_llm=True)
        self.assertTrue(res_ok.is_safe)

        class _CodeLLM(_FakeLLM):
            def generate(self, prompt: str, model: str, system_prompt: str | None = None, **kwargs) -> str:
                if "SELECT" in prompt:
                    return "```sql\nSELECT count(*) FROM users;\n```"
                return "```python\ndef test_add():\n    assert 1 + 1 == 2\n```"

        tw = TestWriterAgent(_CodeLLM(), MultiLanguageAstAdapter())
        t_res = tw.generate_tests("def add(a, b): return a + b")
        self.assertTrue(t_res.syntax_valid)

        sql_ag = SqlDataAgent(_CodeLLM())
        s_res = sql_ag.query("Count users", "CREATE TABLE users (id INT);")
        self.assertTrue(s_res.is_read_only)
        self.assertIn("SELECT count(*)", s_res.sql)

    def test_smt_short_circuit_mlx_fallback_and_governor_sync(self):
        calls = []

        class _TrackingLLM(_FakeLLM):
            def generate(self, prompt: str, model: str, system_prompt: str | None = None, **kwargs) -> str:
                calls.append(model)
                return "```python\ndef safe_div(a):\n    return a / 1\n```"

        reflector = AdversarialReflector(_TrackingLLM(), MultiLanguageAstAdapter())
        res = reflector.reflect_and_refine("divide", "def bad(a):\n    return a / 0\n", "python")
        self.assertTrue(res.was_refined)
        self.assertEqual(res.critique.flaw_category, "smt_invariant_violation")
        self.assertEqual(calls, ["qwen2.5-coder:7b"])  # Skeptic skipped via SMT short-circuit

        mlx = MlxClientAdapter(fallback_client=_FakeLLM())
        self.assertEqual(mlx.generate("hi", "deepseek-r1:1.5b"), "ok:deepseek-r1:1.5b")

        gov = DynamicAgentGovernor(8.5)
        gov.sync_from_resident_vram({"qwen3:8b": 5.2, "nomic-embed-text:latest": 0.31})
        self.assertAlmostEqual(gov.current_vram_allocated_gb, 5.51, places=2)
