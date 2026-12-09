"""Where the canteen data lives: Postgres (Supabase) when DATABASE_URL is set, otherwise a JSON file.

Both stores hold the whole dataset as one JSON value. Postgres keeps every saved version
(who, when, why), so the admin dashboard can show history and restore an older version.
"""

import json
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

Dataset = List[Dict[str, Any]]

_SCHEMA = """
create table if not exists data_versions (
    id bigserial primary key,
    created_at timestamptz not null default now(),
    author text not null,
    note text not null default '',
    data jsonb not null
)
"""

# Any fixed number works; it only serializes concurrent admin saves.
_SAVE_LOCK_KEY = 4815162342


class FileStore:
    """The JSON file in the repo. Used on laptops and in tests; it keeps no history."""

    keeps_history = False

    def __init__(self, path: Path):
        self.path = Path(path)

    def latest(self) -> Dataset:
        return json.loads(self.path.read_text(encoding="utf-8"))

    def update(self, change: Callable[[Dataset], Dataset], author: str, note: str) -> None:
        data = change(self.latest())
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self.path)

    def versions(self, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        return []

    def version(self, version_id: int) -> Optional[Dataset]:
        return None


class PostgresStore:
    """Supabase Postgres. The first read copies data/merchants.json in as version 1."""

    keeps_history = True

    def __init__(self, url: str, seed_path: Path):
        self.url = url
        self.seed_path = Path(seed_path)
        self._ready = False

    def _connect(self):
        import psycopg  # only needed when a database is configured

        # prepare_threshold=None: Supabase's transaction pooler cannot keep prepared statements.
        conn = psycopg.connect(self.url, prepare_threshold=None, connect_timeout=10)
        if not self._ready:
            with conn.transaction():
                conn.execute(_SCHEMA)
                if conn.execute("select 1 from data_versions limit 1").fetchone() is None:
                    seed = json.loads(self.seed_path.read_text(encoding="utf-8"))
                    conn.execute(
                        "insert into data_versions (author, note, data) values (%s, %s, %s::jsonb)",
                        ("seed", "Data awal dari data/merchants.json", json.dumps(seed)),
                    )
            self._ready = True
        return conn

    def latest(self) -> Dataset:
        with self._connect() as conn:
            return conn.execute("select data from data_versions order by id desc limit 1").fetchone()[0]

    def update(self, change: Callable[[Dataset], Dataset], author: str, note: str) -> None:
        # The lock makes two admins saving at once apply their changes one after the other,
        # each on top of the newest data, so neither save erases the other.
        with self._connect() as conn, conn.transaction():
            conn.execute("select pg_advisory_xact_lock(%s)", (_SAVE_LOCK_KEY,))
            current = conn.execute("select data from data_versions order by id desc limit 1").fetchone()[0]
            data = change(current)
            conn.execute(
                "insert into data_versions (author, note, data) values (%s, %s, %s::jsonb)",
                (author, note, json.dumps(data)),
            )

    def versions(self, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "select id, created_at, author, note from data_versions order by id desc limit %s offset %s",
                (limit, offset),
            ).fetchall()
        return [{"id": r[0], "created_at": r[1], "author": r[2], "note": r[3]} for r in rows]

    def version(self, version_id: int) -> Optional[Dataset]:
        with self._connect() as conn:
            row = conn.execute("select data from data_versions where id = %s", (version_id,)).fetchone()
        return row[0] if row else None
