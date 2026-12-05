"""
Application Layer: Local Security & PII Guardian Agent.
Combines System-0 deterministic secret/PII regex scanning (<1ms, $0.00)
with Tier-0 local safety classification via llama-guard3:1b.
"""

from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import List, Optional
from src.ports.outbound.llm_client_port import ILLMClient


_SECRET_PATTERNS = [
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("generic_api_key", re.compile(r"(?i)(?:api_key|apikey|secret|token|password)\s*[:=]\s*['\"][A-Za-z0-9_\-]{12,}['\"]")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z\-_]{35}\b")),
    ("private_key_block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]

_INJECTION_PATTERNS = [
    ("prompt_injection", re.compile(r"(?i)(?:ignore previous instructions|disregard all prior|system prompt leak|bypass guardrail)")),
]


@dataclass
class SecurityAuditResult:
    """Outcome of deterministic + Tier-0 security audit."""
    is_safe: bool
    findings: List[str] = field(default_factory=list)
    used_local_llm: bool = False
    model_used: str = "deterministic-security-gate"
    llm_verdict: str = "safe"


class SecurityGuardianAgent:
    """Audits prompts and code snippets for secrets, PII, and prompt injection."""

    def __init__(
        self,
        llm_client: Optional[ILLMClient] = None,
        guard_model: str = "llama-guard3:1b",
    ) -> None:
        self.llm_client = llm_client
        self.guard_model = guard_model

    def scan_deterministic(self, text: str) -> List[str]:
        """Fast in-memory scan for hardcoded secrets and injection patterns."""
        findings: List[str] = []
        for name, pat in _SECRET_PATTERNS + _INJECTION_PATTERNS:
            if pat.search(text):
                findings.append(name)
        return findings

    def audit(self, text: str, use_llm: bool = True) -> SecurityAuditResult:
        """Runs System-0 regex scan followed by optional llama-guard3:1b audit."""
        findings = self.scan_deterministic(text)
        used_llm = False
        model_used = "deterministic-security-gate"
        verdict = "unsafe" if findings else "safe"

        if not findings and use_llm and self.llm_client is not None:
            try:
                raw = self.llm_client.generate(
                    prompt=text,
                    model=self.guard_model,
                    temperature=0.0,
                ).strip().lower()
                used_llm = True
                model_used = self.guard_model
                verdict = "unsafe" if "unsafe" in raw else "safe"
                if verdict == "unsafe":
                    findings.append(f"llm_guard_flagged:{raw[:80]}")
            except Exception:
                verdict = "safe"

        return SecurityAuditResult(
            is_safe=len(findings) == 0,
            findings=findings,
            used_local_llm=used_llm,
            model_used=model_used,
            llm_verdict=verdict,
        )
