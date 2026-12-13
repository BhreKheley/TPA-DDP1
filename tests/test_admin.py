"""Tests for the /admin dashboard on relational tables.

Each test gets its own SQLite file seeded from data/merchants.json, so the real data is never touched.
"""

import html as html_lib
import json
import re
from pathlib import Path

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from core.db import admins, canteens, items, merchants, row

REAL_DATA = Path(__file__).resolve().parent.parent / "data" / "merchants.json"
PASSWORD = "kantin-tes-123"
OTHER_PASSWORD = "stan-tes-4567"


@pytest.fixture
def admin_app(tmp_path, monkeypatch):
    monkeypatch.delenv("VERCEL", raising=False)
    users = json.dumps({"naisya": generate_password_hash(PASSWORD)})
    return create_app({"DATABASE_URL": f"sqlite:///{tmp_path / 'admin.db'}", "SECRET_KEY": "test-secret",
                       "ADMIN_USERS": users, "DATA_CACHE_SECONDS": 0})


@pytest.fixture
def client(admin_app):
    return admin_app.test_client()


def csrf_from(html):
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


def login(client, name="naisya", password=PASSWORD):
    token = csrf_from(client.get("/admin/login").get_data(as_text=True))
    return client.post("/admin/login", data={"username": name, "password": password, "csrf_token": token})


def _post(client, url, **extra):
    return client.post(url, data={"csrf_token": csrf_from(client.get("/admin").get_data(as_text=True)), **extra})


def version(app, table, key):
    with app.store.begin() as conn:
        return row(conn, table, key)["version"]


def public(app):
    return app.store.latest()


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
            chosen = re.search(r'<option value="([^"]*)"[^>]*selected', tag) or re.search(r'<option value="([^"]*)"', tag)
            fields[name] = html_lib.unescape(chosen.group(1)) if chosen else ""
        else:
            value = re.search(r'value="([^"]*)"', tag)
            fields[name] = html_lib.unescape(value.group(1)) if value else ""
    return fields


def make_account(client, name, role, password=OTHER_PASSWORD):
    return _post(client, "/admin/accounts", username=name, role=role, password=password, password2=password)


# ---- Masuk dan keamanan -----------------------------------------------------------------------

def test_admin_is_off_without_a_database(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    users = json.dumps({"naisya": generate_password_hash(PASSWORD)})
    app = create_app({"DATA_PATH": str(REAL_DATA), "SECRET_KEY": "x", "ADMIN_USERS": users})
    assert app.test_client().get("/admin").status_code == 404


def test_dashboard_requires_login(client):
    response = client.get("/admin")
    assert response.status_code == 302 and "/admin/login" in response.headers["Location"]


def test_wrong_password_is_rejected(client):
    assert login(client, password="salah-sekali-123").status_code == 401
    assert client.get("/admin").status_code == 302


def test_first_login_creates_owner_from_env(client, admin_app):
    assert login(client).status_code == 302
    html = client.get("/admin").get_data(as_text=True)
    assert "naisya" in html and "Menu per kategori" in html and "Akun admin" in html
    with admin_app.store.begin() as conn:
        assert row(conn, admins, "naisya")["role"] == "owner"


def test_post_without_csrf_token_is_refused(client):
    login(client)
    assert client.post("/admin/merchant/m_dallas_01", data={"name": "Diubah"}).status_code == 400


def test_sixth_wrong_password_is_blocked_even_if_right(client):
    for _ in range(5):
        assert login(client, password="salah-sekali-123").status_code == 401
    assert login(client).status_code == 429
    assert client.get("/admin").status_code == 302


def test_editor_cannot_open_accounts(client, admin_app):
    login(client)
    assert make_account(client, "bhre", "editor").status_code == 302
    editor = admin_app.test_client()
    assert login(editor, "bhre", OTHER_PASSWORD).status_code == 302
    assert editor.get("/admin/accounts").status_code == 403
    assert "Akun admin" not in editor.get("/admin").get_data(as_text=True)


def test_owner_cannot_change_own_role_or_disable_self(client):
    login(client)
    response = _post(client, "/admin/account/naisya", role="editor", is_active="1")
    assert response.status_code == 400 and "akunmu sendiri" in response.get_data(as_text=True)
    assert _post(client, "/admin/account/naisya", role="owner").status_code == 400


def test_disabled_account_is_logged_out_on_next_request(client, admin_app):
    login(client)
    make_account(client, "bhre", "owner")
    other = admin_app.test_client()
    login(other, "bhre", OTHER_PASSWORD)
    assert other.get("/admin").status_code == 200
    assert _post(client, "/admin/account/bhre", role="owner").status_code == 302  # is_active unticked
    assert other.get("/admin").status_code == 302
    assert login(other, "bhre", OTHER_PASSWORD).status_code == 401


def test_password_shorter_than_12_is_refused(client):
    login(client)
    response = make_account(client, "bhre", "editor", password="pendek")
    assert response.status_code == 400 and "minimal 12" in response.get_data(as_text=True)


def test_change_own_password(client, admin_app):
    login(client)
    new = "password-baru-99"
    assert _post(client, "/admin/password", current="salah-sekali-123", password=new, password2=new).status_code == 400
    assert _post(client, "/admin/password", current=PASSWORD, password=new, password2=new).status_code == 302
    fresh = admin_app.test_client()
    assert login(fresh, password=PASSWORD).status_code == 401
    assert login(fresh, password=new).status_code == 302


def test_password_reset_signs_out_sessions_made_with_the_old_password(client, admin_app):
    login(client)
    make_account(client, "bhre", "editor")
    stolen = admin_app.test_client()
    login(stolen, "bhre", OTHER_PASSWORD)
    assert stolen.get("/admin").status_code == 200
    new = "password-baru-99"
    reset = _post(client, "/admin/account/bhre", role="editor", is_active="1", password=new, password2=new)
    assert reset.status_code == 302
    assert stolen.get("/admin").status_code == 302
    assert _post(client, "/admin/password", current=PASSWORD, password=new, password2=new).status_code == 302
    assert client.get("/admin").status_code == 200  # the browser that changed it stays signed in


def test_wrong_passwords_from_elsewhere_do_not_lock_the_owner_out(admin_app):
    attacker, owner = admin_app.test_client(), admin_app.test_client()
    for _ in range(5):
        token = csrf_from(attacker.get("/admin/login").get_data(as_text=True))
        attacker.post("/admin/login", data={"username": "naisya", "password": "salah-sekali-123", "csrf_token": token},
                      environ_base={"REMOTE_ADDR": "203.0.113.9"})
    assert login(owner).status_code == 302


def test_admin_pages_cannot_be_framed_or_cached(client):
    login(client)
    response = client.get("/admin/items")
    assert response.headers["X-Frame-Options"] == "DENY" and response.headers["Cache-Control"] == "no-store"


def test_next_redirect_never_leaves_the_admin(client):
    login(client)
    response = _post(client, "/admin/item/dallas_food_01/toggle", version=1, next="//evil.example/admin")
    assert response.headers["Location"].endswith("/admin/items")


def test_admin_has_no_ask_pandu(client):
    login(client)
    assert "ask-pandu" not in client.get("/admin").get_data(as_text=True)
    assert "ask-pandu" not in client.get("/admin/login").get_data(as_text=True)


# ---- Kantin, stan, menu -----------------------------------------------------------------------

def test_every_admin_list_page_opens(client):
    login(client)
    for url in ("/admin", "/admin/canteens", "/admin/merchants", "/admin/items", "/admin/history",
                "/admin/accounts", "/admin/password", "/admin/canteen/dallas", "/admin/canteen/new",
                "/admin/merchant/m_dallas_01", "/admin/merchant/new", "/admin/item/dallas_food_01",
                "/admin/item/new", "/admin/items?status=inactive", "/admin/history?entity=items"):
        assert client.get(url).status_code == 200, url


def test_items_list_is_paginated(client):
    login(client)
    html = client.get("/admin/items").get_data(as_text=True)
    assert 'rel="next"' in html and html.count('class="lte-cell-name"') == 20


def test_toggle_marks_item_sold_out_and_stamps_the_stall(client, admin_app):
    login(client)
    assert _post(client, "/admin/item/dallas_food_01/toggle", version=1).status_code == 302
    item = next(i for m in public(admin_app) for i in m["items"] if i["id"] == "dallas_food_01")
    assert item["is_available"] is False
    with admin_app.store.begin() as conn:
        assert row(conn, merchants, "m_dallas_01")["checked_at"]


def test_disabling_a_canteen_hides_it_from_the_public_site(client, admin_app):
    login(client)
    assert _post(client, "/admin/canteen/dallas/active", active="0", version=1).status_code == 302
    assert not any(m.canteen_id == "dallas" for m in admin_app.get_merchants())
    _post(client, "/admin/canteen/dallas/active", active="1", version=2)
    assert any(m.canteen_id == "dallas" for m in admin_app.get_merchants())


def test_canteen_can_be_created_without_stalls(client, admin_app):
    login(client)
    response = _post(client, "/admin/canteen/new", name="Kantin Hukum", faculty="FH UI", map_query="", version=0)
    assert response.status_code == 302
    assert "Kantin Hukum" in client.get("/admin/canteens").get_data(as_text=True)
    with admin_app.store.begin() as conn:
        assert row(conn, canteens, "kantin_hukum")["faculty"] == "FH UI"


def test_canteen_name_must_stay_unique(client):
    login(client)
    fields = form_fields(client.get("/admin/canteen/kansas").get_data(as_text=True))
    fields["name"] = form_fields(client.get("/admin/canteen/dallas").get_data(as_text=True))["name"]
    response = client.post("/admin/canteen/kansas", data=fields)
    assert response.status_code == 400 and "sudah dipakai" in response.get_data(as_text=True)


def test_delete_button_only_for_inactive_rows(client, admin_app):
    login(client)
    assert "Hapus permanen" not in client.get("/admin/merchants").get_data(as_text=True)
    _post(client, "/admin/merchant/m_dallas_02/delete", version=1)
    with admin_app.store.begin() as conn:
        assert row(conn, merchants, "m_dallas_02") is not None  # still active, so not deleted
    _post(client, "/admin/merchant/m_dallas_02/active", active="0", version=1)
    assert client.get("/admin/merchants").get_data(as_text=True).count(">Hapus permanen<") == 1


def test_stale_form_is_refused(client):
    login(client)
    fields = form_fields(client.get("/admin/merchant/m_dallas_01").get_data(as_text=True))
    first = dict(fields, name="Diubah duluan")
    assert client.post("/admin/merchant/m_dallas_01", data=first).status_code == 302
    response = client.post("/admin/merchant/m_dallas_01", data=dict(fields, name="Diubah belakangan"))
    assert response.status_code == 400 and "admin lain" in response.get_data(as_text=True)


def test_item_moves_between_stalls(client, admin_app):
    login(client)
    fields = form_fields(client.get("/admin/item/dallas_food_01").get_data(as_text=True))
    assert client.post("/admin/item/dallas_food_01", data=dict(fields, merchant_id="m_kansas_01")).status_code == 302
    kansas = next(m for m in public(admin_app) if m["id"] == "m_kansas_01")
    assert "dallas_food_01" in {i["id"] for i in kansas["items"]}


def test_public_map_uses_admin_position(client, admin_app):
    login(client)
    fields = form_fields(client.get("/admin/canteen/dallas").get_data(as_text=True))
    client.post("/admin/canteen/dallas", data=dict(fields, map_query="-6.3601,106.8312"))
    assert {m.map_query for m in admin_app.get_merchants() if m.canteen_id == "dallas"} == {"-6.3601,106.8312"}


def test_invalid_price_is_shown_and_nothing_saved(client, admin_app):
    login(client)
    fields = form_fields(client.get("/admin/item/dallas_food_01").get_data(as_text=True))
    response = client.post("/admin/item/dallas_food_01", data=dict(fields, price="murah"))
    assert response.status_code == 400 and "Harga harus angka" in response.get_data(as_text=True)
    assert version(admin_app, items, "dallas_food_01") == 1


def test_new_stall_then_its_first_menu_shows_on_the_site(client, admin_app):
    login(client)
    response = _post(client, "/admin/merchant/new", name="Stan Baru", canteen_id="dallas", rating="4.2",
                     description="", version=0)
    assert "/admin/item/new?merchant=m_dallas" in response.headers["Location"]
    stall_id = response.headers["Location"].split("merchant=")[1]
    assert stall_id not in {m["id"] for m in public(admin_app)}  # no menu yet
    _post(client, "/admin/item/new", merchant_id=stall_id, name="Nasi Uduk", category="food", price="9000",
          satisfaction_score="80", calories="", description="", available="on", version=0)
    assert stall_id in {m["id"] for m in public(admin_app)}


def test_restock_merchant_marks_all_items_available(client, admin_app):
    login(client)
    _post(client, "/admin/item/dallas_food_01/toggle", version=1)
    _post(client, "/admin/merchant/m_dallas_01/restock")
    stall = next(m for m in public(admin_app) if m["id"] == "m_dallas_01")
    assert all(i["is_available"] for i in stall["items"])


# ---- Riwayat dan unduhan ----------------------------------------------------------------------

def _last_undo_url(client):
    return re.search(r'action="(/admin/history/\d+/undo)"', client.get("/admin/history").get_data(as_text=True)).group(1)


def test_history_lists_changes_and_undo_works(client, admin_app):
    login(client)
    _post(client, "/admin/merchant/m_dallas_02/active", active="0", version=1)
    _post(client, "/admin/merchant/m_dallas_02/delete", version=2)
    history = client.get("/admin/history").get_data(as_text=True)
    assert '<td data-label="Tindakan">Menghapus</td>' in history
    _post(client, _last_undo_url(client))
    with admin_app.store.begin() as conn:
        assert row(conn, merchants, "m_dallas_02") is not None
    menus = json.loads(REAL_DATA.read_text(encoding="utf-8"))
    count = len(next(m for m in menus if m["id"] == "m_dallas_02")["items"])
    with admin_app.store.begin() as conn:
        assert len(conn.execute(items.select().where(items.c.merchant_id == "m_dallas_02")).all()) == count


def test_undo_refused_after_newer_change(client, admin_app):
    login(client)
    _post(client, "/admin/item/dallas_food_01/toggle", version=1)
    first = _last_undo_url(client)
    _post(client, "/admin/item/dallas_food_01/toggle", version=2)
    response = _post(client, first)
    assert response.status_code == 302
    assert "sudah diubah lagi" in client.get("/admin").get_data(as_text=True)
    assert version(admin_app, items, "dallas_food_01") == 3


def test_dashboard_shows_recent_changes(client):
    login(client)
    _post(client, "/admin/item/dallas_food_01/toggle", version=1)
    html = client.get("/admin").get_data(as_text=True)
    assert "naisya mengubah menu" in html and 'class="lte-col-val tabular-nums">1<' in html


def test_export_json_matches_public_data(client, admin_app):
    login(client)
    assert json.loads(client.get("/admin/export.json").get_data(as_text=True)) == public(admin_app)


def test_export_csv_lists_every_menu_with_status(client):
    login(client)
    response = client.get("/admin/export.csv")
    assert "text/csv" in response.content_type
    body = response.get_data(as_text=True)
    assert body.startswith("canteen_id,canteen_name,faculty,canteen_active") and "Warung Penyetan Mas Brow" in body


# ---- Temuan review akhir ----------------------------------------------------------------------

def test_deleted_ids_are_never_reused_so_old_undo_cannot_hit_a_new_row(client, admin_app):
    login(client)
    menu = dict(merchant_id="m_dallas_01", category="food", price="9000", satisfaction_score="80", calories="",
                description="", available="on", version=0)
    first = _post(client, "/admin/item/new", name="Menu A", **menu)
    with admin_app.store.begin() as conn:
        a_id = conn.execute(items.select().where(items.c.name == "Menu A")).mappings().one()["id"]
    _post(client, f"/admin/item/{a_id}/active", active="0", version=1)
    _post(client, f"/admin/item/{a_id}/delete", version=2)
    _post(client, "/admin/item/new", name="Menu B", **menu)
    with admin_app.store.begin() as conn:
        b_id = conn.execute(items.select().where(items.c.name == "Menu B")).mappings().one()["id"]
    assert first.status_code == 302 and b_id != a_id


def test_canteen_called_new_does_not_take_the_new_form(client):
    login(client)
    _post(client, "/admin/canteen/new", name="New", faculty="FIB UI", map_query="", version=0)
    assert "Kantin baru" in client.get("/admin/canteen/new").get_data(as_text=True)


def test_undo_that_breaks_a_rule_shows_a_message_not_an_error_page(client, admin_app):
    login(client)
    _post(client, "/admin/canteen/new", name="Kantin Uji", faculty="FH UI", map_query="", version=0)
    _post(client, "/admin/canteen/kantin_uji/active", active="0", version=1)
    _post(client, "/admin/canteen/kantin_uji/delete", version=2)
    delete_undo = _last_undo_url(client)
    _post(client, "/admin/canteen/new", name="Kantin Uji", faculty="FH UI", map_query="", version=0)
    response = _post(client, delete_undo)
    assert response.status_code == 302
    assert "bentrok" in client.get("/admin").get_data(as_text=True)


def test_every_list_puts_each_field_in_its_own_column(client):
    login(client)
    _post(client, "/admin/item/dallas_food_01/toggle", version=1)  # so the history has a row
    expected = {"/admin/canteens": ["No.", "Nama kantin", "Fakultas", "Posisi peta", "Status", "Diubah (WIB)", "Aksi"],
                "/admin/merchants": ["No.", "Nama stan", "Kantin", "Status kantin", "Rating", "Diperiksa", "Aksi"],
                "/admin/items": ["No.", "Nama menu", "Stan · Kantin", "Harga", "Stok", "Status", "Aksi"],
                "/admin/history": ["No.", "Waktu (WIB)", "Admin", "Tindakan", "Jenis data", "Nama", "Aksi"],
                "/admin/accounts": ["No.", "Nama akun", "Peran", "Dibuat (WIB)", "Terakhir masuk (WIB)"]}
    for url, columns in expected.items():
        html = client.get(url).get_data(as_text=True)
        heads = re.findall(r'<th scope="col"[^>]*>([^<]+)</th>', html)
        assert set(columns) <= set(heads) and "ID" not in heads and "#" not in heads, (url, heads)
        assert "lte-menu" in html and (url == "/admin/accounts" or (">Cari<" in html and ">Reset<" in html)), url
        first_row = re.search(r"<tbody>\s*<tr[^>]*>(.*?)</tr>", html, re.S).group(1)
        assert first_row.count("<td") == len(heads), url


def test_lists_show_the_chosen_number_of_rows(client):
    login(client)
    html = client.get("/admin/items?per=10").get_data(as_text=True)
    assert "Menampilkan 1-10 dari 54 menu" in html and '<option value="10" selected>' in html
    assert "Menampilkan 1-20 dari 54 menu" in client.get("/admin/items?per=7").get_data(as_text=True)


def test_stock_filters_find_sold_out_menus_and_stalls(client):
    login(client)
    _post(client, "/admin/item/dallas_food_01/toggle", version=1)
    soldout = client.get("/admin/items?stock=soldout").get_data(as_text=True)
    assert soldout.count('class="lte-cell-name"') == soldout.count("is-off\">Tidak dijual<") >= 1
    stalls = client.get("/admin/merchants?stock=soldout").get_data(as_text=True)
    assert "Warung Penyetan Mas Brow" in stalls and "Semua tersedia" not in stalls


def test_saving_a_menu_keeps_halal_and_vegetarian_it_no_longer_shows(client, admin_app):
    login(client)
    with admin_app.store.begin() as conn:
        conn.execute(items.update().where(items.c.id == "dallas_food_01").values(dietary_tags='["halal", "spicy"]'))
    form = client.get("/admin/item/dallas_food_01").get_data(as_text=True)
    assert ">Halal<" not in form and ">Vegetarian<" not in form
    _post(client, "/admin/item/dallas_food_01", merchant_id="m_dallas_01", name="Nasi Uji", category="food",
          price="9000", satisfaction_score="80", calories="", description="", tags=["halal", "non-spicy"],
          available="on", version=1)
    with admin_app.store.begin() as conn:
        saved = conn.execute(items.select().where(items.c.id == "dallas_food_01")).mappings().one()
    assert json.loads(saved["dietary_tags"]) == ["halal", "non-spicy"] and saved["name"] == "Nasi Uji"


def test_times_show_in_wib_with_indonesian_months():
    from datetime import datetime, timezone
    from app import waktu
    assert waktu(datetime(2026, 12, 9, 17, 30)) == "10 Des 2026, 00:30"
    assert waktu(datetime(2026, 12, 9, 9, 4, tzinfo=timezone.utc)) == "9 Des 2026, 16:04"
    assert waktu(None) == "-"


def test_add_account_form_is_its_own_page_for_owners_only(client, admin_app):
    login(client)
    page = client.get("/admin/accounts/new").get_data(as_text=True)
    assert 'action="/admin/accounts"' in page and "Tambah akun" in page
    bad = _post(client, "/admin/accounts", username="X!", role="editor", password="short", password2="short")
    assert bad.status_code == 400 and "Nama akun 3-60" in bad.get_data(as_text=True)
