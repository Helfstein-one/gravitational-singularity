"""
Application Layer: ASD-STE100 Prompt Linter & Tier-0 Refiner.
Enforces Simplified Technical English rules (active voice, <=20 words/sentence,
zero hedging/filler) deterministically in RAM (<1ms) with optional local LLM
rewriting via smollm2:1.7b at $0.00 cloud cost.
"""

from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import List, Optional
from src.ports.outbound.llm_client_port import ILLMClient


MAX_WORDS_PER_SENTENCE = 20

HEDGING_AND_FILLER_PATTERNS = [
    r"\bplease\b",
    r"\bcould you\b",
    r"\bwould you\b",
    r"\bperhaps\b",
    r"\bmaybe\b",
    r"\bpossibly\b",
    r"\bmight\b",
    r"\bkind of\b",
    r"\bsort of\b",
    r"\bbasically\b",
    r"\bactually\b",
    r"\bi would like you to\b",
    r"\bpor favor\b",
    r"\btalvez\b",
    r"\bgostaria que\b",
]

PASSIVE_VOICE_RE = re.compile(
    r"\b(?:is|are|was|were|be|been|being)\s+[a-z]+ed\b",
    re.IGNORECASE,
)

PREAMBLE_RE = re.compile(
    r"^(?:hi|hello|hey|ol[aá]|oi|please|could you|would you|i would like you to)[,\s:]+",
    re.IGNORECASE,
)


@dataclass
class Ste100LintReport:
    """Result of deterministic ASD-STE100 compliance analysis."""
    sentence_count: int
    word_count: int
    long_sentences: List[str] = field(default_factory=list)
    hedging_matches: List[str] = field(default_factory=list)
    passive_matches: List[str] = field(default_factory=list)
    compliance_score: float = 1.0

    @property
    def is_compliant(self) -> bool:
        return not (self.long_sentences or self.hedging_matches or self.passive_matches)


@dataclass
class Ste100RefinementResult:
    """Output of ASD-STE100 prompt refinement."""
    original_prompt: str
    refined_prompt: str
    original_chars: int
    refined_chars: int
    reduction_pct: float
    used_local_llm: bool
    model_used: str
    lint_before: Ste100LintReport
    lint_after: Ste100LintReport


class Ste100PromptRefiner:
    """Deterministic System-0 ASD-STE100 linter + Tier-0 local LLM prompt refiner."""

    STE100_SYSTEM_PROMPT = (
        "Rewrite the user prompt using ASD-STE100 Simplified Technical English.\n"
        "Rules:\n"
        "1. Use active voice and imperative mood.\n"
        "2. Limit each sentence to 20 words maximum.\n"
        "3. Put one instruction per sentence.\n"
        "4. Remove all greetings, hedging, and conversational filler.\n"
        "5. Keep all code identifiers, file paths, and technical constraints exact.\n"
        "Output ONLY the rewritten prompt."
    )

    def __init__(
        self,
        llm_client: Optional[ILLMClient] = None,
        refiner_model: str = "smollm2:1.7b",
    ) -> None:
        self.llm_client = llm_client
        self.refiner_model = refiner_model

    def _split_sentences(self, text: str) -> List[str]:
        parts = re.split(r"[.!?\n]+", text)
        return [p.strip() for p in parts if p.strip()]

    def lint(self, text: str) -> Ste100LintReport:
        """Evaluates text against core ASD-STE100 rules deterministically in RAM."""
        sentences = self._split_sentences(text)
        words = re.findall(r"\S+", text)

        long_sentences = [s for s in sentences if len(re.findall(r"\S+", s)) > MAX_WORDS_PER_SENTENCE]

        hedging_matches: List[str] = []
        for pattern in HEDGING_AND_FILLER_PATTERNS:
            for m in re.finditer(pattern, text, re.IGNORECASE):
                hedging_matches.append(m.group(0))

        passive_matches = [m.group(0) for m in PASSIVE_VOICE_RE.finditer(text)]

        penalty = (len(long_sentences) * 0.2) + (len(hedging_matches) * 0.15) + (len(passive_matches) * 0.15)
        score = round(max(0.0, 1.0 - penalty), 2)

        return Ste100LintReport(
            sentence_count=len(sentences),
            word_count=len(words),
            long_sentences=long_sentences,
            hedging_matches=hedging_matches,
            passive_matches=passive_matches,
            compliance_score=score,
        )

    def prune_filler(self, text: str) -> str:
        """Deterministically strips conversational preambles and hedging words."""
        cleaned = PREAMBLE_RE.sub("", text.strip())
        for pattern in HEDGING_AND_FILLER_PATTERNS:
            cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
        cleaned = re.sub(r"\s+([.,;!?])", r"\1", cleaned)
        return cleaned.strip()

    def refine_prompt(self, prompt: str, use_llm: bool = True) -> Ste100RefinementResult:
        """Lints, prunes filler, and optionally rewrites non-compliant prompts via local LLM."""
        lint_before = self.lint(prompt)
        pruned = self.prune_filler(prompt)
        lint_pruned = self.lint(pruned)

        refined = pruned
        used_llm = False
        model_used = "deterministic-system-0"

        if use_llm and self.llm_client is not None and not lint_pruned.is_compliant:
            try:
                rewritten = self.llm_client.generate(
                    prompt=pruned,
                    model=self.refiner_model,
                    system_prompt=self.STE100_SYSTEM_PROMPT,
                    temperature=0.0,
                ).strip()
                if rewritten:
                    refined = rewritten
                    used_llm = True
                    model_used = self.refiner_model
            except Exception:
                # Deterministic fallback if local LLM is unavailable
                refined = pruned

        lint_after = self.lint(refined)
        orig_len = len(prompt)
        ref_len = len(refined)
        reduction = round(((orig_len - ref_len) / orig_len) * 100.0, 1) if orig_len > 0 else 0.0

        return Ste100RefinementResult(
            original_prompt=prompt,
            refined_prompt=refined,
            original_chars=orig_len,
            refined_chars=ref_len,
            reduction_pct=reduction,
            used_local_llm=used_llm,
            model_used=model_used,
            lint_before=lint_before,
            lint_after=lint_after,
        )
