"""Admin dashboard for the canteen data (/admin).

Only the team uses it; visitors never log in. It is switched off (404) unless SECRET_KEY and
ADMIN_USERS are set, and on Vercel also DATABASE_URL, because Vercel cannot write files.
ADMIN_USERS is a JSON object of name -> password hash, for example
{"naisya": "scrypt:32768:8:1$..."}; see the README for the command that makes a hash.
"""

import copy
import csv
import hashlib
import hmac
import io
import json
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from app.routes import maps_urls, parse_budget
from core.loader import DataValidationError, parse_merchants

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

CATEGORIES = [("food", "Makanan"), ("beverage", "Minuman"), ("snack", "Camilan")]
TAGS = [("halal", "Halal"), ("vegetarian", "Vegetarian"), ("spicy", "Pedas"), ("non-spicy", "Tidak pedas")]
BLANK_ROWS = 3
PER_PAGE = 20
MAX_TEXT = {"name": 120, "canteen_name": 120, "faculty": 120, "map_query": 200, "description": 1000}
PRICE_BINS = [(0, 5000, "< 5rb"), (5000, 10000, "5-10rb"), (10000, 15000, "10-15rb"),
              (15000, 20000, "15-20rb"), (20000, 25000, "20-25rb"), (25000, None, "25rb+")]
CHART_COLORS = ["var(--yellow)", "var(--ink)", "var(--bad)"]
# Compared against when a name is unknown, so a wrong name takes as long as a wrong password.
_DUMMY_HASH = generate_password_hash(secrets.token_hex(16))


def _users() -> Dict[str, str]:
    try:
        users = json.loads(current_app.config.get("ADMIN_USERS") or "{}")
    except ValueError:
        return {}
    return {str(k).lower(): v for k, v in users.items()} if isinstance(users, dict) else {}


def _csrf_token() -> str:
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


@admin_bp.context_processor
def _template_helpers():
    return {"csrf_token": _csrf_token, "admin_user": session.get("admin_user")}


@admin_bp.before_request
def _guard():
    config = current_app.config
    if not config.get("SECRET_KEY") or not _users():
        abort(404)
    if os.environ.get("VERCEL") and not config.get("DATABASE_URL"):
        abort(404)
    if request.method == "POST":
        expected = session.get("csrf_token", "")
        if not expected or not hmac.compare_digest(expected, request.form.get("csrf_token", "")):
            abort(400)
    if request.endpoint != "admin.login" and not session.get("admin_user"):
        return redirect(url_for("admin.login"))
    return None


@admin_bp.after_request
def _no_framing(response):
    # Admin pages hold delete buttons and live data: never inside another site's frame, never cached.
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = "frame-ancestors 'none'"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "same-origin"
    return response


# shortcut: no limit on login attempts, because serverless instances share no memory;
# use long passwords, and add a limit in the database if the dashboard gets abused.
@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        name = request.form.get("username", "").strip().lower()
        hashed = _users().get(name)
        password_ok = check_password_hash(hashed or _DUMMY_HASH, request.form.get("password", ""))
        if hashed and password_ok:
            session.clear()
            session["admin_user"] = name
            return redirect(url_for("admin.dashboard"))
        return render_template("admin/login.html", error="Nama atau password salah."), 401
    return render_template("admin/login.html")


@admin_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("main.index"))


def _canteen_rows(data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """One row per canteen with its stall and menu counts. Canteens live inside the stall records."""
    canteens: Dict[str, Dict[str, Any]] = {}
    for m in data:
        c = canteens.setdefault(m["canteen_id"], {
            "id": m["canteen_id"], "name": m["canteen_name"], "faculty": m["faculty"],
            "map_query": m.get("map_query", ""), "merchant_count": 0, "total_items": 0,
            "available_items": 0, "min_price": None,
        })
        c["merchant_count"] += 1
        for item in m["items"]:
            c["total_items"] += 1
            if item.get("is_available", True):
                c["available_items"] += 1
                c["min_price"] = item["price"] if c["min_price"] is None else min(c["min_price"], item["price"])
    rows = sorted(canteens.values(), key=lambda c: c["name"])
    for c in rows:
        c["pct"] = round(100 * c["available_items"] / c["total_items"]) if c["total_items"] else 0
    return rows


def _item_rows(data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    labels = dict(CATEGORIES)
    return [{
        "merchant_id": m["id"], "merchant_name": m["name"], "canteen_id": m["canteen_id"],
        "canteen_name": m["canteen_name"], "item_id": i["id"], "name": i["name"], "price": i["price"],
        "category": i["category"], "category_label": labels.get(i["category"], i["category"]),
        "is_available": i.get("is_available", True), "tags": i.get("dietary_tags", []),
    } for m in sorted(data, key=lambda m: (m["canteen_name"], m["name"])) for i in m["items"]]


def _paginate(rows: List[Any]) -> Dict[str, Any]:
    pages = max(1, -(-len(rows) // PER_PAGE))
    page = min(max(request.args.get("page", 1, type=int), 1), pages)
    return {"rows": rows[(page - 1) * PER_PAGE:page * PER_PAGE], "page": page, "pages": pages, "total": len(rows)}


def _dashboard_context(data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Summary cards, the charts, and data to check."""
    canteens = _canteen_rows(data)
    items = _item_rows(data)
    prices = [r["price"] for r in items]
    available = sum(r["is_available"] for r in items)
    kpi = {
        "total_canteens": len(canteens), "total_merchants": len(data), "total_items": len(items),
        "available_items": available, "soldout_items": len(items) - available,
        "availability_pct": round(100 * available / len(items)) if items else 0,
        "min_price": min(prices, default=0), "avg_price": round(sum(prices) / len(prices)) if prices else 0,
    }

    # Donut: share of each category, drawn with a CSS conic-gradient.
    by_cat, start, stops = [], 0.0, []
    for (value, label), color in zip(CATEGORIES, CHART_COLORS):
        count = sum(r["category"] == value for r in items)
        pct = 100 * count / len(items) if items else 0
        by_cat.append({"value": value, "label": label, "count": count, "color": color})
        stops.append(f"{color} {start:.1f}% {start + pct:.1f}%")
        start += pct
    bins = [{"label": label, "count": sum(lo <= p and (hi is None or p < hi) for p in prices), "lo": lo}
            for lo, hi, label in PRICE_BINS]
    top = max((b["count"] for b in bins), default=0) or 1
    for b in bins:
        b["pct"] = round(100 * b["count"] / top)

    warnings = [{"target": m["id"], "text": f"Semua menu {m['name']} ({m['canteen_name']}) ditandai habis."}
                for m in data if m["items"] and not any(i.get("is_available", True) for i in m["items"])]
    warnings += [{"target": "", "text": f"Tidak ada menu tersedia di {c['name']}."}
                 for c in canteens if c["merchant_count"] > 1 and c["total_items"] and not c["available_items"]]
    return {"kpi": kpi, "canteen_stats": canteens, "by_category": by_cat, "donut": ", ".join(stops),
            "price_bins": bins, "health_warnings": warnings}


@admin_bp.route("")
def dashboard():
    store = current_app.store
    versions = store.versions(200)
    days: Dict[str, int] = {}
    for v in versions:
        day = v["created_at"].date().isoformat()
        days[day] = days.get(day, 0) + 1
    today = datetime.now(timezone.utc).date()
    activity = [{"day": (today - timedelta(days=n)).strftime("%d/%m"),
                 "count": days.get((today - timedelta(days=n)).isoformat(), 0)} for n in range(13, -1, -1)]
    top = max((a["count"] for a in activity), default=0) or 1
    for a in activity:
        a["pct"] = round(100 * a["count"] / top)
    return render_template("admin/dashboard.html", versions=versions[:5], keeps_history=store.keeps_history,
                           activity=activity, **_dashboard_context(store.latest()))


# ---- Kantin ---------------------------------------------------------------------------------

@admin_bp.route("/canteens")
def canteens():
    return render_template("admin/canteens.html", pager=_paginate(_canteen_rows(current_app.store.latest())))


@admin_bp.route("/canteen/<canteen_id>", methods=["GET", "POST"])
def canteen(canteen_id: str):
    data = current_app.store.latest()
    info = next((c for c in _canteen_rows(data) if c["id"] == canteen_id), None) or abort(404)
    if request.method == "GET":
        return _render_canteen(info, [])

    form = {k: request.form.get(k, "").strip() for k in ("name", "faculty", "map_query")}
    errors = [] if form["name"] and form["faculty"] else ["Nama kantin dan fakultas wajib diisi."]
    if any(c["id"] != canteen_id and c["name"].lower() == form["name"].lower() for c in _canteen_rows(data)):
        errors.append(f"Nama kantin \"{form['name']}\" sudah dipakai kantin lain.")
    edited = dict(info, **form)
    if errors:
        return _render_canteen(edited, errors), 400

    def change(current):
        current = copy.deepcopy(current)
        members = [m for m in current if m["canteen_id"] == canteen_id] or _gone("Kantin")
        _check_rev(_canteen_fields(members[0]))
        for m in members:  # kantin tersimpan di setiap stan, jadi ubah semuanya sekaligus
            m.update(canteen_name=form["name"], faculty=form["faculty"])
            if form["map_query"]:
                m["map_query"] = form["map_query"]
            else:
                m.pop("map_query", None)
        return current

    error = _save(change, f"Ubah kantin {form['name']}")
    if error:
        return _render_canteen(edited, [error]), 400
    flash(f"Kantin {form['name']} tersimpan.")
    return redirect(url_for("admin.canteens"))


@admin_bp.route("/canteen/<canteen_id>/delete", methods=["POST"])
def delete_canteen(canteen_id: str):
    info = next((c for c in _canteen_rows(current_app.store.latest()) if c["id"] == canteen_id), None) or abort(404)
    error = _save(lambda current: [m for m in current if m["canteen_id"] != canteen_id],
                  f"Hapus kantin {info['name']} beserta {info['merchant_count']} stan")
    flash(error or f"Kantin {info['name']} dan semua stannya dihapus.")
    return _back("admin.canteens")


def _canteen_fields(m: Dict[str, Any]) -> Dict[str, str]:
    return {"name": m["canteen_name"], "faculty": m["faculty"], "map_query": m.get("map_query", "")}


def _render_canteen(info, errors):
    maps = maps_urls(info["id"], info["name"], info.get("map_query", ""))
    return render_template("admin/canteen.html", canteen=info, maps=maps, errors=errors,
                           rev=_form_rev(_canteen_fields({"canteen_name": info["name"], "faculty": info["faculty"],
                                                          "map_query": info.get("map_query", "")})))


# ---- Stan -----------------------------------------------------------------------------------

@admin_bp.route("/merchants")
def merchants():
    data = current_app.store.latest()
    q = request.args.get("q", "").strip().lower()
    canteen_id = request.args.get("canteen", "")
    rows = [m for m in sorted(data, key=lambda m: (m["canteen_name"], m["name"]))
            if (not q or q in m["name"].lower()) and (not canteen_id or m["canteen_id"] == canteen_id)]
    for m in rows:
        m["soldout"] = sum(not i.get("is_available", True) for i in m["items"])
    return render_template("admin/merchants.html", pager=_paginate(rows), canteens=_canteens(data))


@admin_bp.route("/merchant/<merchant_id>", methods=["GET", "POST"])
def merchant(merchant_id: str):
    data = current_app.store.latest()
    existing = _find(data, merchant_id)
    if existing is None and merchant_id != "new":
        abort(404)
    canteens = _canteens(data)
    base = existing or dict(_empty_merchant(), canteen_id=request.args.get("canteen", ""))

    if request.method == "GET":
        return _render_merchant(base, canteens, [])

    edited, errors = _merchant_from_form(request.form, base, data, canteens)
    if errors:
        return _render_merchant(edited, canteens, errors), 400

    def change(current):
        _stamp(edited)
        if existing:
            _check_rev(_find(current, merchant_id) or _gone("Stan"))
            # Stan baru tidak menghapus apa pun: kalau ID-nya keburu dipakai admin lain, validasi menolaknya
            current = [m for m in current if m["id"] != edited["id"]]
        position = next((i for i, m in enumerate(data) if m["id"] == edited["id"]), len(current))
        current.insert(position, edited)
        return current

    verb = "Ubah" if existing else "Tambah"
    error = _save(change, f"{verb} stan {edited['name']}")
    if error:
        return _render_merchant(edited, canteens, [error]), 400
    flash(f"Stan {edited['name']} tersimpan.")
    return redirect(url_for("admin.merchants"))


@admin_bp.route("/merchant/<merchant_id>/delete", methods=["POST"])
def delete_merchant(merchant_id: str):
    target = _find(current_app.store.latest(), merchant_id) or abort(404)
    error = _save(lambda current: [m for m in current if m["id"] != merchant_id], f"Hapus stan {target['name']}")
    flash(error or f"Stan {target['name']} dihapus.")
    return _back("admin.merchants")


@admin_bp.route("/merchant/<merchant_id>/restock", methods=["POST"])
def restock_merchant(merchant_id: str):
    """Mark every item in one merchant available again in a single click."""
    target = _find(current_app.store.latest(), merchant_id) or abort(404)

    def change(current):
        current = copy.deepcopy(current)
        merchant_data = _find(current, merchant_id) or _gone("Stan")
        for item in merchant_data["items"]:
            item["is_available"] = True
        _stamp(merchant_data)
        return current

    error = _save(change, f"Pulihkan stok semua menu {target['name']}")
    flash(error or f"Semua menu {target['name']} ditandai tersedia.")
    return _back("admin.merchants")


# ---- Menu -----------------------------------------------------------------------------------

@admin_bp.route("/items")
def items():
    data = current_app.store.latest()
    a = request.args
    q = a.get("q", "").strip().lower()
    status = a.get("status", "")
    rows = [r for r in _item_rows(data)
            if (not q or q in f"{r['name']} {r['merchant_name']}".lower())
            and (not a.get("canteen") or r["canteen_id"] == a["canteen"])
            and (not a.get("merchant") or r["merchant_id"] == a["merchant"])
            and (not a.get("category") or r["category"] == a["category"])
            and (not status or r["is_available"] == (status == "available"))]
    return render_template("admin/items.html", pager=_paginate(rows), canteens=_canteens(data),
                           merchants=sorted(data, key=lambda m: m["name"]), categories=CATEGORIES)


@admin_bp.route("/item/<merchant_id>/<item_id>", methods=["GET", "POST"])
def item(merchant_id: str, item_id: str):
    data = current_app.store.latest()
    owner = _find(data, merchant_id) or abort(404)
    old = next((i for i in owner["items"] if i["id"] == item_id), None)
    if old is None and item_id != "new":
        abort(404)
    base = old or {"is_available": True}
    if request.method == "GET":
        return _render_item(base, merchant_id, data, [])

    errors: List[str] = []
    edited = _item_from_form(request.form, "", copy.deepcopy(base), errors)
    target_id = request.form.get("merchant_id", merchant_id)
    if _find(data, target_id) is None:
        errors.append("Pilih stan.")
    if errors:
        return _render_item(edited, target_id, data, errors), 400

    def change(current):
        current = copy.deepcopy(current)
        src = _find(current, merchant_id) or _gone("Stan")
        dst = _find(current, target_id) or _gone("Stan tujuan")
        position = len(dst["items"])
        if old:
            now = next((i for i in src["items"] if i["id"] == item_id), None) or _gone("Menu")
            _check_rev(now)
            if src is dst:
                position = src["items"].index(now)
            src["items"].remove(now)
            _stamp(src)
            if src is not dst:
                _empty_check(src)
        else:
            edited["id"] = _unique(f"{target_id}_item", {i["id"] for m in current for i in m["items"]})
        dst["items"].insert(position, edited)
        _stamp(dst)
        return current

    error = _save(change, f"{'Ubah' if old else 'Tambah'} menu {edited['name']}")
    if error:
        return _render_item(edited, target_id, data, [error]), 400
    flash(f"Menu {edited['name']} tersimpan.")
    return redirect(url_for("admin.items", merchant=target_id))


@admin_bp.route("/item/<merchant_id>/<item_id>/delete", methods=["POST"])
def delete_item(merchant_id: str, item_id: str):
    def change(current):
        current = copy.deepcopy(current)
        owner = _find(current, merchant_id) or _gone("Stan")
        owner["items"] = [i for i in owner["items"] if i["id"] != item_id]
        _empty_check(owner)
        _stamp(owner)
        return current

    error = _save(change, f"Hapus menu {item_id}")
    flash(error or "Menu dihapus.")
    return _back("admin.items")


@admin_bp.route("/item/<merchant_id>/<item_id>/toggle", methods=["POST"])
def toggle_item(merchant_id: str, item_id: str):
    def change(current):
        current = copy.deepcopy(current)
        merchant_data = _find(current, merchant_id) or _gone("Stan")
        target = next((i for i in merchant_data["items"] if i["id"] == item_id), None) or _gone("Menu")
        target["is_available"] = not target.get("is_available", True)
        _stamp(merchant_data)
        return current

    error = _save(change, f"Ubah status menu {item_id}")
    if error:
        flash(error)
    return _back("admin.items")


def _render_item(item_data, merchant_id, data, errors):
    return render_template("admin/item.html", item=item_data, merchant_id=merchant_id, errors=errors,
                           merchants=sorted(data, key=lambda m: (m["canteen_name"], m["name"])),
                           categories=CATEGORIES, tags=TAGS, rev=_form_rev(item_data) if item_data.get("id") else "")


# ---- Riwayat dan unduhan --------------------------------------------------------------------

@admin_bp.route("/history")
def history():
    page = max(request.args.get("page", 1, type=int), 1)
    rows = current_app.store.versions(PER_PAGE + 1, (page - 1) * PER_PAGE)
    return render_template("admin/history.html", versions=rows[:PER_PAGE], page=page,
                           has_next=len(rows) > PER_PAGE, keeps_history=current_app.store.keeps_history)


@admin_bp.route("/versions/<int:version_id>/restore", methods=["POST"])
def restore(version_id: int):
    old = current_app.store.version(version_id)
    if old is None:
        abort(404)
    error = _save(lambda _current: old, f"Pulihkan versi {version_id}")
    flash(error or f"Data dikembalikan ke versi {version_id}.")
    return redirect(url_for("admin.history"))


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
    """Export flattened menu catalog as UTF-8 CSV for spreadsheet review."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "canteen_id", "canteen_name", "faculty", "merchant_id", "merchant_name",
        "rating", "item_id", "item_name", "category", "price",
        "satisfaction_score", "calories", "is_available", "dietary_tags",
    ])
    for m in current_app.store.latest():
        for it in m.get("items", []):
            writer.writerow([_csv_cell(v) for v in (
                m.get("canteen_id"), m.get("canteen_name"), m.get("faculty"), m.get("id"), m.get("name"),
                m.get("rating"), it.get("id"), it.get("name"), it.get("category"), it.get("price"),
                it.get("satisfaction_score"), it.get("calories"), it.get("is_available", True),
                ", ".join(it.get("dietary_tags", [])),
            )])
    return Response(buf.getvalue(), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=maksi_menus.csv"})


# ---- Penyimpanan bersama --------------------------------------------------------------------

def _save(change, note: str) -> Optional[str]:
    """Apply change to the newest data, check the result, and store it. Returns an error message, or None."""
    def checked(current):
        result = change(current)
        _validate(result)
        return result

    try:
        current_app.store.update(checked, author=session["admin_user"], note=note)
    except DataValidationError as err:
        return f"Data tidak disimpan: {err}"
    current_app.clear_data_cache()
    return None


def _validate(data: List[Dict[str, Any]]) -> None:
    """Rules that hold the records together, on top of the loader's own checks."""
    parse_merchants(data, strict=True)
    seen: Dict[str, Tuple[str, str]] = {}
    for m in data:
        fields = (m["canteen_name"], m["faculty"])
        if seen.setdefault(m["canteen_id"], fields) != fields:
            raise DataValidationError(f"Kantin {m['canteen_id']} punya nama berbeda di stan {m['name']}.")
        for record in [m, *m["items"]]:
            for key, limit in MAX_TEXT.items():
                if len(str(record.get(key) or "")) > limit:
                    raise DataValidationError(f"Isian {key} di \"{record.get('name')}\" lebih dari {limit} huruf.")
    names = [n.lower() for n, _ in seen.values()]
    if len(names) != len(set(names)):
        raise DataValidationError("Dua kantin memakai nama yang sama.")
    item_ids = [i["id"] for m in data for i in m["items"]]
    if len(item_ids) != len(set(item_ids)):
        raise DataValidationError("Dua menu memakai ID yang sama.")


def _rev(record: Any) -> str:
    """Fingerprint of a record as the form saw it, to catch edits made by another admin meanwhile."""
    return hashlib.sha256(json.dumps(record, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _form_rev(record: Any) -> str:
    # A form shown again after an error keeps the fingerprint of the record as first loaded.
    return request.form.get("rev", "") if request.method == "POST" else _rev(record)


def _empty_check(owner: Dict[str, Any]) -> None:
    if not owner["items"]:
        raise DataValidationError(f"stan {owner['name']} butuh paling sedikit satu menu. Hapus stannya kalau sudah tutup.")


def _check_rev(record: Any) -> None:
    if not hmac.compare_digest(_rev(record), request.form.get("rev", "")):
        raise DataValidationError("data ini sudah diubah admin lain sejak halaman dibuka. Muat ulang lalu ulangi.")


def _gone(what: str):
    raise DataValidationError(f"{what} sudah dihapus admin lain.")


def _back(fallback: str):
    """Return to the list page the admin came from, never to another site."""
    # Only list pages: an edit page may no longer exist after a delete, and no other site is ever a target.
    target = request.form.get("next", "")
    lists = {"/admin", "/admin/canteens", "/admin/merchants", "/admin/items", "/admin/history"}
    return redirect(target if target.split("?")[0] in lists else url_for(fallback))


def _stamp(merchant_data: Dict[str, Any]) -> None:
    """Record today (WIB, UTC+7) as the date the stall's data was last checked."""
    merchant_data["checked_at"] = datetime.now(timezone(timedelta(hours=7))).date().isoformat()


def _find(data: List[Dict[str, Any]], merchant_id: str) -> Optional[Dict[str, Any]]:
    return next((m for m in data if m["id"] == merchant_id), None)


def _canteens(data: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    seen: Dict[str, Dict[str, str]] = {}
    for m in data:
        seen.setdefault(m["canteen_id"], {"id": m["canteen_id"], "name": m["canteen_name"], "faculty": m["faculty"]})
    return sorted(seen.values(), key=lambda c: c["name"])


def _empty_merchant() -> Dict[str, Any]:
    return {"id": "", "name": "", "canteen_id": "", "canteen_name": "", "faculty": "",
            "rating": "", "description": "", "items": []}


def _render_merchant(merchant_data, canteens, errors):
    rows = list(merchant_data["items"]) + [{} for _ in range(BLANK_ROWS)]
    return render_template("admin/merchant.html", merchant=merchant_data, rows=rows, canteens=canteens,
                           errors=errors, categories=CATEGORIES, tags=TAGS,
                           rev=_form_rev(merchant_data) if merchant_data.get("id") else "")


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") or "kantin"


def _unique(base: str, taken: set) -> str:
    n = 1
    while f"{base}_{n}" in taken:
        n += 1
    return f"{base}_{n}"


def _item_from_form(form, p: str, item: Dict[str, Any], errors: List[str]) -> Dict[str, Any]:
    """Fill one menu item from form fields named p + field, keeping fields the form does not show."""
    name = form.get(p + "name", "").strip()
    item["name"] = name
    if not name:
        errors.append("Nama menu wajib diisi.")
    item["category"] = form.get(p + "category", "")
    if item["category"] not in {c for c, _ in CATEGORIES}:
        errors.append(f"Pilih kategori untuk \"{name}\".")

    price_raw = form.get(p + "price", "").strip()
    price, price_error = parse_budget(price_raw)
    item["price"] = price if not price_error else price_raw
    if price_error:
        errors.append(f"Harga \"{name}\" harus angka bulat lebih dari 0, misalnya 12000 atau 12.000.")

    score_raw = form.get(p + "satisfaction_score", "").strip().replace(",", ".")
    try:
        item["satisfaction_score"] = float(score_raw)
        if not 0 <= item["satisfaction_score"] <= 100:
            raise ValueError
    except ValueError:
        item["satisfaction_score"] = score_raw
        errors.append(f"Skor kepuasan \"{name}\" harus angka 0 sampai 100.")

    calories_raw = form.get(p + "calories", "").strip()
    if calories_raw.isdigit():
        item["calories"] = int(calories_raw)
    elif calories_raw:
        item["calories"] = calories_raw
        errors.append(f"Kalori \"{name}\" harus angka bulat atau dikosongkan.")
    else:
        item["calories"] = None

    item["dietary_tags"] = form.getlist(p + "tags")
    item["description"] = form.get(p + "description", "")
    item["is_available"] = bool(form.get(p + "available"))
    return item


def _merchant_from_form(form, existing, data, canteens) -> Tuple[Dict[str, Any], List[str]]:
    """Build the merchant from the posted form, keeping fields the form does not show."""
    errors: List[str] = []
    merchant_data = copy.deepcopy(existing)
    merchant_data["name"] = form.get("name", "").strip()
    merchant_data["description"] = form.get("description", "")
    if not merchant_data["name"]:
        errors.append("Nama stan wajib diisi.")

    choice = form.get("canteen_id", "")
    if choice == "__new__":
        canteen_name = form.get("new_canteen_name", "").strip()
        faculty = form.get("new_faculty", "").strip()
        if not canteen_name or not faculty:
            errors.append("Kantin baru butuh nama kantin dan fakultas.")
        elif any(c["id"] == _slug(canteen_name) for c in canteens):
            errors.append(f"Kantin \"{canteen_name}\" sudah ada atau namanya terlalu mirip. Pilih dari daftar kantin.")
        merchant_data.update(canteen_id=_slug(canteen_name), canteen_name=canteen_name, faculty=faculty)
        merchant_data.pop("map_query", None)
        if form.get("new_map_query", "").strip():
            merchant_data["map_query"] = form["new_map_query"].strip()
    else:
        canteen = next((c for c in canteens if c["id"] == choice), None)
        if canteen is None:
            errors.append("Pilih kantin.")
        else:
            merchant_data.update(canteen_id=canteen["id"], canteen_name=canteen["name"], faculty=canteen["faculty"])
            # Stan yang pindah kantin ikut memakai titik peta kantin barunya
            sibling = next((m for m in data if m["canteen_id"] == canteen["id"] and m["id"] != merchant_data["id"]), None)
            if sibling is not None:
                merchant_data.pop("map_query", None)
                if sibling.get("map_query"):
                    merchant_data["map_query"] = sibling["map_query"]

    rating_raw = form.get("rating", "").strip().replace(",", ".")
    try:
        merchant_data["rating"] = float(rating_raw)
        if not 0 <= merchant_data["rating"] <= 5:
            raise ValueError
    except ValueError:
        merchant_data["rating"] = rating_raw
        errors.append("Rating harus angka 0 sampai 5, misalnya 4.5.")

    if not merchant_data["id"]:
        merchant_data["id"] = _unique(f"m_{merchant_data['canteen_id'] or 'baru'}", {m["id"] for m in data})

    old_items = {i["id"]: i for i in existing.get("items", [])}
    taken_ids = {i["id"] for m in data for i in m["items"]}
    rows = sorted({int(k.split("-")[1]) for k in form if re.match(r"items-\d+-", k)})
    items = []
    for row in rows:
        p = f"items-{row}-"
        if form.get(p + "delete") or not form.get(p + "name", "").strip():
            continue
        item = copy.deepcopy(old_items.get(form.get(p + "id", ""), {}))
        if not item.get("id"):
            item["id"] = _unique(f"{merchant_data['id']}_item", taken_ids)
            taken_ids.add(item["id"])
        items.append(_item_from_form(form, p, item, errors))

    if not items:
        errors.append("Stan butuh paling sedikit satu menu.")
    merchant_data["items"] = items
    return merchant_data, errors
