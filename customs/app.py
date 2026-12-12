from contextlib import closing
from decimal import Decimal
from io import BytesIO
import json
import re
import secrets
import sqlite3
from pathlib import Path

from flask import (
    Flask, abort, jsonify, redirect, render_template, request, send_file, session, url_for,
)

from .catalog import CODE_SOURCE, EDITION, HS_LABELS, validate_hs
from .documents import ABOUT, COMMON, FIELDS, SCHEMAS, UnreadablePDF, read_candidates
from .extract import dataset, extract, train
from .samples import DEMOS, demo_documents

MAX_PDF = 3 * 1024 * 1024
SCHEMA = """
CREATE TABLE IF NOT EXISTS packets (
    id INTEGER PRIMARY KEY, title TEXT NOT NULL, reviewed INTEGER NOT NULL DEFAULT 0,
    revision INTEGER NOT NULL DEFAULT 0, note TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS documents (
    packet_id INTEGER NOT NULL REFERENCES packets(id), kind TEXT NOT NULL, pdf BLOB NOT NULL,
    fields TEXT NOT NULL, original TEXT NOT NULL, warning TEXT NOT NULL,
    PRIMARY KEY (packet_id, kind)
);
"""


def normalize(field, value):
    if field == "weight" and re.fullmatch(r"[0-9]{1,8}(?:[.,][0-9]{1,3})?(?:\s*kg)?", value, re.I):
        amount = Decimal(re.sub(r"\s*kg$", "", value, flags=re.I).replace(",", "."))
        return amount if amount > 0 else None
    if field == "packages" and re.fullmatch(r"[0-9]{1,8}", value) and int(value) > 0:
        return int(value)
    if field == "awb" and re.fullmatch(r"(?:[0-9]{3}-?[0-9]{8})", value):
        return value.replace("-", "")
    if field not in COMMON:
        return value.strip() or None
    return None


def checks(documents):
    problems = []
    notices = []
    for doc in documents:
        for field in SCHEMAS[doc["kind"]]:
            if normalize(field, doc["fields"].get(field, "")) is None:
                problems.append(f"{doc['kind']} · {FIELDS[field]} kosong atau format salah.")
        if doc["kind"] in ("PIB", "PEB"):
            code, goods = (doc["fields"].get(field, "") for field in ("hs", "goods"))
            if code and goods:
                status, description = validate_hs(code, goods)
                notices.append((HS_LABELS[status], description))
                if status == "malformed":
                    problems.append("Format kode HS harus berisi delapan digit.")
                elif status != "matched":
                    problems.append("Periksa kode dan uraian barang terhadap referensi.")
    for field in COMMON:
        values = [(doc["kind"], doc["fields"].get(field, "")) for doc in documents]
        distinct = {normalize(field, value) for _, value in values} - {None}
        if len(distinct) > 1:
            difference = ", ".join(f"{kind} {value}" for kind, value in values)
            problems.append(f"{FIELDS[field]} berbeda antar dokumen: {difference}.")
    return problems, notices


def create_app(runtime=".runtime"):
    runtime = Path(runtime)
    runtime.mkdir(parents=True, exist_ok=True)
    database = runtime / "review.sqlite3"
    model = train(dataset(runtime / "dataset"))
    app = Flask(__name__)
    app.config.update(SECRET_KEY=secrets.token_hex(32), MAX_CONTENT_LENGTH=10 * 1024 * 1024,
                      SESSION_COOKIE_SAMESITE="Strict", TRUSTED_HOSTS=["localhost", "127.0.0.1"])

    def connect():
        db = sqlite3.connect(database)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        return db

    with closing(connect()) as db:
        db.executescript(SCHEMA)

    @app.before_request
    def protect_forms():
        if "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe(32)
        if request.method == "POST" and not secrets.compare_digest(
            request.form.get("csrf", ""), session["csrf"]
        ):
            abort(400, "Formulir kedaluwarsa. Muat ulang halaman.")

    @app.after_request
    def response_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'"
        )
        return response

    def insert(title, files):
        rows = []
        for kind, pdf in files:
            warning = ""
            try:
                proposed = extract(kind, read_candidates(pdf), model)
            except UnreadablePDF as error:
                proposed, warning = {}, str(error)
            fields = {field: row["value"] for field, row in proposed.items()}
            rows.append((kind, pdf, json.dumps(fields), json.dumps(proposed), warning))
        with closing(connect()) as db, db:
            identifier = db.execute("INSERT INTO packets(title) VALUES (?)", (title,)).lastrowid
            db.executemany("INSERT INTO documents VALUES (?, ?, ?, ?, ?, ?)",
                           [(identifier, *row) for row in rows])
        return redirect(url_for("review", packet_id=identifier), code=303)

    def load(db, packet_id):
        packet = db.execute("SELECT * FROM packets WHERE id = ?", (packet_id,)).fetchone()
        if packet is None:
            abort(404)
        rows = db.execute(
            "SELECT kind, fields, original, warning FROM documents WHERE packet_id = ? ORDER BY rowid",
            (packet_id,),
        )
        documents = [{**dict(row), "fields": json.loads(row["fields"]),
                      "original": json.loads(row["original"])} for row in rows]
        return packet, documents

    @app.get("/")
    def index():
        with closing(connect()) as db:
            packets = db.execute("SELECT * FROM packets ORDER BY id DESC LIMIT 25").fetchall()
        return render_template("index.html", demos=DEMOS, packets=packets, about=ABOUT)

    @app.post("/demo/<name>")
    def demo(name):
        if name not in DEMOS:
            abort(404)
        return insert(DEMOS[name], [(kind, pdf) for kind, pdf, _ in demo_documents(name)])

    @app.post("/upload")
    def upload():
        kind = request.form.get("direction")
        if kind not in ("PIB", "PEB"):
            abort(400, "Pilih PIB atau PEB.")
        files = []
        for field, name in (("declaration", kind), ("manifest", "Manifest"), ("awb", "AWB")):
            upload_file = request.files.get(field)
            if upload_file is None:
                abort(400, f"Unggah dokumen {name}.")
            data = upload_file.stream.read(MAX_PDF + 1)
            if len(data) > MAX_PDF or not data.startswith(b"%PDF-"):
                abort(400, f"{name} harus berupa PDF dengan ukuran maksimal 3 MB.")
            files.append((name, data))
        return insert(f"Kiriman {kind}", files)

    @app.route("/review/<int:packet_id>", methods=["GET", "POST"])
    def review(packet_id):
        with closing(connect()) as db, db:
            packet, documents = load(db, packet_id)
            if request.method == "POST":
                if request.form.get("revision") != str(packet["revision"]):
                    abort(409, "Kiriman sudah berubah. Muat ulang dan periksa kembali.")
                note = request.form.get("note", "").strip()[:1000]
                for doc in documents:
                    doc["fields"] = {
                        field: request.form.get(f"{doc['kind']}.{field}", "").strip()[:250]
                        for field in SCHEMAS[doc["kind"]]
                    }
                problems, _ = checks(documents)
                complete = request.form.get("action") == "finish" and not problems
                updated = db.execute(
                    """UPDATE packets SET reviewed = ?, note = ?, revision = revision + 1
                    WHERE id = ? AND revision = ?""",
                    (int(complete), note, packet_id, packet["revision"]),
                )
                if updated.rowcount != 1:
                    abort(409, "Kiriman sudah berubah. Muat ulang dan periksa kembali.")
                for doc in documents:
                    db.execute("UPDATE documents SET fields = ? WHERE packet_id = ? AND kind = ?",
                               (json.dumps(doc["fields"]), packet_id, doc["kind"]))
                return redirect(url_for("review", packet_id=packet_id), code=303)
        problems, notices = checks(documents)
        return render_template("review.html", packet=packet, documents=documents, fields=FIELDS,
                               schemas=SCHEMAS, about=ABOUT, problems=problems, notices=notices,
                               edition=EDITION, code_source=CODE_SOURCE)

    @app.get("/review/<int:packet_id>/pdf/<kind>")
    def original(packet_id, kind):
        with closing(connect()) as db:
            row = db.execute("SELECT pdf FROM documents WHERE packet_id = ? AND kind = ?",
                             (packet_id, kind)).fetchone()
        if row is None:
            abort(404)
        return send_file(BytesIO(row["pdf"]), mimetype="application/pdf", as_attachment=True,
                         download_name=f"{kind}.pdf")

    @app.get("/review/<int:packet_id>/export")
    def export(packet_id):
        with closing(connect()) as db:
            db.execute("BEGIN")
            packet, documents = load(db, packet_id)
        if not packet["reviewed"] or checks(documents)[0]:
            abort(409, "Selesaikan pemeriksaan sebelum mengekspor.")
        response = jsonify(shipment=packet_id, reference=EDITION, note=packet["note"],
                           documents=[{"kind": doc["kind"], "fields": doc["fields"]}
                                      for doc in documents])
        response.headers["Content-Disposition"] = f'attachment; filename="kiriman-{packet_id}.json"'
        return response

    return app
