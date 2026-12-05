"""
Application Layer: Tool-Integrated Reasoning (TIR) Math Solver.
Evaluates pure arithmetic/math expressions deterministically in RAM via safe AST
evaluation (<1ms, $0.00), and delegates natural-language math problems to a local
Tier-0 LLM only to translate into a safe Python math expression.
"""

from __future__ import annotations
import ast
import math
import operator
import re
from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional
from src.ports.outbound.llm_client_port import ILLMClient


_SAFE_BIN_OPS: Dict[type, Callable[[Any, Any], Any]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_SAFE_UNARY_OPS: Dict[type, Callable[[Any], Any]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

_SAFE_FUNCS: Dict[str, Callable[..., Any]] = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "sum": sum,
    "sqrt": math.sqrt,
    "log": math.log,
    "log10": math.log10,
    "exp": math.exp,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "ceil": math.ceil,
    "floor": math.floor,
    "pow": pow,
}

_SAFE_CONSTS: Dict[str, float] = {
    "pi": math.pi,
    "e": math.e,
}

_PURE_EXPR_RE = re.compile(r"^[\d\s+\-*/%().,a-zA-Z_]+$")


@dataclass
class MathSolveResult:
    """Outcome of a deterministic or TIR math evaluation."""
    query: str
    expression: str
    result: float | int
    used_local_llm: bool
    model_used: str


class SafeMathAstEvaluator:
    """Evaluates mathematical AST expressions without exec/eval."""

    def evaluate(self, expression: str) -> float | int:
        expr = expression.strip().replace("^", "**")
        tree = ast.parse(expr, mode="eval")
        val = self._eval_node(tree.body)
        if isinstance(val, float) and val.is_integer():
            return int(val)
        return round(val, 10) if isinstance(val, float) else val

    def _eval_node(self, node: ast.AST) -> Any:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        if isinstance(node, ast.Name) and node.id in _SAFE_CONSTS:
            return _SAFE_CONSTS[node.id]
        if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_BIN_OPS:
            left = self._eval_node(node.left)
            right = self._eval_node(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 1000:
                raise ValueError("Exponent exceeds safe bound (1000)")
            return _SAFE_BIN_OPS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_UNARY_OPS:
            return _SAFE_UNARY_OPS[type(node.op)](self._eval_node(node.operand))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _SAFE_FUNCS:
            args = [self._eval_node(a) for a in node.args]
            return _SAFE_FUNCS[node.func.id](*args)
        if isinstance(node, (ast.List, ast.Tuple)):
            return [self._eval_node(e) for e in node.elts]
        raise ValueError(f"Unsupported or unsafe math AST node: {type(node).__name__}")


class MathTirSolver:
    """System-0 deterministic math evaluator + Tier-0 TIR translator."""

    TIR_SYSTEM_PROMPT = (
        "Translate the math problem into a single Python arithmetic expression.\n"
        "Allowed: numbers, +, -, *, /, //, %, **, parentheses, abs, round, min, max, sqrt, log, log10, exp, ceil, floor, pi, e.\n"
        "Output ONLY the raw expression with no explanation, no '=' sign, and no markdown."
    )

    def __init__(
        self,
        llm_client: Optional[ILLMClient] = None,
        math_model: str = "deepseek-r1:1.5b",
        fallback_model: str = "qwen2-math:1.5b",
    ) -> None:
        self.llm_client = llm_client
        self.math_model = math_model
        self.fallback_model = fallback_model
        self.evaluator = SafeMathAstEvaluator()

    def _extract_expression(self, raw: str) -> str:
        clean = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
        clean = re.sub(r"```(?:\w+)?\n?(.*?)```", r"\1", clean, flags=re.DOTALL).strip()
        boxed = re.search(r"\\boxed\{([^}]+)\}", clean)
        if boxed:
            return boxed.group(1).strip()
        lines = [ln.strip() for ln in clean.splitlines() if ln.strip()]
        for line in reversed(lines):
            candidate = line.split("=")[-1].strip() if "=" in line else line
            if _PURE_EXPR_RE.match(candidate):
                return candidate
        return lines[0].split("=")[-1].strip() if lines else ""

    def solve(self, query: str) -> MathSolveResult:
        """Solves pure math directly in RAM, or translates natural language via local LLM."""
        candidate = query.strip()
        if _PURE_EXPR_RE.match(candidate):
            try:
                val = self.evaluator.evaluate(candidate)
                return MathSolveResult(
                    query=query,
                    expression=candidate,
                    result=val,
                    used_local_llm=False,
                    model_used="deterministic-ast-math",
                )
            except Exception:
                pass

        if self.llm_client is None:
            raise ValueError(f"Cannot evaluate natural-language math without LLM client: {query}")

        model_used = self.math_model
        try:
            raw = self.llm_client.generate(
                prompt=query,
                model=self.math_model,
                system_prompt=self.TIR_SYSTEM_PROMPT,
                temperature=0.0,
            )
        except Exception:
            model_used = self.fallback_model
            raw = self.llm_client.generate(
                prompt=query,
                model=self.fallback_model,
                system_prompt=self.TIR_SYSTEM_PROMPT,
                temperature=0.0,
            )
        expr = self._extract_expression(raw)
        val = self.evaluator.evaluate(expr)
        return MathSolveResult(
            query=query,
            expression=expr,
            result=val,
            used_local_llm=True,
            model_used=model_used,
        )
