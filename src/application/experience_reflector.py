"""
Application Use Case: Experience Reflector.
Condenses resolved task-level fixes into structured (cue, lesson, evidence) triples
using local hermes3:3b (on-demand, $0.00 cloud cost) and persists them to IExperienceLibrary.
"""

from __future__ import annotations
import json
import re
from typing import Optional

from src.domain.value_objects import ExperienceEntry
from src.ports.outbound.experience_library_port import IExperienceLibrary
from src.ports.outbound.llm_client_port import ILLMClient


class ExperienceReflector:
    """Extracts and stores reusable domain lessons from successful refinements."""

    def __init__(
        self,
        llm_client: ILLMClient,
        library: IExperienceLibrary,
        model: str = "hermes3:3b",
    ) -> None:
        self.llm_client = llm_client
        self.library = library
        self.model = model

    def reflect_and_record(
        self,
        domain: str,
        task_instruction: str,
        initial_code: str,
        final_code: str,
        evidence: str,
    ) -> Optional[ExperienceEntry]:
        """Distills a (cue, lesson, evidence) triple when a refinement changed code."""
        if initial_code.strip() == final_code.strip():
            return None

        prompt = (
            "Distill a reusable engineering lesson from this fix in <= 60 words.\n"
            f"Domain: {domain}\n"
            f"Task: {task_instruction[:300]}\n"
            f"Evidence: {evidence[:200]}\n"
            'Return JSON: {"cue": "when/symptom", "lesson": "concrete rule"}'
        )
        raw = self.llm_client.generate(
            prompt=prompt,
            model=self.model,
            system_prompt="Output concise JSON only.",
            temperature=0.0,
            response_format="json",
        )
        cue, lesson = self._parse_cue_lesson(raw, task_instruction, evidence)
        entry = ExperienceEntry(
            domain=domain,
            cue=cue,
            lesson=lesson,
            evidence=evidence[:300],
        )
        return self.library.record(entry)

    @staticmethod
    def _parse_cue_lesson(raw: str, fallback_task: str, fallback_evidence: str) -> tuple[str, str]:
        clean = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
        match = re.search(r"\{.*\}", clean, re.DOTALL)
        if match:
            try:
                data = json.loads(match.group(0))
                cue = str(data.get("cue", "")).strip()
                lesson = str(data.get("lesson", "")).strip()
                if cue and lesson:
                    return cue[:200], lesson[:300]
            except Exception:
                pass
        return fallback_task[:120].strip() or "task_failure", fallback_evidence[:200].strip() or "verify_gate"
