import json
import os
import re

import requests

from email_client import (
    download_attachments,
    get_account_configs,
    get_profile_email,
    list_labels,
    list_unread_messages,
    read_message,
)


def _safe_label(value):
    if not value:
        return ""
    return re.sub(r"[^A-Za-z0-9_-]+", "_", value).strip("_")


def main():
    print("Iniciando agente de correo Gmail (no leidos)...\n")

    accounts = get_account_configs()
    if not accounts:
        print("No hay cuentas configuradas (GMAIL_TOKEN_PATH o GMAIL_TOKEN_PATHS).")
        return

    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    output_path = os.path.join(base_dir, "unread_emails.json")
    attachments_dir = os.path.join(base_dir, "attachments")
    test_prefix = "prueba"
    use_test_prefix = True
    api_url = os.getenv("API_URL", "http://localhost:8000/emails")
    items = []
    include_account_prefix = len(accounts) > 1

    for idx, account in enumerate(accounts, start=1):
        label = account.get("label") or f"account_{idx}"
        safe_label = _safe_label(label)
        print(f"Cuenta: {label}")

        messages = list_unread_messages(
            max_results=20,
            client_path=account.get("client_path"),
            token_path=account.get("token_path")
        )

        if not messages:
            print(f"No se encontraron correos no leidos para {label}.")
            continue

        label_map = list_labels(
            client_path=account.get("client_path"),
            token_path=account.get("token_path")
        )
        account_email = get_profile_email(
            client_path=account.get("client_path"),
            token_path=account.get("token_path")
        )

        for m in messages:
            data = read_message(
                m["id"],
                label_map=label_map,
                client_path=account.get("client_path"),
                token_path=account.get("token_path")
            )

            prefix_parts = []
            if use_test_prefix:
                prefix_parts.append(test_prefix)
            if include_account_prefix and safe_label:
                prefix_parts.append(safe_label)
            prefix_parts.append(m["id"])
            name_prefix = "_".join(prefix_parts)

            saved_files = download_attachments(
                m["id"],
                attachments_dir,
                name_prefix=name_prefix,
                client_path=account.get("client_path"),
                token_path=account.get("token_path")
            )

            items.append({
                "id": m["id"],
                "account": label,
                "account_email": account_email,
                "id_area": 1,
                "from": data["from"],
                "from_name": data["from_name"],
                "from_email": data["from_email"],
                "cc": data["cc"],
                "subject": data["subject"],
                "date": data["date"],
                "labels": data["labels"],
                "body": data["body"],
                "attachments": [
                    a["filename"] for a in data["attachments"]
                ] if data["has_attachments"] else [],
                "saved_attachments": saved_files
            })

            print("=" * 80)
            print("FROM:", data["from"])
            print("CC:", data["cc"])
            print("SUBJECT:", data["subject"])
            print("TIENE ADJUNTOS?:", data["has_attachments"])

            if data["has_attachments"]:
                print("Adjuntos:")
                for a in data["attachments"]:
                    print(
                        f" - {a['filename']} | {a['mimeType']} | {a['size']} bytes"
                    )

            print("\nBODY (preview):")
            print(data["body_preview"])

    if not items:
        print("No se encontraron correos no leidos.")
        return

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2)

    print(f"\nGuardado en: {output_path}")

    try:
        res = requests.post(api_url, json=items, timeout=30)
        if res.ok:
            print(f"Insert OK: {res.json()}")
        else:
            print(f"Error API ({res.status_code}): {res.text}")
    except requests.RequestException as exc:
        print(f"Error conectando a la API: {exc}")


if __name__ == "__main__":
    main()
