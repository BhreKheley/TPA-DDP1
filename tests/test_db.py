"""Tests for the relational store in core/db.py (SQLite; the same SQL runs on Postgres)."""

import json
from pathlib import Path

import pytest
from sqlalchemy import delete, text, update
from sqlalchemy.exc import IntegrityError

from core.db import SqlStore, canteens, items
from core.loader import parse_merchants

REAL_DATA = Path(__file__).resolve().parent.parent / "data" / "merchants.json"


@pytest.fixture
def store(tmp_path):
    return SqlStore(f"sqlite:///{tmp_path / 't.db'}", REAL_DATA)


def test_seed_from_json_gives_the_same_public_data(store):
    expected = json.loads(REAL_DATA.read_text(encoding="utf-8"))
    assert parse_merchants(store.latest()) == parse_merchants(expected)


def test_seed_prefers_latest_data_versions_row(tmp_path):
    url = f"sqlite:///{tmp_path / 'old.db'}"
    data = json.loads(REAL_DATA.read_text(encoding="utf-8"))
    newer = json.loads(json.dumps(data))
    newer[0]["name"] = "Dari Produksi"
    newer[0]["map_query"] = "-6.36,106.82"
    seeded = SqlStore(url, REAL_DATA)
    with seeded.engine.begin() as conn:
        conn.execute(text("create table data_versions (id integer primary key, data text)"))
        conn.execute(text("insert into data_versions (id, data) values (1, :a), (2, :b)"),
                     {"a": json.dumps(data), "b": json.dumps(newer)})
    public = SqlStore(url, REAL_DATA).latest()
    assert public[0]["name"] == "Dari Produksi" and public[0]["map_query"] == "-6.36,106.82"


def test_inactive_canteen_hides_its_stalls_and_inactive_item_is_gone(store):
    store.latest()
    with store.engine.begin() as conn:
        conn.execute(update(canteens).where(canteens.c.id == "dallas").values(is_active=False))
        conn.execute(update(items).where(items.c.id == "fasilkom_food_01").values(is_active=False))
    public = store.latest()
    assert not any(m["canteen_id"] == "dallas" for m in public)
    assert "fasilkom_food_01" not in {i["id"] for m in public for i in m["items"]}


def test_stall_without_active_menu_is_hidden(store):
    store.latest()
    with store.engine.begin() as conn:
        conn.execute(update(items).where(items.c.merchant_id == "m_kansas_01").values(is_active=False))
    assert "m_kansas_01" not in {m["id"] for m in store.latest()}


def test_foreign_keys_restrict_deleting_a_canteen_with_stalls(store):
    store.latest()
    with pytest.raises(IntegrityError):
        with store.engine.begin() as conn:
            conn.execute(delete(canteens).where(canteens.c.id == "dallas"))


# ---- Task 2: versioned writes, disable, delete, undo -----------------------------------------

from core.db import Blocked, Conflict, audit_log, insert, merchants, remove, row, set_active, undo  # noqa: E402
from core.db import update as save  # noqa: E402


def _audit(conn):
    return [dict(r) for r in conn.execute(audit_log.select().order_by(audit_log.c.id)).mappings()]


def test_update_with_old_version_is_refused(store):
    with store.begin() as conn:
        save(conn, merchants, "m_dallas_01", {"name": "A"}, 1, "naisya")
        with pytest.raises(Conflict):
            save(conn, merchants, "m_dallas_01", {"name": "B"}, 1, "bhre")
        assert row(conn, merchants, "m_dallas_01")["name"] == "A"


def test_audit_records_who_and_both_sides(store):
    with store.begin() as conn:
        save(conn, merchants, "m_dallas_01", {"name": "Baru"}, 1, "naisya")
        entry = _audit(conn)[-1]
    assert (entry["username"], entry["action"], entry["entity"], entry["entity_id"]) == \
        ("naisya", "update", "merchants", "m_dallas_01")
    assert json.loads(entry["before"])["name"] != "Baru" and json.loads(entry["after"])["name"] == "Baru"


def test_remove_needs_inactive_first_and_canteen_needs_no_stalls(store):
    with store.begin() as conn:
        with pytest.raises(Blocked):
            remove(conn, items, "dallas_food_01", 1, "naisya")
        set_active(conn, canteens, "dallas", False, 1, "naisya")
        with pytest.raises(Blocked):
            remove(conn, canteens, "dallas", 2, "naisya")


def test_removing_a_stall_removes_its_items_and_undo_brings_them_back(store):
    with store.begin() as conn:
        count = len(conn.execute(items.select().where(items.c.merchant_id == "m_dallas_01")).all())
        set_active(conn, merchants, "m_dallas_01", False, 1, "naisya")
        remove(conn, merchants, "m_dallas_01", 2, "naisya")
        assert row(conn, merchants, "m_dallas_01") is None
        assert not conn.execute(items.select().where(items.c.merchant_id == "m_dallas_01")).all()
        undo(conn, _audit(conn)[-1]["id"], "bhre")
        assert row(conn, merchants, "m_dallas_01") is not None
        assert len(conn.execute(items.select().where(items.c.merchant_id == "m_dallas_01")).all()) == count


def test_undo_restores_before_and_refuses_after_newer_change(store):
    with store.begin() as conn:
        save(conn, items, "dallas_food_01", {"price": 20000}, 1, "naisya")
        first = _audit(conn)[-1]["id"]
        undo(conn, first, "bhre")
        assert row(conn, items, "dallas_food_01")["price"] == 16000
        save(conn, items, "dallas_food_01", {"price": 21000}, 3, "naisya")
        with pytest.raises(Conflict):
            undo(conn, first, "bhre")


def test_insert_logs_create_and_undo_removes_it(store):
    with store.begin() as conn:
        insert(conn, canteens, {"id": "baru", "name": "Kantin Baru", "faculty": "FH UI"}, "naisya")
        undo(conn, _audit(conn)[-1]["id"], "naisya")
        assert row(conn, canteens, "baru") is None


def test_first_requests_at_once_set_up_the_tables_once(tmp_path):
    import threading
    store = SqlStore(f"sqlite:///{tmp_path / 'race.db'}", REAL_DATA)
    barrier, errors = threading.Barrier(8), []

    def first_visit():
        barrier.wait()
        try:
            store.latest()
        except Exception as err:  # noqa: BLE001 - the test reports any failure
            errors.append(err)

    threads = [threading.Thread(target=first_visit) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    assert len(store.latest()) == len(json.loads(REAL_DATA.read_text(encoding="utf-8")))
