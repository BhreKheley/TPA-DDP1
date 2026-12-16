"""Admin pages for canteens, stalls and menus. Every write goes through core.db, which checks the
row's version (so two admins never overwrite each other) and logs the change for the history page."""

import json
import re
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from flask import abort, current_app, flash, g, redirect, render_template, request, url_for
from sqlalchemy import func, select
from sqlalchemy import update as sa_update
from sqlalchemy.exc import IntegrityError

from app.admin import ACTIONS, CATEGORIES, ENTITIES, TAGS, admin_bp, back, db, load_all, paginate
from app.routes import maps_urls, parse_budget
from core.db import (
    TABLES, Blocked, Conflict, audit_log, canteens, insert, items, merchants, proposals, proposing, remove, replay,
    row, set_active, stamp, update,
)

LIMITS = {"name": 120, "faculty": 120, "map_query": 200, "description": 1000}
MAX_PENDING = 30  # a volunteer waits for reviews before sending more
FIELDS = {"name": "Nama", "faculty": "Fakultas", "map_query": "Posisi peta", "canteen_id": "Kantin",
          "merchant_id": "Stan", "rating": "Rating", "description": "Deskripsi", "category": "Kategori",
          "price": "Harga", "satisfaction_score": "Skor kepuasan", "calories": "Kalori",
          "dietary_tags": "Label", "is_available": "Tersedia", "is_active": "Aktif"}
STATUSES = [("active", "Aktif"), ("inactive", "Nonaktif")]


def _write(change: Callable[[Any], None]) -> Optional[str]:
    """Run one change in one transaction. Returns a message for the admin, or None when saved.
    A volunteer's change is recorded as a proposal instead, and the request ends on the proposals page."""
    if g.admin["role"] == "kontributor":
        return _propose(change)
    try:
        with db() as conn:
            change(conn)
    except (Conflict, Blocked) as err:
        return str(err)
    except IntegrityError:
        return "Data bentrok dengan data lain: nama atau ID sudah dipakai, atau induknya sudah dihapus."
    current_app.clear_data_cache()
    return None


def _summary(conn, ops: List[list]) -> str:
    parts = []
    for op in ops:
        if op[0] == "stamp":
            continue
        values = op[2] if op[0] == "insert" else (op[3] if op[0] == "update" else {})
        key = values.get("id") if op[0] == "insert" else op[2]
        current = row(conn, TABLES[op[1]], key) or {}
        verb = {"insert": "create", "remove": "delete"}.get(op[0]) or op[5]
        text = f"{ACTIONS[verb]} {ENTITIES[op[1]]} {values.get('name') or current.get('name') or key}"
        if op[0] == "remove" and op[1] == "merchants":  # the stall's menus go with it
            menus = conn.execute(select(func.count()).select_from(items).where(items.c.merchant_id == key)).scalar_one()
            text += f" beserta {menus} menu" if menus else ""
        parts.append(text)
    text = "; ".join(parts) or "tidak mengubah apa pun"
    return text[:1].upper() + text[1:]


def _propose(change: Callable[[Any], None]) -> Optional[str]:
    user, ops = g.admin["username"], []
    try:
        with proposing(ops), db() as conn:
            waiting = conn.execute(select(func.count()).select_from(proposals)
                                   .where(proposals.c.author == user, proposals.c.status == "pending")).scalar_one()
            if waiting >= MAX_PENDING:
                return f"Kamu masih punya {MAX_PENDING} usulan yang belum ditinjau. Tunggu sebagian disetujui dulu."
            change(conn)
            if ops:
                conn.execute(proposals.insert(), {"at": datetime.now(timezone.utc), "author": user,
                                                  "status": "pending", "summary": _summary(conn, ops),
                                                  "ops": json.dumps(ops, ensure_ascii=False), "note": ""})
    except (Conflict, Blocked) as err:
        return str(err)
    flash("Usulan terkirim. Pemilik atau editor akan memeriksanya dulu sebelum tampil di situs.")
    abort(redirect(url_for("admin.proposals_list")))


def _text(form, key: str, errors: List[str], label: str, required: bool = True) -> str:
    value = form.get(key, "").strip()
    if required and not value:
        errors.append(f"{label} wajib diisi.")
    if len(value) > LIMITS[key]:
        errors.append(f"{label} paling banyak {LIMITS[key]} huruf.")
    return value


def _number(raw: str, lo: float, hi: float, errors: List[str], message: str):
    try:
        value = float(raw.strip().replace(",", "."))
        if lo <= value <= hi:
            return value
    except ValueError:
        pass
    errors.append(message)
    return raw


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") or "baru"


def _unique(base: str, taken: set) -> str:
    if base not in taken:
        return base
    n = 1
    while f"{base}_{n}" in taken:
        n += 1
    return f"{base}_{n}"


def _taken(conn, table, rows: List[Dict[str, Any]]) -> set:
    """IDs a new row may not take: current ones, any the history ever named (so an old undo never hits
    a new row), those promised to a waiting proposal, and "new", which the URLs use for the add form."""
    logged = conn.execute(select(audit_log.c.entity_id).where(audit_log.c.entity == table.name)).scalars()
    waiting = conn.execute(select(proposals.c.ops).where(proposals.c.status == "pending")).scalars()
    promised = {op[2]["id"] for ops in waiting for op in json.loads(ops) if op[:2] == ["insert", table.name]}
    return {r["id"] for r in rows} | set(logged) | promised | {"new"}


def _status_ok(r: Dict[str, Any], status: str) -> bool:
    if status in ("active", "inactive"):
        return r["is_active"] == (status == "active")
    if status in ("available", "soldout"):
        return r["is_active"] and r["is_available"] == (status == "available")
    return True


def _toggle_active(table, key: str, what: str, fallback: str):
    active = request.form.get("active") == "1"
    error = _write(lambda conn: set_active(conn, table, key, active, request.form.get("version", 0, type=int),
                                           g.admin["username"]))
    flash(error or f"{what} {'diaktifkan' if active else 'dinonaktifkan'}.")
    return back(fallback)


def _remove(table, key: str, what: str, fallback: str):
    error = _write(lambda conn: remove(conn, table, key, request.form.get("version", 0, type=int), g.admin["username"]))
    flash(error or f"{what} dihapus. Masih bisa dikembalikan dari Riwayat.")
    return back(fallback)


# ---- Kantin -----------------------------------------------------------------------------------

def _canteen_rows(everything) -> List[Dict[str, Any]]:
    rows = {c["id"]: dict(c, merchant_count=0, total_items=0, available_items=0, min_price=None)
            for c in everything["canteens"]}
    owner = {m["id"]: m["canteen_id"] for m in everything["merchants"]}
    for m in everything["merchants"]:
        rows[m["canteen_id"]]["merchant_count"] += 1
    for it in everything["items"]:
        c = rows[owner[it["merchant_id"]]]
        c["total_items"] += 1
        if it["is_active"] and it["is_available"]:
            c["available_items"] += 1
            c["min_price"] = it["price"] if c["min_price"] is None else min(c["min_price"], it["price"])
    return sorted(rows.values(), key=lambda c: c["name"].lower())


@admin_bp.route("/canteens")
def canteens_list():
    with db() as conn:
        rows = _canteen_rows(load_all(conn))
    q, status = request.args.get("q", "").strip().lower(), request.args.get("status", "")
    rows = [c for c in rows if (not q or q in f"{c['name']} {c['faculty']}".lower()) and _status_ok(c, status)]
    return render_template("admin/canteens.html", pager=paginate(rows), statuses=STATUSES)


@admin_bp.route("/canteen/<canteen_id>", methods=["GET", "POST"])
def canteen(canteen_id: str):
    with db() as conn:
        everything = load_all(conn)
    info = next((c for c in _canteen_rows(everything) if c["id"] == canteen_id), None)
    if info is None and canteen_id != "new":
        abort(404)
    info = info or {"id": "", "name": "", "faculty": "", "map_query": "", "is_active": True, "version": 0,
                    "merchant_count": 0, "total_items": 0}
    errors: List[str] = []
    if request.method == "POST":
        f = request.form
        values = {"name": _text(f, "name", errors, "Nama kantin"), "faculty": _text(f, "faculty", errors, "Fakultas"),
                  "map_query": _text(f, "map_query", errors, "Posisi peta", required=False)}
        if any(c["name"].lower() == values["name"].lower() and c["id"] != info["id"] for c in everything["canteens"]):
            errors.append(f"Nama kantin \"{values['name']}\" sudah dipakai kantin lain.")
        if not errors:
            user, version = g.admin["username"], f.get("version", 0, type=int)
            if info["id"]:
                error = _write(lambda conn: update(conn, canteens, info["id"], values, version, user))
            else:
                error = _write(lambda conn: insert(conn, canteens, dict(
                    values, id=_unique(_slug(values["name"]), _taken(conn, canteens, everything["canteens"])),
                    position=len(everything["canteens"])), user))
            if error is None:
                flash(f"Kantin {values['name']} tersimpan.")
                return redirect(url_for("admin.canteens_list"))
            errors.append(error)
        info = dict(info, **values, version=f.get("version", 0, type=int))
    maps = maps_urls(info["id"], info["name"], info["map_query"]) if info["id"] else None
    return render_template("admin/canteen.html", canteen=info, maps=maps, errors=errors), 400 if errors else 200


@admin_bp.route("/canteen/<canteen_id>/active", methods=["POST"])
def canteen_active(canteen_id: str):
    return _toggle_active(canteens, canteen_id, "Kantin", "admin.canteens_list")


@admin_bp.route("/canteen/<canteen_id>/delete", methods=["POST"])
def canteen_delete(canteen_id: str):
    return _remove(canteens, canteen_id, "Kantin", "admin.canteens_list")


# ---- Stan -------------------------------------------------------------------------------------

def _merchant_rows(everything) -> List[Dict[str, Any]]:
    by_canteen = {c["id"]: c for c in everything["canteens"]}
    rows = {m["id"]: dict(m, canteen_name=by_canteen[m["canteen_id"]]["name"],
                          canteen_active=by_canteen[m["canteen_id"]]["is_active"], total_items=0, soldout=0)
            for m in everything["merchants"]}
    for it in everything["items"]:
        if it["is_active"]:
            rows[it["merchant_id"]]["total_items"] += 1
            rows[it["merchant_id"]]["soldout"] += not it["is_available"]
    return sorted(rows.values(), key=lambda m: (m["canteen_name"].lower(), m["name"].lower()))


@admin_bp.route("/merchants")
def merchants_list():
    with db() as conn:
        everything = load_all(conn)
    a = request.args
    q, status = a.get("q", "").strip().lower(), a.get("status", "")
    rows = [m for m in _merchant_rows(everything)
            if (not q or q in m["name"].lower()) and (not a.get("canteen") or m["canteen_id"] == a["canteen"])
            and _status_ok(m, status)
            and (a.get("stock") != "soldout" or m["soldout"]) and (a.get("stock") != "available" or not m["soldout"])]
    return render_template("admin/merchants.html", pager=paginate(rows), statuses=STATUSES,
                           canteens=sorted(everything["canteens"], key=lambda c: c["name"].lower()))


@admin_bp.route("/merchant/<merchant_id>", methods=["GET", "POST"])
def merchant(merchant_id: str):
    with db() as conn:
        everything = load_all(conn)
    info = next((m for m in _merchant_rows(everything) if m["id"] == merchant_id), None)
    if info is None and merchant_id != "new":
        abort(404)
    info = info or {"id": "", "name": "", "canteen_id": request.args.get("canteen", ""),
                    "description": "", "is_active": True, "version": 0, "total_items": 0}
    errors: List[str] = []
    if request.method == "POST":
        f = request.form
        values = {"name": _text(f, "name", errors, "Nama stan"),
                  "description": _text(f, "description", errors, "Deskripsi", required=False),
                  "canteen_id": f.get("canteen_id", "")}
        if values["canteen_id"] not in {c["id"] for c in everything["canteens"]}:
            errors.append("Pilih kantin.")
        if not errors:
            user, version = g.admin["username"], f.get("version", 0, type=int)
            key = info["id"]

            def change(conn):
                nonlocal key
                if info["id"]:
                    update(conn, merchants, key, values, version, user)
                else:
                    key = _unique(f"m_{values['canteen_id']}", _taken(conn, merchants, everything["merchants"]))
                    insert(conn, merchants, dict(values, id=key, rating=0.0, position=len(everything["merchants"])), user)
                stamp(conn, key)

            error = _write(change)
            if error is None:
                flash(f"Stan {values['name']} tersimpan." + ("" if info["id"] else " Sekarang tambahkan menunya."))
                return redirect(url_for("admin.merchants_list") if info["id"]
                                else url_for("admin.item", item_id="new", merchant=key))
            errors.append(error)
        info = dict(info, **values, version=f.get("version", 0, type=int))
    return render_template("admin/merchant.html", merchant=info, errors=errors,
                           canteens=sorted(everything["canteens"], key=lambda c: c["name"].lower())), \
        400 if errors else 200


@admin_bp.route("/merchant/<merchant_id>/active", methods=["POST"])
def merchant_active(merchant_id: str):
    return _toggle_active(merchants, merchant_id, "Stan", "admin.merchants_list")


@admin_bp.route("/merchant/<merchant_id>/delete", methods=["POST"])
def merchant_delete(merchant_id: str):
    return _remove(merchants, merchant_id, "Stan", "admin.merchants_list")


@admin_bp.route("/merchant/<merchant_id>/restock", methods=["POST"])
def restock_merchant(merchant_id: str):
    """Mark every active menu of one stall available again in one click."""
    def change(conn):
        stall = row(conn, merchants, merchant_id) or abort(404)
        for it in conn.execute(items.select().where(items.c.merchant_id == merchant_id, items.c.is_active,
                                                    items.c.is_available.is_(False))).mappings().all():
            update(conn, items, it["id"], {"is_available": True}, it["version"], g.admin["username"])
        stamp(conn, stall["id"])

    flash(_write(change) or "Semua menu stan ini dijual lagi.")
    return back("admin.merchants_list")


# ---- Menu -------------------------------------------------------------------------------------

def _item_rows(everything) -> List[Dict[str, Any]]:
    stalls = {m["id"]: m for m in _merchant_rows(everything)}
    labels = dict(CATEGORIES)
    return sorted((dict(it, merchant_name=stalls[it["merchant_id"]]["name"],
                        canteen_id=stalls[it["merchant_id"]]["canteen_id"],
                        canteen_name=stalls[it["merchant_id"]]["canteen_name"],
                        category_label=labels.get(it["category"], it["category"]),
                        tags=json.loads(it["dietary_tags"])) for it in everything["items"]),
                  key=lambda r: (r["canteen_name"].lower(), r["merchant_name"].lower(), r["position"]))


@admin_bp.route("/items")
def items_list():
    with db() as conn:
        everything = load_all(conn)
    a = request.args
    q = a.get("q", "").strip().lower()
    rows = [r for r in _item_rows(everything)
            if (not q or q in f"{r['name']} {r['merchant_name']}".lower())
            and (not a.get("canteen") or r["canteen_id"] == a["canteen"])
            and (not a.get("merchant") or r["merchant_id"] == a["merchant"])
            and (not a.get("category") or r["category"] == a["category"]) and _status_ok(r, a.get("status", ""))
            and (a.get("stock") not in ("available", "soldout") or r["is_available"] == (a["stock"] == "available"))]
    return render_template("admin/items.html", pager=paginate(rows), categories=CATEGORIES,
                           canteens=sorted(everything["canteens"], key=lambda c: c["name"].lower()),
                           merchants=_merchant_rows(everything))


def _item_from_form(form, errors: List[str]) -> Dict[str, Any]:
    name = _text(form, "name", errors, "Nama menu")
    out: Dict[str, Any] = {"name": name, "category": form.get("category", ""),
                           "description": _text(form, "description", errors, "Deskripsi", required=False),
                           "is_available": bool(form.get("available")),
                           "dietary_tags": sorted({t for t in form.getlist("tags") if t in dict(TAGS)})}
    if out["category"] not in dict(CATEGORIES):
        errors.append("Pilih kategori.")
    price, price_error = parse_budget(form.get("price", "").strip())
    out["price"] = form.get("price", "") if price_error else price
    if price_error:
        errors.append("Harga harus angka bulat lebih dari 0, misalnya 12000 atau 12.000.")
    out["satisfaction_score"] = _number(form.get("satisfaction_score", ""), 0, 100, errors,
                                        "Skor kepuasan harus angka 0 sampai 100.")
    calories = form.get("calories", "").strip()
    out["calories"] = int(calories) if calories.isdecimal() else (calories or None)
    if calories and not calories.isdecimal():
        errors.append("Kalori harus angka bulat atau dikosongkan.")
    return out


@admin_bp.route("/item/<item_id>", methods=["GET", "POST"])
def item(item_id: str):
    with db() as conn:
        everything = load_all(conn)
    stalls = _merchant_rows(everything)
    info = next((dict(i, dietary_tags=json.loads(i["dietary_tags"])) for i in everything["items"]
                 if i["id"] == item_id), None)
    if info is None and item_id != "new":
        abort(404)
    info = info or {"id": "", "merchant_id": request.args.get("merchant", ""), "is_available": True,
                    "dietary_tags": [], "version": 0}
    errors: List[str] = []
    if request.method == "POST":
        values = _item_from_form(request.form, errors)
        values["merchant_id"] = request.form.get("merchant_id", "")
        if values["merchant_id"] not in {m["id"] for m in stalls}:
            errors.append("Pilih stan.")
        if not errors:
            user, version = g.admin["username"], request.form.get("version", 0, type=int)
            stored = dict(values, dietary_tags=json.dumps(values["dietary_tags"]))

            def change(conn):
                if info["id"]:
                    update(conn, items, info["id"], stored, version, user)
                    stamp(conn, info["merchant_id"])
                else:
                    key = _unique(f"{values['merchant_id']}_item", _taken(conn, items, everything["items"]))
                    insert(conn, items, dict(stored, id=key, position=len(everything["items"])), user)
                stamp(conn, values["merchant_id"])

            error = _write(change)
            if error is None:
                flash(f"Menu {values['name']} tersimpan.")
                return redirect(url_for("admin.items_list", merchant=values["merchant_id"]))
            errors.append(error)
        info = dict(info, **values, version=request.form.get("version", 0, type=int))
    return render_template("admin/item.html", item=info, merchants=stalls, categories=CATEGORIES, tags=TAGS,
                           errors=errors), 400 if errors else 200


@admin_bp.route("/item/<item_id>/active", methods=["POST"])
def item_active(item_id: str):
    return _toggle_active(items, item_id, "Menu", "admin.items_list")


@admin_bp.route("/item/<item_id>/delete", methods=["POST"])
def item_delete(item_id: str):
    return _remove(items, item_id, "Menu", "admin.items_list")


@admin_bp.route("/item/<item_id>/toggle", methods=["POST"])
def toggle_item(item_id: str):
    """Sold out <-> available, the one change made every day."""
    def change(conn):
        it = row(conn, items, item_id) or abort(404)
        update(conn, items, item_id, {"is_available": not it["is_available"]},
               request.form.get("version", 0, type=int), g.admin["username"])
        stamp(conn, it["merchant_id"])

    error = _write(change)
    if error:
        flash(error)
    return back("admin.items_list")


# ---- Usulan relawan ----------------------------------------------------------------------------

def _shown(conn, key: str, value):
    """A stored value the way a reviewer reads it."""
    if key in ("canteen_id", "merchant_id") and value:
        return (row(conn, canteens if key == "canteen_id" else merchants, value) or {}).get("name", value)
    if key == "category":
        return dict(CATEGORIES).get(value, value)
    if key == "dietary_tags" and value:
        return ", ".join(dict(TAGS)[t] for t in json.loads(value) if t in dict(TAGS)) or "-"
    if isinstance(value, bool):
        return "Ya" if value else "Tidak"
    return "-" if value is None or value == "" else value


def _changes(conn, ops: List[list]) -> List[Dict[str, Any]]:
    """What each pending proposal would write, field by field: updates against the row as it is now,
    new rows with everything filled in."""
    out = []
    for op in ops:
        if op[0] == "update":
            current = row(conn, TABLES[op[1]], op[2]) or {}
            out += [{"field": FIELDS.get(k, k), "new": False, "before": _shown(conn, k, current.get(k)),
                     "after": _shown(conn, k, v)} for k, v in op[3].items() if current.get(k) != v]
        elif op[0] == "insert":
            out += [{"field": FIELDS[k], "new": True, "after": _shown(conn, k, v)}
                    for k, v in op[2].items() if k in FIELDS and v not in (None, "") and k != "rating"]
    return out


@admin_bp.route("/usulan")
def proposals_list():
    reviewer = g.admin["role"] != "kontributor"
    status = request.args.get("status", "pending" if reviewer else "")
    query = select(proposals).order_by(proposals.c.status != "pending", proposals.c.at.desc())
    if not reviewer:
        query = query.where(proposals.c.author == g.admin["username"])
    if status in ("pending", "approved", "rejected"):
        query = query.where(proposals.c.status == status)
    with db() as conn:
        rows = [dict(r) for r in conn.execute(query).mappings()]
        pager = paginate(rows)
        for p in pager["rows"]:
            ops = json.loads(p["ops"]) if p["status"] == "pending" else []
            p["changes"] = _changes(conn, ops)
            if any(op[:2] == ["remove", "merchants"] for op in ops):
                p["summary"] = _summary(conn, ops)  # menus added since it was sent go too
    return render_template("admin/proposals.html", pager=pager, reviewer=reviewer, status=status,
                           max_pending=MAX_PENDING)


@admin_bp.route("/usulan/<int:proposal_id>/<decision>", methods=["POST"])
def proposal_decide(proposal_id: int, decision: str):
    if g.admin["role"] == "kontributor":
        abort(403)
    if decision not in ("approve", "reject"):
        abort(404)
    user, note = g.admin["username"], " ".join(request.form.get("note", "").split())[:500]

    def change(conn):
        found = conn.execute(select(proposals).where(proposals.c.id == proposal_id)).mappings().first()
        if found is None:
            abort(404)
        if decision == "approve" and found["status"] == "pending":
            # History names both: who approved and whose proposal it was.
            replay(conn, json.loads(found["ops"]), f"{user} (usulan {found['author']})"[:60])
        done = conn.execute(sa_update(proposals).where(proposals.c.id == proposal_id, proposals.c.status == "pending")
                            .values(status="approved" if decision == "approve" else "rejected", reviewer=user,
                                    note=note, reviewed_at=datetime.now(timezone.utc)))
        if done.rowcount != 1:
            raise Blocked("Usulan ini sudah ditinjau admin lain.")

    error = _write(change)
    flash(error or ("Usulan disetujui dan sudah tampil di situs." if decision == "approve" else "Usulan ditolak."))
    return redirect(url_for("admin.proposals_list"))
