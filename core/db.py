"""Relational store for the canteen data: canteens, stalls, menus, admin accounts and a change log.

The same SQL runs on Postgres (Supabase, via DATABASE_URL) and SQLite (laptops and tests).
Every data row carries `version`; a write only lands if the version is still the one the
admin's form was opened with, so two admins never silently overwrite each other.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean, CheckConstraint, Column, DateTime, Float, ForeignKey, Integer, MetaData, String, Table, Text,
    create_engine, event, inspect, select, text,
)
from sqlalchemy.pool import NullPool

Dataset = List[Dict[str, Any]]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _stamps() -> List[Column]:
    return [
        Column("is_active", Boolean, nullable=False, default=True),
        Column("version", Integer, nullable=False, default=1),
        Column("created_at", DateTime(timezone=True), nullable=False, default=_now),
        Column("updated_at", DateTime(timezone=True), nullable=False, default=_now),
    ]


metadata = MetaData()

canteens = Table(
    "canteens", metadata,
    Column("id", String(80), primary_key=True),
    Column("name", String(120), nullable=False, unique=True),
    Column("faculty", String(120), nullable=False),
    Column("map_query", String(200), nullable=False, default=""),
    Column("position", Integer, nullable=False, default=0),
    *_stamps(),
)

merchants = Table(
    "merchants", metadata,
    Column("id", String(80), primary_key=True),
    Column("canteen_id", String(80), ForeignKey("canteens.id", ondelete="RESTRICT"), nullable=False, index=True),
    Column("name", String(120), nullable=False),
    Column("rating", Float, nullable=False),
    Column("description", Text, nullable=False, default=""),
    Column("checked_at", String(10)),
    Column("position", Integer, nullable=False, default=0),
    *_stamps(),
    CheckConstraint("rating >= 0 AND rating <= 5", name="merchant_rating_range"),
)

items = Table(
    "items", metadata,
    Column("id", String(80), primary_key=True),
    Column("merchant_id", String(80), ForeignKey("merchants.id", ondelete="RESTRICT"), nullable=False, index=True),
    Column("name", String(120), nullable=False),
    Column("category", String(20), nullable=False),
    Column("price", Integer, nullable=False),
    Column("satisfaction_score", Float, nullable=False),
    Column("calories", Integer),
    Column("description", Text, nullable=False, default=""),
    Column("dietary_tags", Text, nullable=False, default="[]"),
    Column("is_available", Boolean, nullable=False, default=True),
    Column("position", Integer, nullable=False, default=0),
    *_stamps(),
    CheckConstraint("category IN ('food', 'beverage', 'snack')", name="item_category"),
    CheckConstraint("price > 0", name="item_price_positive"),
    CheckConstraint("satisfaction_score >= 0 AND satisfaction_score <= 100", name="item_score_range"),
)

admins = Table(
    "admins", metadata,
    Column("username", String(60), primary_key=True),
    Column("password_hash", Text, nullable=False),
    Column("role", String(10), nullable=False),
    Column("is_active", Boolean, nullable=False, default=True),
    Column("created_at", DateTime(timezone=True), nullable=False, default=_now),
    Column("last_login_at", DateTime(timezone=True)),
    CheckConstraint("role IN ('owner', 'editor')", name="admin_role"),
)

audit_log = Table(
    "audit_log", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("at", DateTime(timezone=True), nullable=False, default=_now, index=True),
    Column("username", String(60), nullable=False),
    Column("action", String(20), nullable=False),
    Column("entity", String(20), nullable=False),
    Column("entity_id", String(80), nullable=False),
    Column("before", Text),
    Column("after", Text),
)

login_attempts = Table(
    "login_attempts", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("username", String(60), nullable=False, index=True),
    Column("ip", String(64), nullable=False, index=True),
    Column("at", DateTime(timezone=True), nullable=False, default=_now),
)

# Any fixed number works; it only stops two cold starts from seeding at once on Postgres.
_SEED_LOCK_KEY = 4815162342


def _engine_url(url: str) -> str:
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


class SqlStore:
    """Tables on Postgres or SQLite. The first use creates them and copies the current data in."""

    def __init__(self, url: str, seed_path: Path):
        url = _engine_url(url)
        self.is_sqlite = url.startswith("sqlite")
        if self.is_sqlite:
            self.engine = create_engine(url)
            event.listen(self.engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON"))
        else:
            # Serverless: no pool kept between requests; Supabase's pooler cannot keep prepared statements.
            self.engine = create_engine(url, poolclass=NullPool, connect_args={"prepare_threshold": None})
        self.seed_path = Path(seed_path)
        self._ready = False

    def begin(self):
        """A connection inside one transaction, with the tables ready."""
        if not self._ready:
            with self.engine.begin() as conn:
                if not self.is_sqlite:
                    conn.execute(text("select pg_advisory_xact_lock(:k)"), {"k": _SEED_LOCK_KEY})
                metadata.create_all(conn)
                if conn.execute(select(canteens.c.id).limit(1)).first() is None:
                    seed(conn, _seed_data(conn, self.seed_path))
            self._ready = True
        return self.engine.begin()

    def latest(self) -> Dataset:
        with self.begin() as conn:
            return public_data(conn)


def _seed_data(conn, seed_path: Path) -> Dataset:
    """Newest data_versions row when the old JSON store was used (so production edits carry over), else the file."""
    if inspect(conn).has_table("data_versions"):
        row = conn.execute(text("select data from data_versions order by id desc limit 1")).first()
        if row is not None:
            return row[0] if isinstance(row[0], list) else json.loads(row[0])
    return json.loads(seed_path.read_text(encoding="utf-8"))


def seed(conn, data: Dataset) -> None:
    """Turn the old one-list-of-stalls JSON into rows."""
    seen_canteens: Dict[str, Dict[str, Any]] = {}
    for m_pos, m in enumerate(data):
        if m["canteen_id"] not in seen_canteens:
            seen_canteens[m["canteen_id"]] = {
                "id": m["canteen_id"], "name": m["canteen_name"], "faculty": m["faculty"],
                "map_query": m.get("map_query") or "", "position": len(seen_canteens),
            }
            conn.execute(canteens.insert(), seen_canteens[m["canteen_id"]])
        conn.execute(merchants.insert(), {
            "id": m["id"], "canteen_id": m["canteen_id"], "name": m["name"], "rating": float(m["rating"]),
            "description": m.get("description") or "", "checked_at": m.get("checked_at"), "position": m_pos,
        })
        for i_pos, it in enumerate(m["items"]):
            conn.execute(items.insert(), {
                "id": it["id"], "merchant_id": m["id"], "name": it["name"], "category": it["category"],
                "price": int(it["price"]), "satisfaction_score": float(it["satisfaction_score"]),
                "calories": it.get("calories"), "description": it.get("description") or "",
                "dietary_tags": json.dumps(it.get("dietary_tags") or []),
                "is_available": it.get("is_available", True), "position": i_pos,
            })


def public_data(conn) -> Dataset:
    """Active stalls in active canteens with their active menus, in the JSON shape the site has always read."""
    canteen_rows = {c.id: c for c in conn.execute(select(canteens).where(canteens.c.is_active))}
    menu: Dict[str, List[Dict[str, Any]]] = {}
    for it in conn.execute(select(items).where(items.c.is_active).order_by(items.c.position, items.c.id)):
        menu.setdefault(it.merchant_id, []).append(_public_item(it))
    out: Dataset = []
    for m in conn.execute(select(merchants).where(merchants.c.is_active).order_by(merchants.c.position, merchants.c.id)):
        c = canteen_rows.get(m.canteen_id)
        if c is None or m.id not in menu:
            continue
        record = {"id": m.id, "name": m.name, "canteen_id": c.id, "canteen_name": c.name, "faculty": c.faculty,
                  "rating": m.rating, "description": m.description, "items": menu[m.id]}
        if m.checked_at:
            record["checked_at"] = m.checked_at
        if c.map_query:
            record["map_query"] = c.map_query
        out.append(record)
    return out


def _public_item(it) -> Dict[str, Any]:
    return {"id": it.id, "name": it.name, "category": it.category, "price": it.price,
            "satisfaction_score": it.satisfaction_score, "dietary_tags": json.loads(it.dietary_tags),
            "calories": it.calories, "description": it.description, "is_available": it.is_available}


def row(conn, table: Table, key: str) -> Optional[Dict[str, Any]]:
    """One row as a plain dict, or None."""
    pk = list(table.primary_key.columns)[0]
    found = conn.execute(select(table).where(pk == key)).mappings().first()
    return dict(found) if found else None
