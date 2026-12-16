"""Volunteer (kontributor) accounts: every save becomes a proposal that an owner or editor approves."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import create_engine, inspect, text
from sqlalchemy import update as sa_update

from core.db import SqlStore, admins, items, proposals, row
from tests.test_admin import OTHER_PASSWORD, _post, admin_app, client, login, make_account, version  # noqa: F401

NEW = "password-relawan-99"


def volunteer(client, admin_app, name="relawan1", public_name=""):
    """Owner makes a volunteer account; returns a second client signed in as that volunteer, password changed."""
    login(client)
    _post(client, "/admin/accounts", username=name, role="kontributor", password=OTHER_PASSWORD,
          password2=OTHER_PASSWORD, public_name=public_name)
    other = admin_app.test_client()
    login(other, name, OTHER_PASSWORD)
    assert change_password(other).status_code == 302
    return other


def change_password(c):
    from tests.test_admin import csrf_from
    token = csrf_from(c.get("/admin/password").get_data(as_text=True))
    return c.post("/admin/password", data={"csrf_token": token, "current": OTHER_PASSWORD,
                                           "password": NEW, "password2": NEW})


def first_item(admin_app):
    with admin_app.store.begin() as conn:
        return dict(conn.execute(items.select().order_by(items.c.id).limit(1)).mappings().first())


def pending(admin_app):
    with admin_app.store.begin() as conn:
        return [dict(r) for r in conn.execute(proposals.select().where(proposals.c.status == "pending")).mappings()]


def test_volunteer_must_change_temporary_password_first(client, admin_app):
    login(client)
    make_account(client, "relawan1", "kontributor")
    other = admin_app.test_client()
    login(other, "relawan1", OTHER_PASSWORD)
    first = other.get("/admin/items")
    assert first.status_code == 302 and first.headers["Location"].endswith("/admin/password")
    change_password(other)
    assert other.get("/admin/items").status_code == 200


def test_expired_temporary_password_cannot_log_in(client, admin_app):
    login(client)
    make_account(client, "relawan1", "kontributor")
    with admin_app.store.begin() as conn:
        conn.execute(sa_update(admins).where(admins.c.username == "relawan1")
                     .values(temp_password_expires=datetime.now(timezone.utc) - timedelta(minutes=1)))
    response = login(admin_app.test_client(), "relawan1", OTHER_PASSWORD)
    assert response.status_code == 401 and "sudah lewat 3 hari" in response.get_data(as_text=True)


def test_volunteer_cannot_open_history_accounts_or_review(client, admin_app):
    other = volunteer(client, admin_app)
    assert other.get("/admin/history").status_code == 403
    assert other.get("/admin/accounts").status_code == 403
    assert other.get("/admin/export.json").status_code == 403
    assert _post(other, "/admin/usulan/1/approve").status_code == 403


def test_volunteer_edit_waits_for_approval_then_applies(client, admin_app):
    other = volunteer(client, admin_app)
    it = first_item(admin_app)
    response = _post(other, f"/admin/item/{it['id']}/active", active="0", version=it["version"])
    assert response.status_code == 302 and response.headers["Location"].endswith("/admin/usulan")
    assert row_of(admin_app, it["id"])["is_active"]  # nothing changed yet
    [p] = pending(admin_app)
    assert p["author"] == "relawan1" and it["name"] in p["summary"]
    assert it["name"] in client.get("/admin/usulan").get_data(as_text=True)
    assert _post(client, f"/admin/usulan/{p['id']}/approve").status_code == 302
    assert not row_of(admin_app, it["id"])["is_active"]
    assert pending(admin_app) == []
    assert "Disetujui" in other.get("/admin/usulan").get_data(as_text=True)


def test_rejected_proposal_changes_nothing_and_keeps_the_note(client, admin_app):
    other = volunteer(client, admin_app)
    it = first_item(admin_app)
    _post(other, f"/admin/item/{it['id']}/active", active="0", version=it["version"])
    [p] = pending(admin_app)
    _post(client, f"/admin/usulan/{p['id']}/reject", note="Fotonya belum ada")
    assert row_of(admin_app, it["id"])["is_active"]
    assert "Fotonya belum ada" in other.get("/admin/usulan?status=").get_data(as_text=True)


def test_approving_a_stale_proposal_is_refused(client, admin_app):
    other = volunteer(client, admin_app)
    it = first_item(admin_app)
    _post(other, f"/admin/item/{it['id']}/active", active="0", version=it["version"])
    _post(client, f"/admin/item/{it['id']}/active", active="0", version=it["version"])  # an editor changed it meanwhile
    [p] = pending(admin_app)
    page = client.post(f"/admin/usulan/{p['id']}/approve", data={"csrf_token": csrf(client)},
                       follow_redirects=True).get_data(as_text=True)
    assert "sudah diubah admin lain" in page
    assert len(pending(admin_app)) == 1


def test_volunteer_can_have_at_most_30_pending(client, admin_app):
    other = volunteer(client, admin_app)
    with admin_app.store.begin() as conn:
        for _ in range(30):
            conn.execute(proposals.insert(), {"at": datetime.now(timezone.utc), "author": "relawan1",
                                              "status": "pending", "summary": "x", "ops": "[]", "note": ""})
    it = first_item(admin_app)
    response = _post(other, f"/admin/item/{it['id']}/active", active="0", version=it["version"])
    assert response.status_code == 302 and "/admin/usulan" not in response.headers["Location"]
    assert len(pending(admin_app)) == 30


def test_board_shows_only_volunteers_who_agreed(client, admin_app):
    shown = volunteer(client, admin_app, "relawan1", public_name="Rara FIB")
    hidden = volunteer(client, admin_app, "relawan2")
    it = first_item(admin_app)
    _post(shown, f"/admin/item/{it['id']}/active", active="0", version=it["version"])
    _post(hidden, f"/admin/item/{it['id']}/active", active="0", version=it["version"])
    for p in pending(admin_app):
        _post(client, f"/admin/usulan/{p['id']}/approve")
    page = client.get("/relawan").get_data(as_text=True)
    assert "Rara FIB" in page and "1 usulan" in page and "relawan2" not in page


def test_board_page_works_without_a_database(monkeypatch):
    from app import create_app
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert create_app({"TESTING": True}).test_client().get("/relawan").status_code == 200


def test_old_admins_table_gets_the_new_columns(tmp_path):
    url = f"sqlite:///{tmp_path / 'old.db'}"
    with create_engine(url).begin() as conn:
        conn.execute(text("CREATE TABLE admins (username VARCHAR(60) PRIMARY KEY, password_hash TEXT NOT NULL, "
                          "role VARCHAR(10) NOT NULL, is_active BOOLEAN NOT NULL, created_at TIMESTAMP NOT NULL, "
                          "last_login_at TIMESTAMP)"))
    store = SqlStore(url, __import__("pathlib").Path("data/merchants.json"))
    with store.begin() as conn:
        cols = {c["name"] for c in inspect(conn).get_columns("admins")}
    assert {"must_change_password", "temp_password_expires", "public_name"} <= cols


def row_of(admin_app, key):
    with admin_app.store.begin() as conn:
        return row(conn, items, key)


def csrf(client):
    from tests.test_admin import csrf_from
    return csrf_from(client.get("/admin").get_data(as_text=True))


def test_stall_delete_proposal_names_its_menus(client, admin_app):
    other = volunteer(client, admin_app)
    with admin_app.store.begin() as conn:
        stall = dict(conn.execute(__import__("core.db", fromlist=["merchants"]).merchants.select().limit(1))
                     .mappings().first())
        n = len(conn.execute(items.select().where(items.c.merchant_id == stall["id"])).all())
    _post(client, f"/admin/merchant/{stall['id']}/active", active="0", version=stall["version"])
    _post(other, f"/admin/merchant/{stall['id']}/delete", version=stall["version"] + 1)
    [p] = pending(admin_app)
    assert p["summary"].endswith(f"beserta {n} menu")


def test_history_names_the_volunteer_behind_an_approved_change(client, admin_app):
    other = volunteer(client, admin_app)
    it = first_item(admin_app)
    _post(other, f"/admin/item/{it['id']}/active", active="0", version=it["version"])
    [p] = pending(admin_app)
    _post(client, f"/admin/usulan/{p['id']}/approve")
    assert "naisya (usulan relawan1)" in client.get("/admin/history").get_data(as_text=True)


def test_two_new_menus_for_one_stall_can_both_be_approved_and_show_their_price(client, admin_app):
    other = volunteer(client, admin_app)
    stall = first_item(admin_app)["merchant_id"]
    for name, price in (("Menu Satu", "12345"), ("Menu Dua", "13000")):
        _post(other, "/admin/item/new", merchant_id=stall, name=name, category="food", price=price,
              satisfaction_score="50", calories="")
    page = client.get("/admin/usulan").get_data(as_text=True)
    assert "12345" in page and "13000" in page
    for p in pending(admin_app):
        _post(client, f"/admin/usulan/{p['id']}/approve")
    assert pending(admin_app) == []


def test_promoting_a_volunteer_clears_the_temporary_password(client, admin_app):
    login(client)
    make_account(client, "relawan1", "kontributor")
    _post(client, "/admin/account/relawan1", role="editor", is_active="1")
    with admin_app.store.begin() as conn:
        account = row(conn, admins, "relawan1")
    assert not account["must_change_password"] and account["temp_password_expires"] is None


def test_login_attempt_is_recorded_before_the_password_is_checked(client, admin_app, monkeypatch):
    """Parallel guesses can only be limited if each one is already counted while it is being checked."""
    import app.admin as admin_module
    from core.db import login_attempts
    seen = []

    def spy(*_):
        with admin_app.store.begin() as conn:
            seen.append(len(conn.execute(login_attempts.select()).all()))
        return False

    monkeypatch.setattr(admin_module, "check_password_hash", spy)
    login(client)
    assert seen == [1]


def test_volunteer_login_does_not_reset_guesses_against_the_owner(client, admin_app):
    volunteer(client, admin_app)

    def guess(name, password):
        return login(admin_app.test_client(), name, password).status_code

    codes = []
    for _ in range(3):
        codes += [guess("naisya", "salah-salah-salah") for _ in range(4)]
        guess("relawan1", NEW)
    assert 429 in codes


def test_volunteer_dashboard_has_no_history(client, admin_app):
    other = volunteer(client, admin_app)
    assert "Perubahan terakhir" not in other.get("/admin").get_data(as_text=True)
    assert "Perubahan terakhir" in client.get("/admin").get_data(as_text=True)


def test_proposal_does_not_list_a_label_that_reads_the_same(client, admin_app):
    other = volunteer(client, admin_app)
    it = first_item(admin_app)
    with admin_app.store.begin() as conn:
        conn.execute(items.update().where(items.c.id == it["id"]).values(dietary_tags='["halal", "spicy"]'))
    _post(other, f"/admin/item/{it['id']}", name=it["name"], merchant_id=it["merchant_id"], category=it["category"],
          price=str(it["price"] + 500), satisfaction_score="70", calories="", description="", tags="spicy",
          version=it["version"])
    page = client.get("/admin/usulan").get_data(as_text=True)
    assert "Harga:" in page and "Label:" not in page
