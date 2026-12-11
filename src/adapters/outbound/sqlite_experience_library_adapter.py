"""
Outbound Adapter: SQLite WAL Per-Domain Experience Library.
Stores (cue, lesson, evidence) triples in the shared L2 SQLite DB with FTS5/LIKE lookup.
Zero external dependencies (Python standard library only).
"""

from __future__ import annotations
import hashlib
import os
import re
import sqlite3
import time

from src.domain.paths import get_singularity_path
from src.domain.value_objects import ExperienceEntry
from src.ports.outbound.experience_library_port import IExperienceLibrary


def _normalize_domain(domain: str) -> str:
    cleaned = re.sub(r"\s*[/\\]\s*", "__", domain).strip().lower()
    return cleaned or "unknown"


class SqliteExperienceLibraryAdapter(IExperienceLibrary):
    """Persistent L2 SQLite repository for per-domain agentic experiences."""

    def __init__(self, db_path: str | None = None) -> None:
        self.db_path = db_path or get_singularity_path("cache", "epistemic.db")
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._fts_enabled = False
        self._init_schema()

    def _init_schema(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=NORMAL;")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS experience_library (
                    entry_id TEXT PRIMARY KEY,
                    domain TEXT NOT NULL,
                    cue TEXT NOT NULL,
                    lesson TEXT NOT NULL,
                    evidence TEXT NOT NULL,
                    content_sha256 TEXT NOT NULL,
                    created_at_epoch REAL NOT NULL
                );
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_exp_domain ON experience_library (domain, created_at_epoch DESC);"
            )
            try:
                conn.execute(
                    """
                    CREATE VIRTUAL TABLE IF NOT EXISTS experience_library_fts
                    USING fts5(entry_id UNINDEXED, domain UNINDEXED, cue, lesson);
                    """
                )
                self._fts_enabled = True
            except sqlite3.OperationalError:
                self._fts_enabled = False

    def record(self, entry: ExperienceEntry) -> ExperienceEntry:
        norm_domain = _normalize_domain(entry.domain)
        ts = entry.created_at_epoch or time.time()
        digest = entry.content_sha256 or hashlib.sha256(
            f"{norm_domain}:{entry.cue}:{entry.lesson}".encode("utf-8")
        ).hexdigest()
        entry_id = hashlib.sha256(f"{norm_domain}:{digest}".encode("utf-8")).hexdigest()[:32]

        stored = ExperienceEntry(
            domain=norm_domain,
            cue=entry.cue.strip(),
            lesson=entry.lesson.strip(),
            evidence=entry.evidence.strip(),
            content_sha256=digest,
            created_at_epoch=ts,
        )

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO experience_library
                (entry_id, domain, cue, lesson, evidence, content_sha256, created_at_epoch)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry_id,
                    stored.domain,
                    stored.cue,
                    stored.lesson,
                    stored.evidence,
                    stored.content_sha256,
                    stored.created_at_epoch,
                ),
            )
            if self._fts_enabled:
                conn.execute("DELETE FROM experience_library_fts WHERE entry_id = ?", (entry_id,))
                conn.execute(
                    "INSERT INTO experience_library_fts (entry_id, domain, cue, lesson) VALUES (?, ?, ?, ?)",
                    (entry_id, stored.domain, stored.cue, stored.lesson),
                )
        return stored

    def query_by_domain(
        self,
        domain: str,
        cue_query: str = "",
        limit: int = 3,
    ) -> list[ExperienceEntry]:
        if limit <= 0:
            return []
        norm_domain = _normalize_domain(domain)
        tokens = [t for t in re.findall(r"[A-Za-z0-9_]{2,}", cue_query.lower())[:6]]

        with sqlite3.connect(self.db_path) as conn:
            rows = []
            if tokens and self._fts_enabled:
                fts_expr = " OR ".join(tokens)
                try:
                    rows = conn.execute(
                        """
                        SELECT e.domain, e.cue, e.lesson, e.evidence, e.content_sha256, e.created_at_epoch
                        FROM experience_library_fts f
                        JOIN experience_library e ON e.entry_id = f.entry_id
                        WHERE f.domain = ? AND experience_library_fts MATCH ?
                        ORDER BY rank, e.created_at_epoch DESC
                        LIMIT ?
                        """,
                        (norm_domain, fts_expr, limit),
                    ).fetchall()
                except sqlite3.OperationalError:
                    rows = []

            if not rows and tokens:
                like_clauses = " OR ".join(["LOWER(cue) LIKE ? OR LOWER(lesson) LIKE ?" for _ in tokens])
                params: list[object] = [norm_domain]
                for tok in tokens:
                    pat = f"%{tok}%"
                    params.extend([pat, pat])
                params.append(limit)
                rows = conn.execute(
                    f"""
                    SELECT domain, cue, lesson, evidence, content_sha256, created_at_epoch
                    FROM experience_library
                    WHERE domain = ? AND ({like_clauses})
                    ORDER BY created_at_epoch DESC
                    LIMIT ?
                    """,
                    params,
                ).fetchall()

            if not rows:
                rows = conn.execute(
                    """
                    SELECT domain, cue, lesson, evidence, content_sha256, created_at_epoch
                    FROM experience_library
                    WHERE domain = ?
                    ORDER BY created_at_epoch DESC
                    LIMIT ?
                    """,
                    (norm_domain, limit),
                ).fetchall()

        return [
            ExperienceEntry(
                domain=r[0],
                cue=r[1],
                lesson=r[2],
                evidence=r[3],
                content_sha256=r[4],
                created_at_epoch=r[5],
            )
            for r in rows
        ]

    def count_by_domain(self, domain: str) -> int:
        norm_domain = _normalize_domain(domain)
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT COUNT(*) FROM experience_library WHERE domain = ?",
                (norm_domain,),
            ).fetchone()
        return int(row[0]) if row else 0
