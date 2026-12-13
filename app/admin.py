"""Admin dashboard for the canteen data (/admin): login, accounts, summary, history and downloads.

Only the team uses it; visitors never log in. It is switched off (404) unless SECRET_KEY and
DATABASE_URL are set (on a laptop: DATABASE_URL=sqlite:///instance/maksi.db). On the very first
login the accounts in ADMIN_USERS (JSON of name -> password hash) become owners; after that the
admins table is the only source and owners manage accounts from the dashboard.
The canteen, stall and menu pages live in app/admin_data.py.
"""

import csv
import hmac
import io
import json
import re
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Any, Dict, List

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy import func, select
from sqlalchemy import update as sa_update
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app import WIB
from core.db import (
    Blocked, Conflict, SqlStore, active_owner_count, admins, audit_log, bootstrap_admins, canteens,
    clear_failed_logins, items, log_change, login_blocked, merchants, public_data, record_failed_login, row,
    undo,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

CATEGORIES = [("food", "Makanan"), ("beverage", "Minuman"), ("snack", "Camilan")]
TAGS = [("spicy", "Pedas"), ("non-spicy", "Tidak pedas")]
DIET_TAGS = [("halal", "Halal"), ("vegetarian", "Vegetarian")]  # the home page filters on these
ROLES = [("owner", "Pemilik"), ("editor", "Editor"), ("kontributor", "Kontributor (relawan)")]
TEMP_PASSWORD_DAYS = 3
# Pages a volunteer may open besides the canteen, stall and menu pages (where every save becomes a proposal).
KONTRIBUTOR_PAGES = {"admin.dashboard", "admin.password", "admin.logout"}
PER_PAGE = 20
PER_PAGE_CHOICES = (10, 20, 50, 100)
MIN_PASSWORD = 12
USERNAME = re.compile(r"^[a-z0-9_.-]{3,60}$")
PRICE_BINS = [(0, 5000, "< 5rb"), (5000, 10000, "5-10rb"), (10000, 15000, "10-15rb"),
              (15000, 20000, "15-20rb"), (20000, 25000, "20-25rb"), (25000, None, "25rb+")]
CHART_COLORS = ["var(--yellow)", "var(--ink)", "var(--bad)"]
ACTIONS = {"create": "menambah", "update": "mengubah", "activate": "mengaktifkan", "deactivate": "menonaktifkan",
           "delete": "menghapus", "undo": "membatalkan perubahan pada"}
ENTITIES = {"canteens": "kantin", "merchants": "stan", "items": "menu", "admins": "akun"}
LISTS = {"/admin", "/admin/canteens", "/admin/merchants", "/admin/items", "/admin/history", "/admin/accounts"}
# Compared against when a name is unknown, so a wrong name takes as long as a wrong password.
_DUMMY_HASH = generate_password_hash(secrets.token_hex(16))


def _env_users() -> Dict[str, str]:
    try:
        users = json.loads(current_app.config.get("ADMIN_USERS") or "{}")
    except ValueError:
        return {}
    return {str(k).lower(): v for k, v in users.items()} if isinstance(users, dict) else {}


def _csrf_token() -> str:
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def db():
    """One transaction on the app's database."""
    return current_app.store.begin()


@admin_bp.context_processor
def _template_helpers():
    admin = getattr(g, "admin", None) or {}
    return {"csrf_token": _csrf_token, "admin_user": admin.get("username"), "admin_role": admin.get("role")}


@admin_bp.before_request
def _guard():
    if not current_app.config.get("SECRET_KEY") or not isinstance(current_app.store, SqlStore):
        abort(404)
    if request.method == "POST":
        expected = session.get("csrf_token", "")
        if not expected or not hmac.compare_digest(expected, request.form.get("csrf_token", "")):
            abort(400)
    if request.endpoint == "admin.login":
        return None
    name = session.get("admin_user")
    account = None
    if name:
        with db() as conn:
            account = row(conn, admins, name)
    if account is None or not account["is_active"] or session.get("pw") != _pw_mark(account):
        # Read every request, so a disabled account, a new role or a new password takes effect at once.
        session.clear()
        return redirect(url_for("admin.login"))
    g.admin = {"username": account["username"], "role": account["role"]}
    if account["role"] == "kontributor" and request.endpoint not in KONTRIBUTOR_PAGES \
            and getattr(current_app.view_functions.get(request.endpoint), "__module__", "") != "app.admin_data":
        abort(403)
    if account["must_change_password"] and request.endpoint not in ("admin.password", "admin.logout"):
        flash("Ganti password sementaramu dulu sebelum mulai.")
        return redirect(url_for("admin.password"))
    return None


def _temp_password(role: str) -> Dict[str, Any]:
    """A password an owner sets for a volunteer is temporary: changed at first login, void after 3 days."""
    if role != "kontributor":
        return {"must_change_password": False, "temp_password_expires": None}
    return {"must_change_password": True,
            "temp_password_expires": datetime.now(timezone.utc) + timedelta(days=TEMP_PASSWORD_DAYS)}


def _expired(account: Dict[str, Any]) -> bool:
    ends = account.get("temp_password_expires")
    if not account.get("must_change_password") or ends is None:
        return False
    return (ends if ends.tzinfo else ends.replace(tzinfo=timezone.utc)) < datetime.now(timezone.utc)


@admin_bp.after_request
def _no_framing(response):
    # Admin pages hold delete buttons and live data: never inside another site's frame, never cached.
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = "frame-ancestors 'none'"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "same-origin"
    return response


def _pw_mark(account: Dict[str, Any]) -> str:
    """Tail of the password hash: a session made before the password changed stops working."""
    return account["password_hash"][-16:]


def owner_only(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.admin["role"] != "owner":
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def _client_ip() -> str:
    # Vercel sets X-Real-IP itself; elsewhere a client could fake that header, so trust the socket.
    if current_app.config.get("SESSION_COOKIE_SECURE"):
        return request.headers.get("X-Real-IP") or request.remote_addr or "?"
    return request.remote_addr or "?"


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("admin/login.html")
    name = request.form.get("username", "").strip().lower()[:60]
    ip = _client_ip()
    ok, mark, expired = False, "", False
    with db() as conn:
        bootstrap_admins(conn, _env_users())
        blocked = login_blocked(conn, ip)
        if not blocked:
            record_failed_login(conn, name, ip)  # committed before the check; a right password clears it
    with db() as conn:  # second transaction: parallel guesses all see each other here
        blocked = blocked or login_blocked(conn, ip, own=1)
        if not blocked:
            account = row(conn, admins, name)
            ok = check_password_hash(account["password_hash"] if account else _DUMMY_HASH,
                                     request.form.get("password", "")) and account["is_active"]
            if ok and _expired(account):
                ok, expired = False, True
            if ok:
                conn.execute(sa_update(admins).where(admins.c.username == name)
                             .values(last_login_at=datetime.now(timezone.utc)))
                clear_failed_logins(conn, ip)
                mark = _pw_mark(account)
    if blocked:
        return render_template("admin/login.html", error="Terlalu banyak percobaan. Coba lagi 15 menit lagi."), 429
    if expired:
        return render_template("admin/login.html", error="Password sementaramu sudah lewat "
                               f"{TEMP_PASSWORD_DAYS} hari. Minta pemilik membuatkan yang baru."), 401
    if not ok:
        return render_template("admin/login.html", error="Nama atau password salah."), 401
    session.clear()
    session["admin_user"] = name
    session["pw"] = mark
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("main.index"))


# ---- Akun admin -------------------------------------------------------------------------------

def _password_errors(password: str, again: str) -> List[str]:
    if len(password) < MIN_PASSWORD:
        return [f"Password minimal {MIN_PASSWORD} huruf."]
    if len(password) > 200:
        return ["Password terlalu panjang."]
    return [] if password == again else ["Ulangi password belum sama."]


def _public_account(a: Dict[str, Any]) -> Dict[str, Any]:
    return {"username": a["username"], "role": a["role"], "is_active": a["is_active"],
            "public_name": a.get("public_name")}


def _public_name(form, errors: List[str]):
    name = " ".join(form.get("public_name", "").split())
    if len(name) > 60:
        errors.append("Nama di halaman relawan paling banyak 60 huruf.")
    return name or None


@admin_bp.route("/accounts", methods=["GET", "POST"])
@owner_only
def accounts():
    errors: List[str] = []
    form = {"username": "", "role": "editor", "public_name": ""}
    if request.method == "POST":
        form = {"username": request.form.get("username", "").strip().lower(), "role": request.form.get("role", ""),
                "public_name": _public_name(request.form, errors) or ""}
        if not USERNAME.match(form["username"]):
            errors.append("Nama akun 3-60 huruf kecil, angka, titik, garis bawah, atau tanda minus.")
        if form["role"] not in dict(ROLES):
            errors.append("Pilih peran.")
        errors += _password_errors(request.form.get("password", ""), request.form.get("password2", ""))
        if not errors:
            try:
                with db() as conn:
                    values = {"username": form["username"], "role": form["role"], "is_active": True,
                              "password_hash": generate_password_hash(request.form["password"]),
                              "created_at": datetime.now(timezone.utc), "public_name": form["public_name"] or None,
                              **_temp_password(form["role"])}
                    conn.execute(admins.insert(), values)
                    log_change(conn, g.admin["username"], "create", admins, form["username"], None,
                               _public_account(values))
            except IntegrityError:
                errors.append(f"Nama akun \"{form['username']}\" sudah dipakai.")
            else:
                flash(f"Akun {form['username']} dibuat.")
                return redirect(url_for("admin.accounts"))
    if errors:
        return render_template("admin/account_new.html", form=form, errors=errors, roles=ROLES), 400
    with db() as conn:
        rows = [dict(r) for r in conn.execute(select(admins).order_by(admins.c.username)).mappings()]
    return render_template("admin/accounts.html", accounts=rows, roles=ROLES)


@admin_bp.route("/accounts/new")
@owner_only
def account_new():
    return render_template("admin/account_new.html", form={"username": "", "role": "editor", "public_name": ""},
                           errors=[], roles=ROLES)


@admin_bp.route("/account/<username>", methods=["GET", "POST"])
@owner_only
def account(username: str):
    with db() as conn:
        target = row(conn, admins, username) or abort(404)
    errors: List[str] = []
    if request.method == "POST":
        role, active = request.form.get("role", ""), bool(request.form.get("is_active"))
        password = request.form.get("password", "")
        public_name = _public_name(request.form, errors)
        if role not in dict(ROLES):
            errors.append("Pilih peran.")
        if username == g.admin["username"] and (role != target["role"] or not active):
            errors.append("Peran dan status akunmu sendiri hanya bisa diubah pemilik lain.")
        if password:
            errors += _password_errors(password, request.form.get("password2", ""))
        if not errors:
            # shortcut: two owners demoting each other in the same second could both pass; fine for a team of 3.
            with db() as conn:
                target = row(conn, admins, username) or abort(404)
                loses_owner = target["role"] == "owner" and target["is_active"] and (role != "owner" or not active)
                if loses_owner and active_owner_count(conn) <= 1:
                    errors.append("Harus ada paling sedikit satu pemilik yang aktif.")
                else:
                    values: Dict[str, Any] = {"role": role, "is_active": active, "public_name": public_name}
                    if password:
                        values["password_hash"] = generate_password_hash(password)
                    if password or role != "kontributor":
                        values.update(_temp_password(role))
                    conn.execute(sa_update(admins).where(admins.c.username == username).values(**values))
                    log_change(conn, g.admin["username"], "update", admins, username, _public_account(target),
                               dict(_public_account({**target, **values}), password_reset=bool(password)))
            if not errors:
                flash(f"Akun {username} tersimpan.")
                return redirect(url_for("admin.accounts"))
        target = {**target, "role": role or target["role"], "is_active": active, "public_name": public_name}
    return render_template("admin/account.html", account=target, errors=errors, roles=ROLES), 400 if errors else 200


@admin_bp.route("/password", methods=["GET", "POST"])
def password():
    errors: List[str] = []
    if request.method == "POST":
        new = request.form.get("password", "")
        errors = _password_errors(new, request.form.get("password2", ""))
        with db() as conn:
            me = row(conn, admins, g.admin["username"])
            if not check_password_hash(me["password_hash"], request.form.get("current", "")):
                errors.insert(0, "Password lama salah.")
            if not errors:
                new_hash = generate_password_hash(new)
                conn.execute(sa_update(admins).where(admins.c.username == me["username"])
                             .values(password_hash=new_hash, must_change_password=False, temp_password_expires=None))
                session["pw"] = _pw_mark({"password_hash": new_hash})  # this browser stays signed in
                log_change(conn, me["username"], "update", admins, me["username"], _public_account(me),
                           dict(_public_account(me), password_reset=True))
        if not errors:
            flash("Password diganti.")
            return redirect(url_for("admin.dashboard"))
    return render_template("admin/password.html", errors=errors), 400 if errors else 200


# ---- Ringkasan ---------------------------------------------------------------------------------

def load_all(conn) -> Dict[str, List[Dict[str, Any]]]:
    """Every canteen, stall and menu row, active or not. shortcut: whole tables in memory, fine below ~5k menus."""
    return {name: [dict(r) for r in conn.execute(select(t).order_by(t.c.position, t.c.id)).mappings()]
            for name, t in (("canteens", canteens), ("merchants", merchants), ("items", items))}


def per_page() -> int:
    per = request.args.get("per", PER_PAGE, type=int)
    return per if per in PER_PAGE_CHOICES else PER_PAGE


def pager_for(total: int, rows: List[Any] = None) -> Dict[str, Any]:
    """Page numbers for a list of `total` rows; slices `rows` when given (otherwise the query already did)."""
    per = per_page()
    pages = max(1, -(-total // per))
    page = min(max(request.args.get("page", 1, type=int), 1), pages)
    offset = (page - 1) * per
    return {"rows": rows[offset:offset + per] if rows is not None else [], "page": page, "pages": pages,
            "total": total, "offset": offset, "per": per, "choices": PER_PAGE_CHOICES,
            "first": offset + 1 if total else 0, "last": min(offset + per, total)}


def paginate(rows: List[Any]) -> Dict[str, Any]:
    return pager_for(len(rows), rows)


def back(fallback: str):
    """Return to the list page the admin came from, never to another site."""
    target = request.form.get("next", "")
    return redirect(target if target.split("?")[0] in LISTS else url_for(fallback))


def describe(entry: Dict[str, Any]) -> str:
    """Fills the history columns on the entry and returns it as one sentence for the dashboard."""
    side = json.loads(entry["after"] or entry["before"] or "{}")
    entry["name"] = side.get("name") or side.get("username") or entry["entity_id"]
    entry["action_label"] = ACTIONS.get(entry["action"], entry["action"])
    entry["entity_label"] = ENTITIES.get(entry["entity"], entry["entity"])
    return f"{entry['username']} {entry['action_label']} {entry['entity_label']} {entry['name']}"


def _dashboard_context(public: List[Dict[str, Any]], everything: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
    """Summary cards and charts over what visitors see, plus what needs a look."""
    menu = [i for m in public for i in m["items"]]
    prices = [i["price"] for i in menu]
    available = sum(i["is_available"] for i in menu)
    inactive = sum(not r["is_active"] for rows in everything.values() for r in rows)
    kpi = {
        "total_canteens": len({m["canteen_id"] for m in public}), "total_merchants": len(public),
        "total_items": len(menu), "available_items": available, "soldout_items": len(menu) - available,
        "availability_pct": round(100 * available / len(menu)) if menu else 0, "inactive": inactive,
        "min_price": min(prices, default=0), "avg_price": round(sum(prices) / len(prices)) if prices else 0,
        "soldout_stalls": sum(any(not i["is_available"] for i in m["items"]) for m in public),
    }
    by_cat, start, stops = [], 0.0, []
    for (value, label), color in zip(CATEGORIES, CHART_COLORS):
        count = sum(i["category"] == value for i in menu)
        pct = 100 * count / len(menu) if menu else 0
        by_cat.append({"value": value, "label": label, "count": count, "color": color})
        stops.append(f"{color} {start:.1f}% {start + pct:.1f}%")
        start += pct
    bins = [{"label": label, "count": sum(lo <= p and (hi is None or p < hi) for p in prices), "lo": lo}
            for lo, hi, label in PRICE_BINS]
    top = max((b["count"] for b in bins), default=0) or 1
    for b in bins:
        b["pct"] = round(100 * b["count"] / top)
    stats: Dict[str, Dict[str, Any]] = {}
    for m in public:
        s = stats.setdefault(m["canteen_id"], {"id": m["canteen_id"], "name": m["canteen_name"],
                                               "total_items": 0, "available_items": 0})
        s["total_items"] += len(m["items"])
        s["available_items"] += sum(i["is_available"] for i in m["items"])
    for s in stats.values():
        s["pct"] = round(100 * s["available_items"] / s["total_items"]) if s["total_items"] else 0
    warnings = [{"target": m["id"], "text": f"Semua menu {m['name']} ({m['canteen_name']}) ditandai tidak dijual."}
                for m in public if not any(i["is_available"] for i in m["items"])]
    with_menu = {i["merchant_id"] for i in everything["items"] if i["is_active"]}
    warnings += [{"target": "", "text": f"Stan {m['name']} belum punya menu aktif, jadi tidak tampil di situs."}
                 for m in everything["merchants"] if m["is_active"] and m["id"] not in with_menu]
    return {"kpi": kpi, "canteen_stats": sorted(stats.values(), key=lambda s: s["name"]), "by_category": by_cat,
            "donut": ", ".join(stops), "price_bins": bins, "health_warnings": warnings}


@admin_bp.route("")
def dashboard():
    today = datetime.now(WIB).date()
    with db() as conn:
        public = public_data(conn)
        everything = load_all(conn)
        since = datetime.now(timezone.utc) - timedelta(days=14)
        recent = [dict(r) for r in conn.execute(select(audit_log).order_by(audit_log.c.id.desc()).limit(5)).mappings()]
        stamps = conn.execute(select(audit_log.c.at).where(audit_log.c.at >= since)).scalars().all()
    days: Dict[str, int] = {}
    for at in stamps:
        day = (at if at.tzinfo else at.replace(tzinfo=timezone.utc)).astimezone(WIB).date().isoformat()
        days[day] = days.get(day, 0) + 1
    activity = [{"day": (today - timedelta(days=n)).strftime("%d/%m"),
                 "count": days.get((today - timedelta(days=n)).isoformat(), 0)} for n in range(13, -1, -1)]
    top = max((a["count"] for a in activity), default=0) or 1
    for a in activity:
        a["pct"] = round(100 * a["count"] / top)
    for entry in recent:
        entry["text"] = describe(entry)
    return render_template("admin/dashboard.html", recent=recent, activity=activity,
                           **_dashboard_context(public, everything))


# ---- Riwayat dan unduhan -----------------------------------------------------------------------

@admin_bp.route("/history")
def history():
    entity = request.args.get("entity", "")
    query = select(audit_log)
    if entity in ENTITIES:
        query = query.where(audit_log.c.entity == entity)
    with db() as conn:
        pager = pager_for(conn.execute(select(func.count()).select_from(query.subquery())).scalar_one())
        pager["rows"] = [dict(r) for r in conn.execute(query.order_by(audit_log.c.id.desc())
                                                       .limit(pager["per"]).offset(pager["offset"])).mappings()]
    for entry in pager["rows"]:
        entry["text"] = describe(entry)
    return render_template("admin/history.html", pager=pager, entities=ENTITIES)


@admin_bp.route("/history/<int:audit_id>/undo", methods=["POST"])
def undo_change(audit_id: int):
    try:
        with db() as conn:
            undo(conn, audit_id, g.admin["username"])
    except (Conflict, Blocked) as err:
        flash(str(err))
    except IntegrityError:
        flash("Tidak bisa dibatalkan: hasilnya bentrok dengan data sekarang (nama sudah dipakai atau induknya sudah dihapus).")
    else:
        current_app.clear_data_cache()
        flash("Perubahan dibatalkan.")
    return back("admin.history")


@admin_bp.route("/export.json")
def export():
    body = json.dumps(current_app.store.latest(), ensure_ascii=False, indent=2) + "\n"
    return Response(body, mimetype="application/json",
                    headers={"Content-Disposition": "attachment; filename=merchants.json"})


def _csv_cell(value: Any) -> str:
    text = "" if value is None else str(value)
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text


@admin_bp.route("/export.csv")
def export_csv():
    """Every menu row, active or not, as UTF-8 CSV for a spreadsheet."""
    with db() as conn:
        everything = load_all(conn)
    by_canteen = {c["id"]: c for c in everything["canteens"]}
    by_merchant = {m["id"]: m for m in everything["merchants"]}
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["canteen_id", "canteen_name", "faculty", "canteen_active", "merchant_id", "merchant_name",
                     "rating", "merchant_active", "item_id", "item_name", "category", "price", "satisfaction_score",
                     "calories", "is_available", "item_active", "dietary_tags"])
    for it in everything["items"]:
        m = by_merchant[it["merchant_id"]]
        c = by_canteen[m["canteen_id"]]
        writer.writerow([_csv_cell(v) for v in (
            c["id"], c["name"], c["faculty"], c["is_active"], m["id"], m["name"], m["rating"], m["is_active"],
            it["id"], it["name"], it["category"], it["price"], it["satisfaction_score"], it["calories"],
            it["is_available"], it["is_active"], ", ".join(json.loads(it["dietary_tags"])),
        )])
    return Response(buf.getvalue(), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=maksi_menus.csv"})


from app import admin_data  # noqa: E402,F401  (registers the canteen, stall and menu pages)
