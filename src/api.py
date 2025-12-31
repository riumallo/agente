import json
import logging
import os
import re
from datetime import datetime
from email.utils import getaddresses, parsedate_to_datetime

from flask import Flask, jsonify, request

from db_config import get_connection

app = Flask(__name__)

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LOG_PAYLOAD = os.getenv("LOG_PAYLOAD", "0") == "1"
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

logging.basicConfig(level=LOG_LEVEL, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("emails-api")

INSERT_TAREA_SQL = """
INSERT INTO Tarea_principal (
    id_usuario,
    asunto,
    etiqueta,
    nombre_cliente,
    id_area,
    fecha,
    cuerpo,
    correo_remitente,
    correo_recibido,
    id_estado,
    fecha_recibido_correo
) OUTPUT INSERTED.id
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""

INSERT_ADJUNTO_SQL = """
INSERT INTO Tarea_adjuntos (id_tareaPrincipal, nombreArchivo)
VALUES (?, ?)
"""

INSERT_COPIA_SQL = """
INSERT INTO Tarea_email_copias (id_asunto, correo)
VALUES (?, ?)
"""


def normalize_date(value):
    if not value:
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        text = str(value).strip()
        if not text:
            return None
        if DATE_RE.match(text):
            try:
                dt = datetime.strptime(text, "%Y-%m-%d")
            except ValueError:
                return None
        else:
            try:
                dt = datetime.fromisoformat(text)
            except ValueError:
                try:
                    dt = parsedate_to_datetime(text)
                except (TypeError, ValueError):
                    return None
    if dt is None:
        return None
    if dt.tzinfo is not None:
        dt = dt.replace(tzinfo=None)
    return dt.replace(microsecond=0)


def extract_items(payload):
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        emails = payload.get("emails")
        if isinstance(emails, list):
            return emails
        return [payload]
    return None


def truncate(value, max_len):
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    return text[:max_len]


def resolve_from_email(item):
    value = truncate(item.get("from_email"), 128)
    if value:
        return value
    raw = item.get("from")
    if not raw:
        return None
    addresses = getaddresses([raw])
    if not addresses:
        return None
    return truncate(addresses[0][1], 128)


def parse_cc_list(value):
    if not value:
        return []
    if isinstance(value, list):
        return [truncate(v, 240) for v in value if truncate(v, 240)]
    addresses = getaddresses([value])
    return [truncate(email, 240) for _, email in addresses if truncate(email, 240)]


def labels_to_etiqueta(labels):
    if not labels:
        return None
    if isinstance(labels, str):
        raw = labels
    else:
        raw = ", ".join(str(label) for label in labels if label)
    return truncate(raw, 120)


def get_attachment_names(item):
    names = []
    attachments = item.get("attachments", [])
    if isinstance(attachments, list):
        for entry in attachments:
            if isinstance(entry, str):
                name = truncate(entry, 220)
                if name:
                    names.append(name)
            elif isinstance(entry, dict):
                name = truncate(entry.get("filename"), 220)
                if name:
                    names.append(name)

    if not names:
        saved = item.get("saved_attachments", [])
        if isinstance(saved, list):
            for path in saved:
                base = os.path.basename(str(path))
                name = truncate(base, 220)
                if name:
                    names.append(name)

    return names


def build_principal_params(item):
    id_area = item.get("id_area", 1)
    try:
        id_area = int(id_area)
    except (TypeError, ValueError):
        id_area = 1

    from_email = resolve_from_email(item)
    correo_recibido = truncate(item.get("correo_recibido"), 128) or "myanez@gmail.com"
    correo_remitente = truncate(item.get("correo_remitente"), 128) or from_email

    fecha = normalize_date(item.get("date"))
    return (
        None,
        truncate(item.get("subject"), 500),
        labels_to_etiqueta(item.get("labels")),
        truncate(item.get("from_name"), 240),
        id_area,
        fecha,
        item.get("body"),
        correo_remitente,
        correo_recibido,
        1,
        fecha,
    )


@app.post("/emails")
def receive_emails():
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "JSON invalido"}), 400

    items = extract_items(payload)
    if items is None:
        return jsonify({"error": "Formato invalido"}), 400
    if any(not isinstance(item, dict) for item in items):
        return jsonify({"error": "Cada item debe ser un objeto"}), 400

    logger.info("POST /emails - items=%s", len(items))
    for idx, item in enumerate(items, start=1):
        subject = truncate(item.get("subject"), 80) or ""
        from_name = truncate(item.get("from_name"), 80) or ""
        date_value = normalize_date(item.get("date"))
        attachments = get_attachment_names(item)
        cc_list = parse_cc_list(item.get("cc"))
        logger.info(
            "Item %s: subject='%s' from='%s' date='%s' attachments=%s cc=%s",
            idx,
            subject,
            from_name,
            date_value,
            len(attachments),
            len(cc_list),
        )
        if LOG_PAYLOAD:
            logger.info("Item %s payload: %s", idx, json.dumps(item, ensure_ascii=True))

    inserted = 0
    with get_connection() as conn:
        cursor = conn.cursor()
        for item in items:
            params = build_principal_params(item)
            cursor.execute(INSERT_TAREA_SQL, params)
            row = cursor.fetchone()
            if not row:
                continue
            tarea_id = int(row[0])

            for name in get_attachment_names(item):
                cursor.execute(INSERT_ADJUNTO_SQL, (tarea_id, name))

            for email in parse_cc_list(item.get("cc")):
                cursor.execute(INSERT_COPIA_SQL, (tarea_id, email))

            inserted += 1
        conn.commit()

    logger.info("Insertados=%s", inserted)
    return jsonify({"inserted": inserted})


if __name__ == "__main__":
    from waitress import serve

    serve(app, host="0.0.0.0", port=8000)
