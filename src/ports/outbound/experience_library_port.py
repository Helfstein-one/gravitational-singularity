"""
Outbound Port: Per-Domain Experience Library Interface.
Stores and retrieves (cue, lesson, evidence) triples across tasks with zero cloud cost.
"""

from typing import Protocol
from src.domain.value_objects import ExperienceEntry


class IExperienceLibrary(Protocol):
    """Abstract repository for per-domain learned harness/task experiences."""

    def record(self, entry: ExperienceEntry) -> ExperienceEntry:
        """Persists a structured (cue, lesson, evidence) entry."""
        ...

    def query_by_domain(
        self,
        domain: str,
        cue_query: str = "",
        limit: int = 3,
    ) -> list[ExperienceEntry]:
        """Retrieves up to `limit` relevant experiences for `domain`, ranked by cue match."""
        ...

    def count_by_domain(self, domain: str) -> int:
        """Returns total stored entries for a given domain."""
        ...
