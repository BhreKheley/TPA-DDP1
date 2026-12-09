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
