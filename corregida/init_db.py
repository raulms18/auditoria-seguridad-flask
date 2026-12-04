import os
import secrets
import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash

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

    cur = conn.execute("SELECT 1 FROM users WHERE username = 'admin'")
    if cur.fetchone() is None:
        # 🔐 Sin contraseñas fijas en el código: se toma de ADMIN_PASSWORD
        # o se genera una aleatoria que se muestra una sola vez.
        admin_password = os.environ.get("ADMIN_PASSWORD") or secrets.token_urlsafe(12)
        hashed = generate_password_hash(admin_password)
        conn.execute(
            "INSERT INTO users(username, password, full_name, role) VALUES(?,?,?,?)",
            ("admin", hashed, "Administrador", "admin"),
        )
        print("[OK] Admin creado con password hasheada")
        if not os.environ.get("ADMIN_PASSWORD"):
            print(f"[INFO] Contraseña generada para 'admin': {admin_password}")
    else:
        print("[OK] Admin ya existe")

    conn.commit()
    conn.close()
    print(f"[OK] BD lista en: {DB_PATH}")


if __name__ == "__main__":
    main()