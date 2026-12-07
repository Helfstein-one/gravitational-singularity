"""
Outbound Adapter: Dual-Tier (L1 RAM LRU + L2 SQLite WAL) Epistemic Cache.
Provides sub-millisecond memoization of AST skeletons, analysis, and execution artifacts.
Zero external dependencies (Python standard library only).
"""

from __future__ import annotations
import collections
import json
import os
import sqlite3
import time
from typing import Optional

from src.domain.value_objects import (
    CacheKey,
    CacheEntry,
    CacheMetrics,
    AstMerkleNode,
    MerkleNodeType,
)
from src.ports.outbound.epistemic_cache_port import IEpistemicCache
from src.domain.paths import get_singularity_path


class SqliteEpistemicCacheAdapter(IEpistemicCache):
    """
    Hybrid Epistemic Cache implementation:
    - Tier 1 (L1): In-memory OrderedDict (LRU) for <0.05ms resolution.
    - Tier 2 (L2): SQLite DB in WAL mode for persistent storage across restarts.
    """

    def __init__(
        self,
        db_path: str | None = None,
        l1_max_size: int = 500,
    ) -> None:
        self.db_path = db_path or get_singularity_path("cache", "epistemic.db")
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self.l1_max_size = l1_max_size
        self._l1_cache: collections.OrderedDict[str, CacheEntry] = collections.OrderedDict()

        self._l1_hits: int = 0
        self._l2_hits: int = 0
        self._misses: int = 0
        self._total_tokens_saved: int = 0
        self._total_latency_saved_ms: float = 0.0

        self._init_sqlite()

    def _init_sqlite(self) -> None:
        try:
            self._execute_schema()
        except sqlite3.DatabaseError:
            # Auto-heal corrupted database file by removing and recreating cleanly
            try:
                if os.path.exists(self.db_path):
                    os.remove(self.db_path)
                self._execute_schema()
            except Exception:
                pass

    def _execute_schema(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=NORMAL;")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS epistemic_cache (
                    composite_digest TEXT PRIMARY KEY,
                    content_sha256 TEXT NOT NULL,
                    prompt_hash TEXT NOT NULL,
                    tool_spec TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    tokens_saved INTEGER NOT NULL,
                    computation_latency_ms REAL NOT NULL,
                    created_at_epoch REAL NOT NULL
                );
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_content_sha256 ON epistemic_cache (content_sha256);"
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ast_merkle_nodes (
                    node_id TEXT PRIMARY KEY,
                    file_path TEXT NOT NULL,
                    symbol_path TEXT NOT NULL,
                    node_type TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    parent_symbol TEXT,
                    start_line INTEGER NOT NULL,
                    end_line INTEGER NOT NULL,
                    skeleton TEXT NOT NULL,
                    children_hashes_json TEXT NOT NULL,
                    updated_at REAL NOT NULL
                );
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_merkle_file ON ast_merkle_nodes (file_path);"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_merkle_sym ON ast_merkle_nodes (file_path, symbol_path);"
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS git_commit_index (
                    commit_hash TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    content_sha256 TEXT NOT NULL,
                    root_merkle_hash TEXT NOT NULL,
                    indexed_at_epoch REAL NOT NULL,
                    PRIMARY KEY (commit_hash, file_path)
                );
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_git_commit ON git_commit_index (commit_hash);"
            )

    def get(self, key: CacheKey | str) -> Optional[CacheEntry]:
        digest = key.composite_digest if hasattr(key, "composite_digest") else str(key)

        # 1. Check Tier 1 (L1 RAM LRU)
        if digest in self._l1_cache:
            entry = self._l1_cache[digest]
            self._l1_cache.move_to_end(digest)
            self._l1_hits += 1
            self._total_tokens_saved += entry.tokens_saved
            self._total_latency_saved_ms += entry.computation_latency_ms
            return entry

        # 2. Check Tier 2 (L2 SQLite WAL)
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT payload, tokens_saved, computation_latency_ms, created_at_epoch
                FROM epistemic_cache
                WHERE composite_digest = ?;
                """,
                (digest,),
            )
            row = cur.fetchone()

        if row:
            entry = CacheEntry(
                key=digest,
                payload=row[0],
                tokens_saved=row[1],
                computation_latency_ms=row[2],
                created_at_epoch=row[3],
            )
            # Promote to L1
            self._put_l1(digest, entry)
            self._l2_hits += 1
            self._total_tokens_saved += entry.tokens_saved
            self._total_latency_saved_ms += entry.computation_latency_ms
            return entry

        # Cache Miss
        self._misses += 1
        return None

    def put(
        self,
        key: CacheKey,
        payload: str,
        tokens_saved: int,
        computation_latency_ms: float,
    ) -> CacheEntry:
        digest = key.composite_digest
        now = time.time()
        entry = CacheEntry(
            key=digest,
            payload=payload,
            tokens_saved=tokens_saved,
            computation_latency_ms=computation_latency_ms,
            created_at_epoch=now,
        )

        # Store in L1
        self._put_l1(digest, entry)

        # Store in L2 (SQLite)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO epistemic_cache (
                    composite_digest, content_sha256, prompt_hash, tool_spec,
                    payload, tokens_saved, computation_latency_ms, created_at_epoch
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    digest,
                    key.content_sha256,
                    key.prompt_hash,
                    key.tool_spec,
                    payload,
                    tokens_saved,
                    computation_latency_ms,
                    now,
                ),
            )

        return entry

    def _put_l1(self, digest: str, entry: CacheEntry) -> None:
        if digest in self._l1_cache:
            self._l1_cache.move_to_end(digest)
        self._l1_cache[digest] = entry
        if len(self._l1_cache) > self.l1_max_size:
            self._l1_cache.popitem(last=False)

    def invalidate(self, content_sha256: str) -> int:
        # 1. Invalidate L1 keys matching content_sha256
        # Need to query L2 or purge all from L1 matching
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT composite_digest FROM epistemic_cache WHERE content_sha256 = ?;",
                (content_sha256,),
            )
            digests_to_remove = [row[0] for row in cur.fetchall()]

            for d in digests_to_remove:
                self._l1_cache.pop(d, None)

            cur.execute(
                "DELETE FROM epistemic_cache WHERE content_sha256 = ?;",
                (content_sha256,),
            )
            deleted_count = cur.rowcount

        return deleted_count

    def get_metrics(self) -> CacheMetrics:
        return CacheMetrics(
            l1_hits=self._l1_hits,
            l2_hits=self._l2_hits,
            misses=self._misses,
            total_tokens_saved=self._total_tokens_saved,
            total_latency_saved_ms=round(self._total_latency_saved_ms, 2),
        )

    def clear(self) -> None:
        self._l1_cache.clear()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM epistemic_cache;")
            conn.execute("DELETE FROM ast_merkle_nodes;")

    def save_merkle_nodes(self, nodes: list[AstMerkleNode]) -> None:
        """Persists a list of AstMerkleNodes into L2 SQLite."""
        if not nodes:
            return
        now = time.time()
        with sqlite3.connect(self.db_path) as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO ast_merkle_nodes (
                    node_id, file_path, symbol_path, node_type, content_hash,
                    parent_symbol, start_line, end_line, skeleton,
                    children_hashes_json, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                [
                    (
                        n.node_id,
                        n.file_path,
                        n.symbol_path,
                        n.node_type.value,
                        n.content_hash,
                        n.parent_symbol,
                        n.start_line,
                        n.end_line,
                        n.skeleton,
                        json.dumps(list(n.children_hashes)),
                        now,
                    )
                    for n in nodes
                ],
            )

    def load_merkle_nodes(self, file_path: str) -> dict[str, AstMerkleNode]:
        """Loads all cached AstMerkleNodes for a file from L2 SQLite keyed by symbol_path."""
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT node_id, file_path, symbol_path, node_type, content_hash,
                       parent_symbol, start_line, end_line, skeleton, children_hashes_json
                FROM ast_merkle_nodes
                WHERE file_path = ?;
                """,
                (file_path,),
            )
            rows = cur.fetchall()

        nodes: dict[str, AstMerkleNode] = {}
        for r in rows:
            children_hashes = tuple(json.loads(r[9])) if r[9] else ()
            nodes[r[2]] = AstMerkleNode(
                node_id=r[0],
                file_path=r[1],
                symbol_path=r[2],
                node_type=MerkleNodeType(r[3]),
                content_hash=r[4],
                parent_symbol=r[5],
                start_line=r[6],
                end_line=r[7],
                skeleton=r[8],
                children_hashes=children_hashes,
            )
        return nodes

    def delete_merkle_nodes(self, file_path: str) -> int:
        """Removes all cached nodes for a file from L2 SQLite."""
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM ast_merkle_nodes WHERE file_path = ?;", (file_path,))
            return cur.rowcount

    # -------------------------------------------------------------------------
    # Tier 3 (L3): Cross-Session Git Commit Indexing
    # -------------------------------------------------------------------------

    def index_git_commit(
        self,
        commit_hash: str,
        file_path: str,
        content_sha256: str,
        root_merkle_hash: str,
    ) -> None:
        """Indexes file hashes against git commit for instant cross-branch recognition."""
        now = time.time()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO git_commit_index
                (commit_hash, file_path, content_sha256, root_merkle_hash, indexed_at_epoch)
                VALUES (?, ?, ?, ?, ?);
                """,
                (commit_hash, file_path, content_sha256, root_merkle_hash, now),
            )

    def get_git_commit_snapshot(
        self, commit_hash: str, file_path: str
    ) -> Optional[dict[str, str]]:
        """Retrieves cached file hash and root merkle hash for a specific git commit."""
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT content_sha256, root_merkle_hash
                FROM git_commit_index
                WHERE commit_hash = ? AND file_path = ?;
                """,
                (commit_hash, file_path),
            )
            row = cur.fetchone()
        if row:
            return {"content_sha256": row[0], "root_merkle_hash": row[1]}
        return None

