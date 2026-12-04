\
import os
import sqlite3
from flask import Flask, render_template, request, redirect, session, url_for

# ============================================================
#  APP VULNERABLE (USO EDUCATIVO)
#  Contiene vulnerabilidades intencionadas:
#  - SQL Injection (login)
#  - Contraseñas en texto plano
#  - XSS almacenado (comentarios se renderizan como "safe")
#  - Acceso directo a /admin sin comprobar sesión/rol
#  - Enumeración de usuarios (mensajes distintos)
# ============================================================

app = Flask(__name__)
app.secret_key = "dev-secret-key"  # ⚠️ clave débil y fija (intencional)

DB_PATH = os.path.join(app.instance_path, "pelu.db")
os.makedirs(app.instance_path, exist_ok=True)


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/register")
def register_form():
    return render_template("register.html")


@app.post("/register")
def register_post():
    username = request.form.get("username", "")
    password = request.form.get("password", "")
    full_name = request.form.get("full_name", "")

    # ⚠️ Sin validación robusta (intencional)
    with db() as conn:
        try:
            conn.execute(
                "INSERT INTO users(username, password, full_name, role) VALUES(?,?,?,?)",
                (username, password, full_name, "user"),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            return render_template("register.html", error="Ese usuario ya existe.")

    return redirect(url_for("login_form"))


@app.get("/login")
def login_form():
    return render_template("login.html")


@app.post("/login")
def login_post():
    username = request.form.get("username", "")
    password = request.form.get("password", "")

    # ❌ SQL Injection intencional: concatenación directa
    query = (
        "SELECT id, username, full_name, role FROM users "
        "WHERE username = '" + username + "' AND password = '" + password + "'"
    )

    with db() as conn:
        # ⚠️ En algunos payloads esto permite bypass de autenticación
        row = conn.execute(query).fetchone()

    # ❌ Enumeración: mensajes distintos
    if row is None:
        # ¿Existe el usuario?
        with db() as conn:
            exists = conn.execute(
                "SELECT 1 FROM users WHERE username = ?", (username,)
            ).fetchone()
        if exists:
            return render_template("login.html", error="Contraseña incorrecta.")
        return render_template("login.html", error="Usuario no existe.")

    session["user_id"] = int(row["id"])
    session["username"] = row["username"]
    session["role"] = row["role"]
    return redirect(url_for("dashboard"))


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.get("/dashboard")
def dashboard():
    # ⚠️ Solo comprueba que haya sesión, pero no el rol
    if "user_id" not in session:
        return redirect(url_for("login_form"))

    with db() as conn:
        citas = conn.execute(
            "SELECT id, fecha, hora, servicio, comentario, username "
            "FROM citas ORDER BY id DESC LIMIT 20"
        ).fetchall()
    return render_template("dashboard.html", citas=citas)


@app.post("/cita")
def crear_cita():
    if "user_id" not in session:
        return redirect(url_for("login_form"))

    fecha = request.form.get("fecha", "")
    hora = request.form.get("hora", "")
    servicio = request.form.get("servicio", "")
    comentario = request.form.get("comentario", "")

    # ⚠️ El comentario se mostrará luego sin escapar (XSS almacenado)
    with db() as conn:
        conn.execute(
            "INSERT INTO citas(fecha, hora, servicio, comentario, username) VALUES(?,?,?,?,?)",
            (fecha, hora, servicio, comentario, session.get("username")),
        )
        conn.commit()

    return redirect(url_for("dashboard"))


@app.get("/admin")
def admin_panel():
    # ❌ Acceso directo sin verificar autenticación/rol (intencional)
    with db() as conn:
        users = conn.execute(
            "SELECT id, username, full_name, role, password FROM users ORDER BY id"
        ).fetchall()
        citas = conn.execute(
            "SELECT id, fecha, hora, servicio, comentario, username FROM citas ORDER BY id DESC"
        ).fetchall()
    return render_template("admin.html", users=users, citas=citas)


if __name__ == "__main__":
    app.run(debug=True)
