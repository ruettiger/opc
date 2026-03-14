"""SQLite 记忆存储"""

import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass
class MemoryItem:
    id: str
    agent_name: str
    content: str
    category: str  # "decision", "context", "feedback", "learning"
    created_at: str  # ISO 格式时间


class MemoryStore:
    def __init__(self, db_path: str | Path | None = None):
        if db_path is None:
            db_dir = Path.home() / ".opc"
            db_dir.mkdir(parents=True, exist_ok=True)
            db_path = str(db_dir / "memory.db")
        self._db_path = str(db_path)
        self._conn = sqlite3.connect(self._db_path)
        self._conn.row_factory = sqlite3.Row
        self._create_table()

    def _create_table(self) -> None:
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY,
                agent_name TEXT NOT NULL,
                content TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'context',
                created_at TEXT NOT NULL
            )
            """
        )
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_memories_agent ON memories(agent_name)"
        )
        self._conn.commit()

    def add(self, agent_name: str, content: str, category: str = "context") -> str:
        memory_id = uuid.uuid4().hex[:12]
        created_at = datetime.now(timezone.utc).isoformat()
        self._conn.execute(
            "INSERT INTO memories (id, agent_name, content, category, created_at) VALUES (?, ?, ?, ?, ?)",
            (memory_id, agent_name, content, category, created_at),
        )
        self._conn.commit()
        return memory_id

    def search(self, agent_name: str, query: str, limit: int = 10) -> list[MemoryItem]:
        rows = self._conn.execute(
            "SELECT * FROM memories WHERE agent_name = ? AND content LIKE ? ORDER BY created_at DESC LIMIT ?",
            (agent_name, f"%{query}%", limit),
        ).fetchall()
        return [MemoryItem(**dict(row)) for row in rows]

    def get_recent(self, agent_name: str, limit: int = 10) -> list[MemoryItem]:
        rows = self._conn.execute(
            "SELECT * FROM memories WHERE agent_name = ? ORDER BY created_at DESC LIMIT ?",
            (agent_name, limit),
        ).fetchall()
        return [MemoryItem(**dict(row)) for row in rows]

    def delete(self, memory_id: str) -> bool:
        cursor = self._conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
        self._conn.commit()
        return cursor.rowcount > 0

    def clear(self, agent_name: str) -> int:
        cursor = self._conn.execute(
            "DELETE FROM memories WHERE agent_name = ?", (agent_name,)
        )
        self._conn.commit()
        return cursor.rowcount
