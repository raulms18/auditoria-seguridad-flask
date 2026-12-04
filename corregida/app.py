import os
import secrets
import sqlite3
from flask import Flask, render_template, request, redirect, session, url_for, abort
from werkzeug.security import generate_password_hash, check_password_hash

# ============================================================
#  APP SEGURA (VERSIÓN CORREGIDA)
# ============================================================

app = Flask(__name__)

# 🔐 SECRET_KEY segura desde entorno
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", os.urandom(32))

# 🔐 Cookies más seguras
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)

DB_PATH = os.path.join(app.instance_path, "pelu.db")
os.makedirs(app.instance_path, exist_ok=True)


# ============================================================
# 🔐 PROTECCIÓN CSRF
# Cada sesión recibe un token aleatorio que se incluye como campo
# oculto en todos los formularios. Toda petición POST debe traerlo.
# ============================================================

def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def comprobar_csrf():
    if request.method == "POST":
        enviado = request.form.get("csrf_token", "")
        esperado = session.get("csrf_token", "")
        if not esperado or not secrets.compare_digest(enviado, esperado):
            abort(400, description="Token CSRF no válido.")


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.get("/")
def index():
    return render_template("index.html")


# ============================================================
# REGISTRO SEGURO
# ============================================================

@app.get("/register")
def register_form():
    return render_template("register.html")


@app.post("/register")
def register_post():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    full_name = request.form.get("full_name", "").strip()

    if not username or not password or not full_name:
        return render_template("register.html", error="Todos los campos son obligatorios.")

    hashed_password = generate_password_hash(password)

    with db() as conn:
        try:
            conn.execute(
                "INSERT INTO users(username, password, full_name, role) VALUES(?,?,?,?)",
                (username, hashed_password, full_name, "user"),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            return render_template("register.html", error="Error en el registro.")

    return redirect(url_for("login_form"))


# ============================================================
# LOGIN SEGURO (SIN SQL INJECTION)
# ============================================================

@app.get("/login")
def login_form():
    return render_template("login.html")


@app.post("/login")
def login_post():
    username = request.form.get("username", "")
    password = request.form.get("password", "")

    with db() as conn:
        row = conn.execute(
            "SELECT id, username, full_name, role, password FROM users WHERE username = ?",
            (username,),
        ).fetchone()

    # 🔐 Mensaje genérico (evita enumeración)
    if row is None or not check_password_hash(row["password"], password):
        return render_template("login.html", error="Credenciales incorrectas.")

    # 🔐 Nueva sesión tras el login (evita fijación de sesión)
    session.clear()
    session["user_id"] = int(row["id"])
    session["username"] = row["username"]
    session["role"] = row["role"]

    return redirect(url_for("dashboard"))


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


# ============================================================
# DASHBOARD
# ============================================================

@app.get("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login_form"))

    with db() as conn:
        citas = conn.execute(
            "SELECT id, fecha, hora, servicio, comentario, username "
            "FROM citas ORDER BY id DESC LIMIT 20"
        ).fetchall()

    return render_template("dashboard.html", citas=citas)


# ============================================================
# CREAR CITA (SIN XSS)
# ============================================================

@app.post("/cita")
def crear_cita():
    if "user_id" not in session:
        return redirect(url_for("login_form"))

    fecha = request.form.get("fecha", "")
    hora = request.form.get("hora", "")
    servicio = request.form.get("servicio", "")
    comentario = request.form.get("comentario", "")

    with db() as conn:
        conn.execute(
            "INSERT INTO citas(fecha, hora, servicio, comentario, username) VALUES(?,?,?,?,?)",
            (fecha, hora, servicio, comentario, session.get("username")),
        )
        conn.commit()

    return redirect(url_for("dashboard"))


# ============================================================
# PANEL ADMIN PROTEGIDO
# ============================================================

@app.get("/admin")
def admin_panel():
    if "user_id" not in session:
        return redirect(url_for("login_form"))

    if session.get("role") != "admin":
        abort(403)

    with db() as conn:
        # 🔐 NO mostramos password
        users = conn.execute(
            "SELECT id, username, full_name, role FROM users ORDER BY id"
        ).fetchall()

        citas = conn.execute(
            "SELECT id, fecha, hora, servicio, comentario, username FROM citas ORDER BY id DESC"
        ).fetchall()

    return render_template("admin.html", users=users, citas=citas)


if __name__ == "__main__":
    app.run(debug=False)