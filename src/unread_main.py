import json
import os

import requests

from email_client import (
    download_attachments,
    list_labels,
    list_unread_messages,
    read_message,
)


def main():
    print("Iniciando agente de correo Gmail (no leidos)...\n")

    messages = list_unread_messages(max_results=20)

    if not messages:
        print("No se encontraron correos no leidos.")
        return

    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    output_path = os.path.join(base_dir, "unread_emails.json")
    attachments_dir = os.path.join(base_dir, "attachments")
    test_prefix = "prueba"
    use_test_prefix = True
    api_url = os.getenv("API_URL", "http://localhost:8000/emails")
    items = []

    label_map = list_labels()

    for m in messages:
        data = read_message(m["id"], label_map=label_map)

        name_prefix = (
            f"{test_prefix}_{m['id']}" if use_test_prefix else m["id"]
        )
        saved_files = download_attachments(
            m["id"],
            attachments_dir,
            name_prefix=name_prefix
        )

        items.append({
            "id": m["id"],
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
