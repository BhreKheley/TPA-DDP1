"""Tests for the /admin data dashboard.

They run against the file store (no DATABASE_URL): a copy of data/merchants.json
in a temp folder, so the real data file is never touched.
"""

import html as html_lib
import json
import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from werkzeug.security import generate_password_hash

from app import create_app

REAL_DATA = Path(__file__).resolve().parent.parent / "data" / "merchants.json"
PASSWORD = "kantin-tes-123"


@pytest.fixture
def data_file(tmp_path):
    path = tmp_path / "merchants.json"
    shutil.copy(REAL_DATA, path)
    return path


@pytest.fixture
def admin_app(data_file, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("VERCEL", raising=False)
    users = json.dumps({"naisya": generate_password_hash(PASSWORD)})
    return create_app({
        "DATA_PATH": str(data_file),
        "SECRET_KEY": "test-secret",
        "ADMIN_USERS": users,
        "DATA_CACHE_SECONDS": 0,
    })


@pytest.fixture
def client(admin_app):
    return admin_app.test_client()


def csrf_from(html):
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


def login(client, password=PASSWORD):
    token = csrf_from(client.get("/admin/login").get_data(as_text=True))
    return client.post("/admin/login", data={"username": "naisya", "password": password, "csrf_token": token})


def test_admin_is_off_without_admin_users(data_file):
    app = create_app({"DATA_PATH": str(data_file), "SECRET_KEY": "x"})
    assert app.test_client().get("/admin").status_code == 404


def test_admin_is_off_on_vercel_without_a_database(data_file, monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    users = json.dumps({"naisya": generate_password_hash(PASSWORD)})
    app = create_app({"DATA_PATH": str(data_file), "SECRET_KEY": "x", "ADMIN_USERS": users})
    assert app.test_client().get("/admin").status_code == 404


def test_dashboard_requires_login(client):
    response = client.get("/admin")
    assert response.status_code == 302
    assert "/admin/login" in response.headers["Location"]


def test_wrong_password_is_rejected(client):
    response = login(client, password="salah")
    assert response.status_code == 401
    assert client.get("/admin").status_code == 302


def test_login_opens_the_dashboard(client):
    assert login(client).status_code == 302
    html = client.get("/admin").get_data(as_text=True)
    assert "naisya" in html and "Menu per kategori" in html
    assert "Warung Penyetan Mas Brow" in client.get("/admin/merchants").get_data(as_text=True)


def test_post_without_csrf_token_is_refused(client):
    login(client)
    response = client.post("/admin/merchant/m_dallas_01", data={"name": "Diubah"})
    assert response.status_code == 400


def test_toggle_marks_item_sold_out_on_the_public_site(client, data_file):
    login(client)
    token = csrf_from(client.get("/admin").get_data(as_text=True))
    response = client.post("/admin/item/m_dallas_01/dallas_food_01/toggle", data={"csrf_token": token})
    assert response.status_code == 302
    saved = json.loads(data_file.read_text(encoding="utf-8"))
    item = next(i for m in saved if m["id"] == "m_dallas_01" for i in m["items"] if i["id"] == "dallas_food_01")
    assert item["is_available"] is False
    assert "habis" in client.get("/merchants").get_data(as_text=True)


def test_edit_merchant_adds_a_menu_item(client, data_file):
    login(client)
    page = client.get("/admin/merchant/m_dallas_01").get_data(as_text=True)
    form = form_fields(page)
    blank = next(i for i in range(50) if f"items-{i}-name" in form and not form[f"items-{i}-name"])
    form[f"items-{blank}-name"] = "Es Kelapa Muda"
    form[f"items-{blank}-category"] = "beverage"
    form[f"items-{blank}-price"] = "6.000"
    form[f"items-{blank}-satisfaction_score"] = "70"
    response = client.post("/admin/merchant/m_dallas_01", data=form)
    assert response.status_code == 302
    saved = json.loads(data_file.read_text(encoding="utf-8"))
    names = {i["name"]: i for m in saved if m["id"] == "m_dallas_01" for i in m["items"]}
    assert names["Es Kelapa Muda"]["price"] == 6000
    assert "Es Kelapa Muda" in client.get("/merchants").get_data(as_text=True)


def test_saving_unchanged_form_keeps_every_field(client, data_file):
    before = {m["id"]: m for m in json.loads(data_file.read_text(encoding="utf-8"))}
    login(client)
    for merchant_id in before:
        form = form_fields(client.get(f"/admin/merchant/{merchant_id}").get_data(as_text=True))
        assert client.post(f"/admin/merchant/{merchant_id}", data=form).status_code == 302
    after = {m["id"]: m for m in json.loads(data_file.read_text(encoding="utf-8"))}
    for merchant_id, merchant in before.items():
        for key in ("name", "canteen_id", "canteen_name", "faculty", "rating", "description"):
            assert after[merchant_id][key] == merchant[key], (merchant_id, key)
        old_items = {i["id"]: i for i in merchant["items"]}
        new_items = {i["id"]: i for i in after[merchant_id]["items"]}
        assert old_items.keys() == new_items.keys()
        for item_id, item in old_items.items():
            for key in ("name", "category", "price", "satisfaction_score", "calories", "description", "is_available"):
                assert new_items[item_id].get(key) == item.get(key), (item_id, key)
            assert sorted(new_items[item_id]["dietary_tags"]) == sorted(item["dietary_tags"]), item_id


def test_invalid_price_is_shown_and_nothing_is_saved(client, data_file):
    before = data_file.read_text(encoding="utf-8")
    login(client)
    form = form_fields(client.get("/admin/merchant/m_dallas_01").get_data(as_text=True))
    form["items-0-price"] = "-500"
    response = client.post("/admin/merchant/m_dallas_01", data=form)
    assert response.status_code == 400
    assert "harga" in response.get_data(as_text=True).lower()
    assert data_file.read_text(encoding="utf-8") == before


def test_new_merchant_in_an_existing_canteen(client, data_file):
    login(client)
    form = form_fields(client.get("/admin/merchant/new").get_data(as_text=True))
    form.update({
        "name": "Kedai Tes Baru",
        "canteen_id": "kansas",
        "rating": "4.2",
        "items-0-name": "Nasi Uduk",
        "items-0-category": "food",
        "items-0-price": "10000",
        "items-0-satisfaction_score": "75",
    })
    assert client.post("/admin/merchant/new", data=form).status_code == 302
    saved = json.loads(data_file.read_text(encoding="utf-8"))
    merchant = next(m for m in saved if m["name"] == "Kedai Tes Baru")
    assert merchant["canteen_name"] == "Kansas (Kantin Sastra)"
    assert len({m["id"] for m in saved}) == len(saved), "merchant ids stay unique"


def _new_stall_form(client, **extra):
    form = form_fields(client.get("/admin/merchant/new").get_data(as_text=True))
    form.update({
        "name": "Kedai Tes Baru",
        "canteen_id": "kansas",
        "rating": "4.2",
        "items-0-name": "Nasi Uduk",
        "items-0-category": "food",
        "items-0-price": "10000",
        "items-0-satisfaction_score": "75",
    }, **extra)
    return form


def test_two_admins_adding_a_stall_at_once_never_erase_each_other(client, admin_app, data_file):
    """Admin lain keburu menyimpan stan baru dengan ID yang sama: simpanan kedua ditolak, bukan menimpa."""
    login(client)
    form = _new_stall_form(client)
    store = admin_app.store
    real_update = store.update

    def racing_update(change, author, note):
        def other_admin_first(current):
            taken = {m["id"] for m in current}
            n = 1
            while f"m_kansas_{n}" in taken:
                n += 1
            rival = dict(current[0], id=f"m_kansas_{n}", name="Stan Admin Lain", items=[
                dict(current[0]["items"][0], id="rival_item_1")])
            return change(current + [rival])
        store.update = real_update
        return real_update(other_admin_first, author, note)

    store.update = racing_update
    assert client.post("/admin/merchant/new", data=form).status_code == 400
    saved = json.loads(data_file.read_text(encoding="utf-8"))
    assert not any(m["name"] == "Stan Admin Lain" for m in saved), "nothing was saved"
    assert client.post("/admin/merchant/new", data=_new_stall_form(client)).status_code == 302


def test_new_canteen_cannot_reuse_an_existing_canteen_id(client, data_file):
    login(client)
    before = data_file.read_text(encoding="utf-8")
    form = _new_stall_form(client, canteen_id="__new__", new_canteen_name="Kansas", new_faculty="FIB UI")
    response = client.post("/admin/merchant/new", data=form)
    assert response.status_code == 400
    assert "sudah ada" in response.get_data(as_text=True)
    assert data_file.read_text(encoding="utf-8") == before


def test_restock_merchant_marks_all_items_available(client, data_file):
    login(client)
    token = csrf_from(client.get("/admin").get_data(as_text=True))
    client.post("/admin/item/m_dallas_01/dallas_food_01/toggle", data={"csrf_token": token})
    saved_mid = json.loads(data_file.read_text(encoding="utf-8"))
    item_mid = next(
        i for m in saved_mid if m["id"] == "m_dallas_01"
        for i in m["items"] if i["id"] == "dallas_food_01"
    )
    assert item_mid["is_available"] is False

    token = csrf_from(client.get("/admin").get_data(as_text=True))
    res = client.post("/admin/merchant/m_dallas_01/restock", data={"csrf_token": token})
    assert res.status_code == 302
    saved_after = json.loads(data_file.read_text(encoding="utf-8"))
    merchant_after = next(m for m in saved_after if m["id"] == "m_dallas_01")
    assert all(i["is_available"] is True for i in merchant_after["items"])


def _saved(data_file):
    return {m["id"]: m for m in json.loads(data_file.read_text(encoding="utf-8"))}


def _wib_today():
    return datetime.now(timezone(timedelta(hours=7))).date().isoformat()


def test_toggle_stamps_checked_at(client, data_file):
    login(client)
    token = csrf_from(client.get("/admin").get_data(as_text=True))
    client.post("/admin/item/m_dallas_01/dallas_food_01/toggle", data={"csrf_token": token})
    saved = _saved(data_file)
    assert saved["m_dallas_01"]["checked_at"] == _wib_today()
    assert "checked_at" not in saved["m_fasilkom_01"]


def test_form_save_and_restock_stamp_checked_at(client, data_file):
    login(client)
    form = form_fields(client.get("/admin/merchant/m_dallas_01").get_data(as_text=True))
    client.post("/admin/merchant/m_dallas_01", data=form)
    assert _saved(data_file)["m_dallas_01"]["checked_at"] == _wib_today()

    token = csrf_from(client.get("/admin").get_data(as_text=True))
    client.post("/admin/merchant/m_fasilkom_01/restock", data={"csrf_token": token})
    assert _saved(data_file)["m_fasilkom_01"]["checked_at"] == _wib_today()


def test_restore_keeps_old_dates(client, admin_app, data_file, monkeypatch):
    # The file store keeps no history, so hand the restore route an old snapshot.
    old = json.loads(data_file.read_text(encoding="utf-8"))
    monkeypatch.setattr(admin_app.store, "version", lambda version_id: old)
    login(client)
    token = csrf_from(client.get("/admin").get_data(as_text=True))
    client.post("/admin/item/m_dallas_01/dallas_food_01/toggle", data={"csrf_token": token})
    assert "checked_at" in _saved(data_file)["m_dallas_01"]

    token = csrf_from(client.get("/admin").get_data(as_text=True))
    response = client.post("/admin/versions/1/restore", data={"csrf_token": token})
    assert response.status_code == 302
    assert "checked_at" not in _saved(data_file)["m_dallas_01"]


def test_export_csv_returns_menu_rows(client):
    login(client)
    res = client.get("/admin/export.csv")
    assert res.status_code == 200
    assert "text/csv" in res.content_type
    body = res.get_data(as_text=True)
    assert "canteen_id,canteen_name,faculty" in body
    assert "Warung Penyetan Mas Brow" in body


def form_fields(html):
    """Collect the values a browser would submit from the first admin form on the page."""
    form = re.search(r'<form[^>]*class="admin-form[^"]*"[^>]*>(.*?)</form>', html, re.S).group(1)
    fields = {}
    for tag in re.findall(r"<input[^>]*>|<select[^>]*>.*?</select>|<textarea[^>]*>.*?</textarea>", form, re.S):
        name = re.search(r'name="([^"]+)"', tag)
        if not name:
            continue
        name = name.group(1)
        if 'type="checkbox"' in tag:
            if "checked" in tag:
                value = re.search(r'value="([^"]*)"', tag)
                fields.setdefault(name, []).append(html_lib.unescape(value.group(1)) if value else "on")
            continue
        if tag.startswith("<select"):
            # Like a browser: the selected option, else the first one
            chosen = re.search(r'<option value="([^"]*)"[^>]*selected', tag) or re.search(r'<option value="([^"]*)"', tag)
            fields[name] = html_lib.unescape(chosen.group(1)) if chosen else ""
        elif tag.startswith("<textarea"):
            fields[name] = html_lib.unescape(re.search(r">(.*?)</textarea>", tag, re.S).group(1))
        else:
            value = re.search(r'value="([^"]*)"', tag)
            fields[name] = html_lib.unescape(value.group(1)) if value else ""
    return fields


def test_admin_has_no_ask_pandu(client):
    login(client)
    assert "ask-pandu" not in client.get("/admin").get_data(as_text=True)
    assert "ask-pandu" not in client.get("/admin/login").get_data(as_text=True)


def _post(client, url, **extra):
    return client.post(url, data={"csrf_token": csrf_from(client.get("/admin").get_data(as_text=True)), **extra})


def test_every_admin_list_page_opens(client):
    login(client)
    for url in ["/admin/canteens", "/admin/merchants?canteen=dallas", "/admin/items?status=soldout&page=9",
                "/admin/history", "/admin/canteen/dallas", "/admin/item/m_dallas_01/dallas_food_01",
                "/admin/item/m_dallas_01/new", "/admin/merchant/new?canteen=dallas"]:
        assert client.get(url).status_code == 200, url
    assert client.get("/admin/canteen/nope").status_code == 404
    assert client.get("/admin/item/m_dallas_01/nope").status_code == 404


def test_items_list_is_paginated(client):
    login(client)
    first = client.get("/admin/items").get_data(as_text=True)
    assert 'aria-current="page">1<' in first and "page=2" in first
    assert first.count('class="lte-cell-name"') == 20


def test_editing_a_canteen_renames_it_in_every_stall_and_moves_the_map(client, data_file):
    login(client)
    form = form_fields(client.get("/admin/canteen/dallas").get_data(as_text=True))
    form.update(name="Dallas Baru", map_query="-6.3646,106.8277")
    assert client.post("/admin/canteen/dallas", data=form).status_code == 302
    dallas = [m for m in _saved(data_file).values() if m["canteen_id"] == "dallas"]
    assert len(dallas) > 1 and all(m["canteen_name"] == "Dallas Baru" for m in dallas)
    assert all(m["map_query"] == "-6.3646,106.8277" for m in dallas)
    assert "-6.3646%2C106.8277" in client.get("/merchants?canteen=dallas").get_data(as_text=True)


def test_a_form_opened_before_another_admin_saved_is_refused(client, data_file):
    login(client)
    form = form_fields(client.get("/admin/merchant/m_dallas_01").get_data(as_text=True))
    _post(client, "/admin/item/m_dallas_01/dallas_food_01/toggle")
    form["name"] = "Nama Lama Menimpa"
    response = client.post("/admin/merchant/m_dallas_01", data=form)
    assert response.status_code == 400 and "admin lain" in response.get_data(as_text=True)
    assert _saved(data_file)["m_dallas_01"]["name"] != "Nama Lama Menimpa"


def test_canteen_name_must_stay_unique(client):
    login(client)
    form = form_fields(client.get("/admin/canteen/dallas").get_data(as_text=True))
    form["name"] = form_fields(client.get("/admin/canteen/fasilkom").get_data(as_text=True))["name"]
    assert client.post("/admin/canteen/dallas", data=form).status_code == 400


def test_item_can_be_added_moved_and_deleted(client, data_file):
    login(client)
    form = form_fields(client.get("/admin/item/m_dallas_01/new").get_data(as_text=True))
    form.update(name="Es Jeruk", category="beverage", price="5000", satisfaction_score="80")
    assert client.post("/admin/item/m_dallas_01/new", data=form).status_code == 302
    new = next(i for i in _saved(data_file)["m_dallas_01"]["items"] if i["name"] == "Es Jeruk")

    form = form_fields(client.get(f"/admin/item/m_dallas_01/{new['id']}").get_data(as_text=True))
    form["merchant_id"] = "m_fasilkom_01"
    assert client.post(f"/admin/item/m_dallas_01/{new['id']}", data=form).status_code == 302
    saved = _saved(data_file)
    assert new["id"] in {i["id"] for i in saved["m_fasilkom_01"]["items"]}
    assert new["id"] not in {i["id"] for i in saved["m_dallas_01"]["items"]}

    _post(client, f"/admin/item/m_fasilkom_01/{new['id']}/delete")
    assert new["id"] not in {i["id"] for i in _saved(data_file)["m_fasilkom_01"]["items"]}


def test_last_menu_of_a_stall_cannot_be_deleted(client, data_file):
    login(client)
    items = _saved(data_file)["m_dallas_01"]["items"]
    for it in items[:-1]:
        _post(client, f"/admin/item/m_dallas_01/{it['id']}/delete")
    _post(client, f"/admin/item/m_dallas_01/{items[-1]['id']}/delete")
    assert len(_saved(data_file)["m_dallas_01"]["items"]) == 1


def test_deleting_a_canteen_removes_its_stalls_only(client, data_file):
    login(client)
    before = _saved(data_file)
    _post(client, "/admin/canteen/dallas/delete")
    after = _saved(data_file)
    assert not any(m["canteen_id"] == "dallas" for m in after.values())
    assert len(after) == len(before) - sum(m["canteen_id"] == "dallas" for m in before.values())


def test_next_redirect_never_leaves_the_admin(client):
    login(client)
    response = _post(client, "/admin/item/m_dallas_01/dallas_food_01/toggle", next="//evil.example/admin")
    assert response.headers["Location"].endswith("/admin/items")


def test_admin_pages_cannot_be_framed_or_cached(client):
    login(client)
    response = client.get("/admin/items")
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Cache-Control"] == "no-store"


def test_new_canteen_with_map_and_delete_from_its_edit_page(client, data_file):
    login(client)
    form = form_fields(client.get("/admin/merchant/new?canteen=__new__").get_data(as_text=True))
    form.update({"name": "Stan Perdana", "canteen_id": "__new__", "new_canteen_name": "Kantin Baru Uji",
                 "new_faculty": "FIB UI", "new_map_query": "-6.36,106.82", "rating": "4",
                 "items-0-name": "Teh", "items-0-category": "beverage", "items-0-price": "3000",
                 "items-0-satisfaction_score": "70"})
    assert client.post("/admin/merchant/new", data=form).status_code == 302
    stall = next(m for m in _saved(data_file).values() if m["canteen_name"] == "Kantin Baru Uji")
    assert stall["map_query"] == "-6.36,106.82"

    response = _post(client, f"/admin/canteen/{stall['canteen_id']}/delete", next=f"/admin/canteen/{stall['canteen_id']}")
    assert response.headers["Location"].endswith("/admin/canteens"), "never back to a page that is gone"
    assert stall["id"] not in _saved(data_file)


def test_new_canteen_fields_survive_a_form_error(client):
    login(client)
    form = form_fields(client.get("/admin/merchant/new?canteen=__new__").get_data(as_text=True))
    form.update({"canteen_id": "__new__", "new_canteen_name": "Kantin Ketikan", "new_faculty": "FH UI"})
    html = client.post("/admin/merchant/new", data=form).get_data(as_text=True)
    assert 'value="Kantin Ketikan"' in html and '<option value="__new__" selected' in html
