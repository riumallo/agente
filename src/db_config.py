import os
import pyodbc
from dotenv import load_dotenv

load_dotenv()

server = os.getenv("DB_SERVER", "192.140.57.108")
database = os.getenv("DB_NAME", "homeconsulting")
username = os.getenv("DB_USER", "sa")
password = os.getenv("DB_PASSWORD", "Soporte123")


def get_connection():
    conn_str = (
        "DRIVER={SQL Server};"
        f"SERVER={server};"
        f"DATABASE={database};"
        f"UID={username};"
        f"PWD={password};"
    )
    return pyodbc.connect(conn_str)
