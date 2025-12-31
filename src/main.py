from email_client import get_account_configs, list_latest_messages, read_message


def main():
    print("Iniciando agente de correo Gmail...\n")

    accounts = get_account_configs()
    if not accounts:
        print("No hay cuentas configuradas (GMAIL_TOKEN_PATH o GMAIL_TOKEN_PATHS).")
        return

    include_account_label = len(accounts) > 1

    for idx, account in enumerate(accounts, start=1):
        label = account.get("label") or f"account_{idx}"
        if include_account_label:
            print(f"Cuenta: {label}")

        messages = list_latest_messages(
            max_results=5,
            client_path=account.get("client_path"),
            token_path=account.get("token_path")
        )

        if not messages:
            if include_account_label:
                print(f"No se encontraron correos para {label}.")
                continue
            print("No se encontraron correos.")
            return

        for m in messages:
            data = read_message(
                m["id"],
                client_path=account.get("client_path"),
                token_path=account.get("token_path")
            )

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
