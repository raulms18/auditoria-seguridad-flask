# Auditoría y corrección de seguridad de una aplicación web (OWASP)

Auditoría de seguridad de **"Peluquería Aurora"**, una aplicación web de reserva de citas hecha con **Python + Flask + SQLite**.
El repositorio contiene las dos versiones de la aplicación y el informe técnico:

| Carpeta | Contenido |
|---|---|
| [`vulnerable/`](vulnerable) | Versión original con fallos de seguridad **intencionados** (uso educativo). |
| [`corregida/`](corregida) | Versión segura con todas las vulnerabilidades corregidas. |
| [`docs/Informe_Auditoria_Seguridad.pdf`](docs/Informe_Auditoria_Seguridad.pdf) | Informe técnico: resumen ejecutivo, tabla de vulnerabilidades, evidencias y medidas correctivas. |

> Proyecto académico del módulo de Ciberseguridad (DAM), realizado en equipo de 3 personas.

## Vulnerabilidades encontradas y cómo se corrigieron

| ID | Vulnerabilidad (OWASP) | Severidad | Qué pasaba en la versión vulnerable | Corrección aplicada |
|---|---|---|---|---|
| V1 | Control de acceso roto (A01) | Crítica | `/admin` se abría sin iniciar sesión y mostraba las contraseñas de todos los usuarios. | Comprobación de sesión y de rol `admin` (403 si no lo es); el panel ya no muestra contraseñas. |
| V2 | Contraseñas en texto plano (A02) | Crítica | Se guardaban tal cual en la base de datos. | Hash con `werkzeug.security` (`generate_password_hash` / `check_password_hash`). |
| V3 | SQL Injection (A03) | Crítica | El login concatenaba texto en la consulta: con el usuario `admin' --` se entraba sin contraseña. | Consultas parametrizadas (`WHERE username = ?`). |
| V4 | XSS almacenado (A03) | Alta | Los comentarios de las citas se mostraban con `\|safe`, ejecutando cualquier `<script>`. | Se elimina `\|safe`: Jinja escapa el contenido automáticamente. |
| V5 | Ausencia de protección CSRF | Media | Los formularios no tenían token: otra web podía enviar peticiones en nombre del usuario. | Token CSRF aleatorio por sesión, campo oculto en cada formulario y validación en todas las peticiones POST. |
| V6 | Enumeración de usuarios (A07) | Media | El login decía "Usuario no existe" o "Contraseña incorrecta". | Mensaje genérico: "Credenciales incorrectas". |
| V7 | Configuración insegura (A05) | Media | `SECRET_KEY` fija en el código, `debug=True` y usuario `admin/admin123`. | `SECRET_KEY` desde variable de entorno, `debug=False`, cookies `HttpOnly` + `SameSite=Lax`, contraseña de admin desde `ADMIN_PASSWORD` (o generada aleatoriamente) y sesión nueva tras el login. |

## Cómo ejecutarlo

Requisitos: Python 3.10 o superior.

```bash
cd corregida            # o: cd vulnerable
python -m venv .venv
.venv\Scripts\activate  # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
python init_db.py       # crea la base de datos y el usuario admin
python app.py           # abre http://127.0.0.1:5000
```

En la versión corregida puedes fijar la contraseña del administrador antes de crear la base de datos:

```bash
set ADMIN_PASSWORD=TuContraseñaSegura   # Windows  (Linux/Mac: export ADMIN_PASSWORD=...)
python init_db.py
```

Si no la defines, `init_db.py` genera una aleatoria y la muestra una sola vez por pantalla.

## Comprobaciones realizadas

| Prueba | Vulnerable | Corregida |
|---|---|---|
| Login con `admin' --` | Entra sin contraseña | Rechazado |
| Abrir `/admin` sin sesión | 200 (acceso total) | Redirige al login |
| Abrir `/admin` con un usuario normal | — | 403 Prohibido |
| Comentario `<script>alert(1)</script>` | Se ejecuta | Se muestra como texto |
| Enviar un formulario sin token CSRF | Aceptado | 400 Rechazado |

> ⚠️ La carpeta `vulnerable/` es insegura a propósito. No la despliegues en un servidor público.

## Tecnologías

Python · Flask · Jinja2 · SQLite · Werkzeug · OWASP Top 10
