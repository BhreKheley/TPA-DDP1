"""Relational store for the canteen data: canteens, stalls, menus, admin accounts and a change log.

The same SQL runs on Postgres (Supabase, via DATABASE_URL) and SQLite (laptops and tests).
Every data row carries `version`; a write only lands if the version is still the one the
admin's form was opened with, so two admins never silently overwrite each other.
"""

import json
import threading
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean, CheckConstraint, Column, DateTime, Float, ForeignKey, Integer, MetaData, String, Table, Text, false,
    func, create_engine, delete as sa_delete, event, inspect, select, text, update as sa_update,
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
ROLE_CHECK = "role IN ('owner', 'editor', 'kontributor')"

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
    # Accounts made by an owner start with a temporary password: changed at first login, void after 3 days.
    Column("must_change_password", Boolean, nullable=False, server_default=false()),
    Column("temp_password_expires", DateTime(timezone=True)),
    Column("public_name", String(60)),  # shown on /relawan only when set (the volunteer agreed to it)
    CheckConstraint(ROLE_CHECK, name="admin_role"),
)

# A volunteer's change waits here until an owner or editor approves it. `ops` is the list of writes,
# recorded instead of run (see `proposing`), replayed as they were on approval.
proposals = Table(
    "proposals", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("at", DateTime(timezone=True), nullable=False, default=_now, index=True),
    Column("author", String(60), nullable=False, index=True),
    Column("status", String(10), nullable=False, default="pending", index=True),
    Column("summary", Text, nullable=False),
    Column("ops", Text, nullable=False),
    Column("reviewer", String(60)),
    Column("note", Text, nullable=False, default=""),
    Column("reviewed_at", DateTime(timezone=True)),
    CheckConstraint("status IN ('pending', 'approved', 'rejected')", name="proposal_status"),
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
        # Threads of one server share this; on Postgres the advisory lock also covers other instances.
        self._setup_lock = threading.Lock()

    def begin(self):
        """A connection inside one transaction, with the tables ready."""
        with self._setup_lock:
            if not self._ready:
                with self.engine.begin() as conn:
                    if not self.is_sqlite:
                        conn.execute(text("select pg_advisory_xact_lock(:k)"), {"k": _SEED_LOCK_KEY})
                    metadata.create_all(conn)
                    _migrate(conn, self.is_sqlite)
                    if conn.execute(select(canteens.c.id).limit(1)).first() is None:
                        seed(conn, _seed_data(conn, self.seed_path))
                self._ready = True
        return self.engine.begin()

    def latest(self) -> Dataset:
        with self.begin() as conn:
            return public_data(conn)


def _migrate(conn, is_sqlite: bool) -> None:
    """create_all never alters a table that exists: add the volunteer columns to an older admins table."""
    have = {c["name"] for c in inspect(conn).get_columns("admins")}
    if "public_name" in have:
        return
    conn.execute(text("ALTER TABLE admins ADD COLUMN must_change_password BOOLEAN NOT NULL DEFAULT false"))
    conn.execute(text(f"ALTER TABLE admins ADD COLUMN temp_password_expires "
                      f"{'TIMESTAMP' if is_sqlite else 'TIMESTAMPTZ'}"))
    conn.execute(text("ALTER TABLE admins ADD COLUMN public_name VARCHAR(60)"))
    if not is_sqlite:  # shortcut: an old laptop SQLite file keeps the two-role check; delete it to get the new one
        conn.execute(text("ALTER TABLE admins DROP CONSTRAINT IF EXISTS admin_role"))
        conn.execute(text(f"ALTER TABLE admins ADD CONSTRAINT admin_role CHECK ({ROLE_CHECK})"))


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


# ---- Writes: every one checks `version`, bumps it, and leaves a row in audit_log ------------------------

class Conflict(Exception):
    """The row changed (or vanished) since the admin opened it."""


class Blocked(Exception):
    """The write would break a rule (still active, still has stalls, ...)."""


STALE = "Data ini sudah diubah admin lain. Muat ulang halaman lalu coba lagi."
TABLES = {t.name: t for t in (canteens, merchants, items, admins)}


def _pk(table: Table):
    return list(table.primary_key.columns)[0]


def _dump(value: Optional[Dict[str, Any]]) -> Optional[str]:
    return None if value is None else json.dumps(value, default=str, ensure_ascii=False)


def log_change(conn, user: str, action: str, table: Table, key: str, before, after) -> None:
    conn.execute(audit_log.insert(), {"at": _now(), "username": user, "action": action, "entity": table.name,
                                      "entity_id": key, "before": _dump(before), "after": _dump(after)})


# ---- Volunteer proposals: the same writes, recorded instead of run ------------------------------------

_PROPOSING: ContextVar[Optional[List[list]]] = ContextVar("proposing", default=None)
WIB = timezone(timedelta(hours=7), "WIB")


@contextmanager
def proposing(ops: List[list]):
    """Inside this block insert/update/remove/stamp append to `ops` and write nothing (checks still run)."""
    token = _PROPOSING.set(ops)
    try:
        yield ops
    finally:
        _PROPOSING.reset(token)


def _record(*op) -> bool:
    ops = _PROPOSING.get()
    if ops is None:
        return False
    ops.append(list(op))
    return True


def stamp(conn, merchant_id: str) -> None:
    """Record today (WIB) as the day the stall's data was checked. Not a form field, so no version bump."""
    if not _record("stamp", merchant_id):
        today = datetime.now(WIB).date().isoformat()
        conn.execute(sa_update(merchants).where(merchants.c.id == merchant_id).values(checked_at=today))


def replay(conn, ops: List[list], user: str) -> None:
    """Run a proposal's recorded writes, each still checking versions, as `user`."""
    for op in ops:
        kind, args = op[0], op[1:]
        if kind == "stamp":
            stamp(conn, args[0])
            continue
        if args[0] not in TABLES or args[0] == "admins":
            raise Blocked("Usulan ini menyentuh data yang tidak boleh diubah.")
        table = TABLES[args[0]]
        if kind == "insert":
            insert(conn, table, args[1], user)
        elif kind == "update":
            update(conn, table, args[1], args[2], args[3], user, args[4])
        elif kind == "remove":
            remove(conn, table, args[1], args[2], user)
        else:
            raise Blocked("Usulan ini rusak.")


def insert(conn, table: Table, values: Dict[str, Any], user: str) -> Dict[str, Any]:
    if _record("insert", table.name, values):
        return dict(values)
    conn.execute(table.insert(), values)
    after = row(conn, table, values[_pk(table).name])
    log_change(conn, user, "create", table, after[_pk(table).name], None, after)
    return after


def update(conn, table: Table, key: str, values: Dict[str, Any], expected_version: int, user: str,
           action: str = "update") -> Dict[str, Any]:
    before = row(conn, table, key)
    if before is None:
        raise Conflict("Data ini sudah dihapus admin lain.")
    if _PROPOSING.get() is not None:
        if before["version"] != int(expected_version):
            raise Conflict(STALE)
        _record("update", table.name, key, values, int(expected_version), action)
        return {**before, **values}
    done = conn.execute(sa_update(table).where(_pk(table) == key, table.c.version == int(expected_version))
                        .values(**values, version=table.c.version + 1, updated_at=_now()))
    if done.rowcount != 1:
        raise Conflict(STALE)
    after = row(conn, table, key)
    log_change(conn, user, action, table, key, before, after)
    return after


def set_active(conn, table: Table, key: str, active: bool, expected_version: int, user: str) -> Dict[str, Any]:
    return update(conn, table, key, {"is_active": bool(active)}, expected_version, user,
                  "activate" if active else "deactivate")


def _children(conn, table: Table, key: str) -> List[Dict[str, Any]]:
    child, fk = {"canteens": (merchants, merchants.c.canteen_id), "merchants": (items, items.c.merchant_id)}.get(
        table.name, (None, None))
    if child is None:
        return []
    return [dict(r) for r in conn.execute(select(child).where(fk == key)).mappings()]


def remove(conn, table: Table, key: str, expected_version: int, user: str) -> None:
    """Delete for good. Only inactive rows; a stall takes its menus along (kept in the log, so undo brings them back)."""
    before = row(conn, table, key)
    if before is None or before["version"] != int(expected_version):
        raise Conflict(STALE)
    if before["is_active"]:
        raise Blocked("Nonaktifkan dulu sebelum menghapus permanen.")
    kids = _children(conn, table, key)
    if table is canteens and kids:
        raise Blocked("Kantin ini masih punya stan. Pindahkan atau hapus stannya dulu.")
    if _record("remove", table.name, key, int(expected_version)):
        return
    if table is merchants:
        conn.execute(sa_delete(items).where(items.c.merchant_id == key))
        before = {**before, "_items": kids}
    conn.execute(sa_delete(table).where(_pk(table) == key))
    log_change(conn, user, "delete", table, key, before, None)


def _restorable(values: Dict[str, Any]) -> Dict[str, Any]:
    out = {k: v for k, v in values.items() if not k.startswith("_")}
    for col in ("created_at", "updated_at"):
        if isinstance(out.get(col), str):
            out[col] = datetime.fromisoformat(out[col])
    return out


def undo(conn, audit_id: int, user: str) -> None:
    """Put a row back the way one audit entry found it, if nobody changed it since."""
    entry = conn.execute(select(audit_log).where(audit_log.c.id == int(audit_id))).mappings().first()
    if entry is None or entry["entity"] not in TABLES or entry["entity"] == "admins":
        raise Blocked("Perubahan ini tidak bisa dibatalkan.")
    table, key = TABLES[entry["entity"]], entry["entity_id"]
    before = json.loads(entry["before"]) if entry["before"] else None
    after = json.loads(entry["after"]) if entry["after"] else None
    current = row(conn, table, key)
    if entry["action"] == "delete":
        if current is not None:
            raise Conflict("Data dengan ID ini sudah ada lagi.")
        parent = {"merchants": (canteens, "canteen_id"), "items": (merchants, "merchant_id")}.get(table.name)
        if parent and row(conn, parent[0], before[parent[1]]) is None:
            raise Blocked("Induknya sudah dihapus, jadi data ini tidak bisa dikembalikan.")
        conn.execute(table.insert(), _restorable(before))
        for it in before.get("_items", []):
            conn.execute(items.insert(), _restorable(it))
        log_change(conn, user, "create", table, key, None, row(conn, table, key))
        return
    if current is None or current["version"] != after["version"]:
        raise Conflict("Data ini sudah diubah lagi sesudahnya, jadi perubahan lama tidak bisa dibatalkan.")
    if entry["action"] == "create":
        if _children(conn, table, key):
            raise Blocked("Data ini sudah punya isi. Hapus isinya dulu.")
        conn.execute(sa_delete(table).where(_pk(table) == key))
        log_change(conn, user, "delete", table, key, current, None)
        return
    fields = {k: v for k, v in _restorable(before).items() if k not in ("id", "version", "created_at", "updated_at")}
    update(conn, table, key, fields, current["version"], user, "undo")


# ---- Admin accounts and the login limit ---------------------------------------------------------------

LOGIN_LIMIT = 5
LOGIN_WINDOW = timedelta(minutes=15)


def bootstrap_admins(conn, users: Dict[str, str]) -> None:
    """First run only: the accounts from ADMIN_USERS become owners. After that the table is the only source."""
    if users and conn.execute(select(admins.c.username).limit(1)).first() is None:
        for name, password_hash in users.items():
            conn.execute(admins.insert(), {"username": str(name).lower(), "password_hash": password_hash,
                                           "role": "owner", "created_at": _now()})


def login_blocked(conn, ip: str, own: int = 0) -> bool:
    """Counted per IP only: counting per name would let anyone lock an admin out from elsewhere."""
    since = _now() - LOGIN_WINDOW
    recent = select(func.count()).select_from(login_attempts).where(login_attempts.c.at >= since,
                                                                    login_attempts.c.ip == ip)
    return conn.execute(recent).scalar_one() >= LOGIN_LIMIT + own


def record_failed_login(conn, username: str, ip: str) -> None:
    conn.execute(login_attempts.insert(), {"username": username[:60], "ip": ip[:64], "at": _now()})
    conn.execute(sa_delete(login_attempts).where(login_attempts.c.at < _now() - timedelta(days=1)))


def clear_failed_logins(conn, ip: str) -> None:
    conn.execute(sa_delete(login_attempts).where(login_attempts.c.ip == ip))


def volunteer_board(conn, limit: int = 50) -> List[Dict[str, Any]]:
    """Volunteers who agreed to be shown (public_name set), most approved proposals first."""
    approved = func.count(proposals.c.id)
    query = (select(admins.c.public_name.label("name"), approved.label("approved"))
             .select_from(proposals.join(admins, proposals.c.author == admins.c.username))
             .where(proposals.c.status == "approved", admins.c.role == "kontributor", admins.c.is_active,
                    admins.c.public_name.is_not(None), admins.c.public_name != "")
             .group_by(admins.c.username, admins.c.public_name)
             .order_by(approved.desc(), admins.c.public_name).limit(limit))
    return [dict(r) for r in conn.execute(query).mappings()]


def active_owner_count(conn) -> int:
    return conn.execute(select(func.count()).select_from(admins)
                        .where(admins.c.role == "owner", admins.c.is_active)).scalar_one()
