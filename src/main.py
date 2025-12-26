from email_client import list_latest_messages, read_message


def main():
    print("Iniciando agente de correo Gmail...\n")

    # Obtener los últimos 5 correos
    messages = list_latest_messages(max_results=5)

    if not messages:
        print("No se encontraron correos.")
        return

    for m in messages:
        data = read_message(m["id"])

        print("=" * 80)
        print("FROM:", data["from"])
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


if __name__ == "__main__":
    main()
