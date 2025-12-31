Agente de correo (Gmail) + API de insercion

Requisitos
- Python 3.10+
- Credenciales de Gmail (client_secret.json) y token
- Acceso a SQL Server (pyodbc)

Instalacion
1) Crear y activar entorno virtual (opcional):
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
2) Instalar dependencias:
```powershell
pip install -r requirements.txt
```

Inicio rapido (consola)
1) Activar entorno virtual:
```powershell
.\.venv\Scripts\Activate.ps1
```
2) Definir variables de entorno (minimo Gmail):
```powershell
$env:GMAIL_CLIENT_SECRET_PATH="C:\ruta\client_secret.json"
$env:GMAIL_TOKEN_PATH="C:\ruta\token.json"
```
3) Levantar la API:
```powershell
python src\api.py
```
4) Ejecutar el lector de no leidos:
```powershell
python src\unread_main.py
```

Variables de entorno
- Gmail:
  - GMAIL_CLIENT_SECRET_PATH: ruta a client_secret.json
  - GMAIL_TOKEN_PATH: ruta a token.json
  - GMAIL_TOKEN_PATHS: lista separada por ; o , de rutas a token.json (multi cuenta)
  - GMAIL_ACCOUNT_LABELS: nombres para cada cuenta, mismo orden que GMAIL_TOKEN_PATHS
  - GMAIL_CLIENT_SECRET_PATHS: lista separada por ; o , si cada cuenta usa otro client_secret.json
- API (opcional):
  - API_URL: URL del endpoint para insertar (default http://localhost:8000/emails)
- API + SQL Server (src/api.py):
  - DB_SERVER, DB_NAME, DB_USER, DB_PASSWORD (si no, usa valores por defecto del codigo)
- Logs:
  - LOG_LEVEL (default INFO)
  - LOG_PAYLOAD=1 para mostrar el JSON completo recibido

Ejemplo de variables (PowerShell)
```powershell
$env:GMAIL_CLIENT_SECRET_PATH="C:\ruta\client_secret.json"
$env:GMAIL_TOKEN_PATH="C:\ruta\token.json"
$env:API_URL="http://localhost:8000/emails"
```

Ejemplo multi cuenta (PowerShell)
```powershell
$env:GMAIL_CLIENT_SECRET_PATH="C:\ruta\client_secret.json"
$env:GMAIL_TOKEN_PATHS="C:\ruta\token_gmail1.json;C:\ruta\token_gmail2.json;C:\ruta\token_gmail3.json"
$env:GMAIL_ACCOUNT_LABELS="ventas;soporte;rrhh"
```

Ejecutar lector de no leidos
```powershell
python src\unread_main.py
```
Esto genera `unread_emails.json`, descarga adjuntos a `attachments\` y hace POST al API.
Si configuras GMAIL_TOKEN_PATHS, procesa las cuentas de forma secuencial.

Ejecutar API (insercion a SQL Server)
```powershell
python src\api.py
```
La API queda escuchando en `http://localhost:8000/emails` usando Waitress.

Resumen de archivos y funciones
- `src/email_client.py`: cliente Gmail; funciones `get_account_configs`, `get_profile_email`, `list_latest_messages`, `list_unread_messages`, `list_labels`, `download_attachments`, `read_message`.
- `src/unread_main.py`: orquesta el flujo de no leidos, descarga adjuntos, genera `unread_emails.json` y hace POST a la API.
- `src/api.py`: endpoint `POST /emails` que valida, registra logs y hace insert en SQL Server.
- `src/db_config.py`: conexion a SQL Server con `pyodbc`.
- `src/main.py`: ejemplo basico para listar y mostrar correos recientes.
- `requirements.txt`: dependencias del proyecto.
