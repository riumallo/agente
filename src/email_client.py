import os
import base64
from email.utils import parseaddr, parsedate_to_datetime
from dotenv import load_dotenv

from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

load_dotenv()

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


def _decode_base64(data):
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def _format_date_ymd(value):
    if not value:
        return ""
    try:
        dt = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return value
    if dt is None:
        return value
    return dt.date().isoformat()


def _get_service():
    creds = None

    client_path = os.getenv("GMAIL_CLIENT_SECRET_PATH")
    token_path = os.getenv("GMAIL_TOKEN_PATH")

    if not client_path or not os.path.exists(client_path):
        raise FileNotFoundError("❌ No se encontró client_secret.json")

    if token_path and os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(client_path, SCOPES)
            creds = flow.run_local_server(port=0)

        os.makedirs(os.path.dirname(token_path), exist_ok=True)
        with open(token_path, "w", encoding="utf-8") as f:
            f.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def list_latest_messages(max_results=5):
    service = _get_service()
    res = service.users().messages().list(
        userId="me",
        maxResults=max_results
    ).execute()
    return res.get("messages", [])


def list_unread_messages(max_results=20):
    service = _get_service()
    res = service.users().messages().list(
        userId="me",
        q="is:unread",
        maxResults=max_results
    ).execute()
    return res.get("messages", [])


def list_labels():
    service = _get_service()
    res = service.users().labels().list(userId="me").execute()
    return {l["id"]: l["name"] for l in res.get("labels", [])}


def download_attachments(message_id, output_dir, name_prefix=None):
    service = _get_service()
    msg = service.users().messages().get(
        userId="me",
        id=message_id,
        format="full"
    ).execute()

    os.makedirs(output_dir, exist_ok=True)
    saved_files = []
    attachment_index = 0

    def save_file(filename, raw_bytes):
        nonlocal attachment_index
        attachment_index += 1

        safe_name = os.path.basename(filename) if filename else f"attachment_{attachment_index}"
        prefix = name_prefix if name_prefix is not None else message_id
        output_name = f"{prefix}_{safe_name}" if prefix else safe_name
        output_path = os.path.join(output_dir, output_name)

        with open(output_path, "wb") as f:
            f.write(raw_bytes)

        saved_files.append(output_path)

    def walk(part):
        filename = part.get("filename")
        body = part.get("body", {})
        data = body.get("data")
        attachment_id = body.get("attachmentId")

        if filename:
            if data:
                raw = _decode_base64(data)
                save_file(filename, raw)
            elif attachment_id:
                res = service.users().messages().attachments().get(
                    userId="me",
                    messageId=message_id,
                    id=attachment_id
                ).execute()
                raw = _decode_base64(res.get("data", ""))
                save_file(filename, raw)

        for p in part.get("parts", []) or []:
            walk(p)

    walk(msg["payload"])
    return saved_files


def read_message(message_id, label_map=None):
    service = _get_service()
    msg = service.users().messages().get(
        userId="me",
        id=message_id,
        format="full"
    ).execute()

    label_ids = msg.get("labelIds", [])
    if label_map is None:
        label_map = list_labels()
    labels = [label_map.get(label_id, label_id) for label_id in label_ids]

    headers = {
        h["name"].lower(): h["value"]
        for h in msg["payload"].get("headers", [])
    }

    subject = headers.get("subject", "")
    sender = headers.get("from", "")
    sender_name, sender_email = parseaddr(sender)
    cc = headers.get("cc", "")
    date_raw = headers.get("date", "")
    date = _format_date_ymd(date_raw)

    has_attachments = False
    attachments = []

    def walk(part):
        nonlocal has_attachments
        filename = part.get("filename")
        body = part.get("body", {})
        if filename:
            has_attachments = True
            attachments.append({
                "filename": filename,
                "mimeType": part.get("mimeType"),
                "size": body.get("size", 0)
            })
        for p in part.get("parts", []) or []:
            walk(p)

    walk(msg["payload"])

    def extract_text(part):
        if part.get("mimeType") == "text/plain" and "data" in part.get("body", {}):
            return base64.urlsafe_b64decode(
                part["body"]["data"]
            ).decode("utf-8", errors="replace")

        for p in part.get("parts", []) or []:
            text = extract_text(p)
            if text:
                return text
        return ""

    body_text = extract_text(msg["payload"])

    return {
        "from": sender,
        "from_name": sender_name,
        "from_email": sender_email,
        "cc": cc,
        "subject": subject,
        "date": date,
        "labels": labels,
        "body": body_text,
        "body_preview": body_text[:400],
        "has_attachments": has_attachments,
        "attachments": attachments
    }
