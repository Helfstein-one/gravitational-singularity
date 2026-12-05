"""
Application Layer: Local Test-Writer & Read-Only SQL Agents.
Reuses qwen2.5-coder:3b (1.9 GB) with AST syntax validation and stdlib sqlite3
for zero-cloud test generation and safe SQL query synthesis.
"""

from __future__ import annotations
import re
import sqlite3
from dataclasses import dataclass, field
from typing import Any, List, Optional, Tuple
from src.ports.outbound.ast_parser_port import IAstParser
from src.ports.outbound.llm_client_port import ILLMClient


@dataclass
class TestGenerationResult:
    """Generated unit test code and syntax validation status."""
    test_code: str
    syntax_valid: bool
    model_used: str


@dataclass
class SqlQueryResult:
    """Generated SQL query and optional execution preview."""
    sql: str
    is_read_only: bool
    rows: List[Tuple[Any, ...]] = field(default_factory=list)
    error: str = ""
    model_used: str = "qwen2.5-coder:3b"


class TestWriterAgent:
    """Generates pytest/unittest test cases locally with AST validation."""

    __test__ = False

    def __init__(
        self,
        llm_client: ILLMClient,
        ast_parser: IAstParser,
        coder_model: str = "qwen2.5-coder:3b",
    ) -> None:
        self.llm_client = llm_client
        self.ast_parser = ast_parser
        self.coder_model = coder_model

    def _extract_python(self, raw: str) -> str:
        m = re.search(r"```(?:python)?\n(.*?)```", raw, re.DOTALL | re.IGNORECASE)
        return m.group(1).strip() if m else raw.strip()

    def generate_tests(self, source_code: str, focus: str = "") -> TestGenerationResult:
        focus_line = f"\nFocus: {focus}" if focus else ""
        prompt = (
            f"Write concise pytest unit tests covering normal and edge cases for this Python code.{focus_line}\n"
            f"Code:\n{source_code}\n\n"
            "Output ONLY valid Python test code inside ```python ... ```."
        )
        raw = self.llm_client.generate(
            prompt=prompt,
            model=self.coder_model,
            system_prompt="You are a Python test engineer. Output only runnable pytest code.",
            temperature=0.0,
        )
        code = self._extract_python(raw)
        validation = self.ast_parser.validate_syntax(code, "python")
        return TestGenerationResult(
            test_code=code,
            syntax_valid=validation.is_valid,
            model_used=self.coder_model,
        )


class SqlDataAgent:
    """Translates natural language into read-only SQLite SQL and optionally executes it."""

    _WRITE_RE = re.compile(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|ATTACH|PRAGMA)\b", re.IGNORECASE)

    def __init__(
        self,
        llm_client: ILLMClient,
        coder_model: str = "qwen2.5-coder:3b",
    ) -> None:
        self.llm_client = llm_client
        self.coder_model = coder_model

    def _extract_sql(self, raw: str) -> str:
        m = re.search(r"```(?:sql)?\n(.*?)```", raw, re.DOTALL | re.IGNORECASE)
        sql = m.group(1).strip() if m else raw.strip()
        return sql.rstrip(";") + ";"

    def query(self, question: str, schema_ddl: str, db_path: Optional[str] = None) -> SqlQueryResult:
        prompt = (
            f"Schema:\n{schema_ddl}\n\n"
            f"Question: {question}\n"
            "Write a single read-only SQLite SELECT query. Output ONLY the SQL."
        )
        raw = self.llm_client.generate(
            prompt=prompt,
            model=self.coder_model,
            system_prompt="You are a SQLite analyst. Output only a single SELECT query.",
            temperature=0.0,
        )
        sql = self._extract_sql(raw)
        is_ro = not bool(self._WRITE_RE.search(sql)) and sql.lstrip().upper().startswith("SELECT")
        if not is_ro:
            return SqlQueryResult(sql=sql, is_read_only=False, error="Blocked non-SELECT SQL statement.", model_used=self.coder_model)

        rows: List[Tuple[Any, ...]] = []
        err = ""
        if db_path:
            try:
                conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
                try:
                    rows = conn.execute(sql).fetchall()[:50]
                finally:
                    conn.close()
            except Exception as exc:
                err = str(exc)

        return SqlQueryResult(sql=sql, is_read_only=True, rows=rows, error=err, model_used=self.coder_model)
