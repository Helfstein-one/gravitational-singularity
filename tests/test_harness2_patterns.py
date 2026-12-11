"""Unit tests for Harness2-inspired patterns in Gravitational Singularity."""

from __future__ import annotations
import json
from dataclasses import dataclass

from src.adapters.outbound.python_ast_adapter import MultiLanguageAstAdapter
from src.adapters.outbound.sqlite_experience_library_adapter import SqliteExperienceLibraryAdapter
from src.application.adversarial_reflector import AdversarialReflector
from src.application.experience_reflector import ExperienceReflector
from src.application.guardrail_interceptor import GuardrailInterceptor
from src.domain.value_objects import ExperienceEntry, HarnessSurfaceSpec


class _FakeLLM:
    def __init__(self, responses: list[str]) -> None:
        self._responses = list(responses)
        self.prompts: list[str] = []

    def generate(self, prompt: str, model: str = "", **kwargs) -> str:
        self.prompts.append(prompt)
        return self._responses.pop(0) if self._responses else ""


@dataclass
class _FakeFS:
    files: dict[str, str]

    def exists(self, path: str) -> bool:
        return path in self.files

    def read_text(self, path: str) -> str:
        return self.files[path]


def test_experience_library_record_and_query(tmp_path) -> None:
    db_file = str(tmp_path / "exp.db")
    lib = SqliteExperienceLibraryAdapter(db_path=db_file)

    lib.record(
        ExperienceEntry(
            domain="python/ast",
            cue="bare except blocks swallow KeyboardInterrupt",
            lesson="Always catch Exception instead of bare except.",
            evidence="pytest test_ast_guard passed",
        )
    )
    lib.record(
        ExperienceEntry(
            domain="python/ast",
            cue="mutable default list argument",
            lesson="Use None default and initialize inside __init__.",
            evidence="ruff check passed",
        )
    )

    assert lib.count_by_domain("python/ast") == 2
    hits = lib.query_by_domain("python/ast", cue_query="bare except KeyboardInterrupt", limit=2)
    assert len(hits) >= 1
    assert "Exception" in hits[0].lesson


def test_surface_spec_guardrail_blocks_rewrite_and_token_bloat() -> None:
    fs = _FakeFS(files={"AGENTS.md": "# Rules\nShort", "skills/foo/SKILL.md": "# Skill"})
    interceptor = GuardrailInterceptor(
        parser=MultiLanguageAstAdapter(),
        file_system=fs,
        surface_spec=HarnessSurfaceSpec(always_on_max_tokens=10, require_surgical_patch=True),
    )

    # 1. Full rewrite of existing AGENTS.md must be denied
    deny_rewrite = interceptor.evaluate(
        "write_to_file",
        {"TargetFile": "AGENTS.md", "CodeContent": "# New"},
    )
    assert deny_rewrite["decision"] == "deny"
    assert "omitted-is-inherited" in deny_rewrite["reason"]

    # 2. Surgical edit exceeding token cap must be denied
    deny_cap = interceptor.evaluate(
        "replace_file_content",
        {
            "TargetFile": "AGENTS.md",
            "TargetContent": "Short",
            "ReplacementContent": "x" * 200,
        },
    )
    assert deny_cap["decision"] == "deny"
    assert "token cap" in deny_cap["reason"]

    # 3. Surgical edit within cap must be allowed
    allow_ok = interceptor.evaluate(
        "replace_file_content",
        {
            "TargetFile": "AGENTS.md",
            "TargetContent": "Short",
            "ReplacementContent": "Concise",
        },
    )
    assert allow_ok["decision"] == "allow"


def test_contrastive_probe_and_compose_and_reflector(tmp_path) -> None:
    lib = SqliteExperienceLibraryAdapter(db_path=str(tmp_path / "exp2.db"))
    lib.record(
        ExperienceEntry(
            domain="python",
            cue="division by zero",
            lesson="Guard denominator == 0 before dividing.",
            evidence="unit test",
        )
    )

    cand1 = "```python\ndef safe_div(a, b):\n    return a / b\n```"
    cand2 = "```python\ndef safe_div(a, b):\n    return 0 if b == 0 else a / b\n```"
    judge_json = json.dumps({"winner": 2, "reason": "guards b == 0"})
    reflect_json = json.dumps({"cue": "zero denominator", "lesson": "Return 0 when b == 0."})

    llm = _FakeLLM([cand1, cand2, judge_json, reflect_json])
    reflector = AdversarialReflector(
        llm_client=llm,
        ast_parser=MultiLanguageAstAdapter(),
        experience_library=lib,
    )

    res = reflector.contrastive_probe_and_compose(
        task_instruction="Fix division by zero in safe_div",
        initial_code="def safe_div(a, b):\n    return a / b",
        domain="python",
        k=2,
    )
    assert res.syntax_valid is True
    assert res.was_refined is True
    assert "b == 0" in res.final_code
    assert "Prior Domain Lessons:" in llm.prompts[0]

    exp_reflector = ExperienceReflector(llm_client=llm, library=lib)
    recorded = exp_reflector.reflect_and_record(
        domain="python",
        task_instruction="Fix division by zero",
        initial_code=res.original_code,
        final_code=res.final_code,
        evidence="contrastive probe passed",
    )
    assert recorded is not None
    assert lib.count_by_domain("python") == 2


def test_mcp_local_contrastive_refine_tool(tmp_path) -> None:
    from src.adapters.inbound.mcp_adapter import McpServer

    server = McpServer()
    lib = SqliteExperienceLibraryAdapter(db_path=str(tmp_path / "mcp_exp.db"))
    cand1 = "```python\ndef add(a, b):\n    return a + b\n```"
    cand2 = "```python\ndef add(a: int, b: int) -> int:\n    return a + b\n```"
    judge_json = json.dumps({"winner": 2, "reason": "typed"})
    reflect_json = json.dumps({"cue": "missing type hints", "lesson": "Add return and arg types."})
    fake_llm = _FakeLLM([cand1, cand2, judge_json, reflect_json])

    server.experience_library = lib
    server.reflector = AdversarialReflector(
        llm_client=fake_llm,
        ast_parser=MultiLanguageAstAdapter(),
        experience_library=lib,
    )
    server.experience_reflector = ExperienceReflector(llm_client=fake_llm, library=lib)

    resp = server.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 99,
            "method": "tools/call",
            "params": {
                "name": "local_contrastive_refine",
                "arguments": {
                    "code": "def add(a, b):\n    return a + b",
                    "task_instruction": "Add type hints",
                    "domain": "python",
                    "k": 2,
                },
            },
        }
    )
    assert resp is not None
    data = json.loads(resp["result"]["content"][0]["text"])
    assert data["was_refined"] is True
    assert data["syntax_valid"] is True
    assert data["recorded_cue"] == "missing type hints"
    assert lib.count_by_domain("python") == 1
