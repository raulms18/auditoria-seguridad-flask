\
import os
import sqlite3
from pathlib import Path

# Inicializa la BD para la APP VULNERABLE
# - Password en texto plano (intencional)
# - Usuario admin por defecto

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
DB_PATH = INSTANCE_DIR / "pelu.db"

INSTANCE_DIR.mkdir(parents=True, exist_ok=True)

schema = """
CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS citas(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL,
    hora TEXT NOT NULL,
    servicio TEXT NOT NULL,
    comentario TEXT NOT NULL,
    username TEXT NOT NULL
);
"""

def main():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(schema)

    # Seed admin si no existe
    cur = conn.execute("SELECT 1 FROM users WHERE username = 'admin'")
    if cur.fetchone() is None:
        conn.execute(
            "INSERT INTO users(username, password, full_name, role) VALUES(?,?,?,?)",
            ("admin", "admin123", "Administrador", "admin"),
        )
        print("[OK] Admin creado: admin / admin123")
    else:
        print("[OK] Admin ya existe")

    conn.commit()
    conn.close()
    print(f"[OK] BD lista en: {DB_PATH}")

if __name__ == "__main__":
    main()
