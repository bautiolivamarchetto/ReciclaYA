import base64
import binascii
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import sqlite3
import time
import uuid
from contextlib import closing
from datetime import datetime, time as datetime_time, timedelta, timezone
from email.parser import BytesParser
from email.policy import default
from functools import partial
from http.cookies import CookieError, SimpleCookie
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
from urllib.parse import parse_qs, unquote, urlsplit


ROOT = Path(__file__).resolve().parent
ASSETS_DIR = ROOT / "assets"
UPLOADS_DIR = Path(os.environ.get("CRITERIO_UPLOADS_DIR", str(ROOT / "uploads")))
DB_PATH = Path(os.environ.get("CRITERIO_DB_PATH", str(ROOT / "criterio.sqlite3")))
PORT = int(os.environ.get("PORT", "8000"))
ADMIN_EMAIL = os.environ.get("CRITERIO_ADMIN_EMAIL", "criterio.latam@gmail.com").strip().lower()
LOCAL_TZ = timezone(timedelta(hours=-3), "ART")
SESSION_SECONDS = 12 * 60 * 60
MAX_JSON_BYTES = 64 * 1024
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
PASSWORD_ITERATIONS = 310_000
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PLAN_CODE_RE = re.compile(r"^[A-Z0-9_-]{2,20}$")
LINK_KEY_RE = re.compile(r"^[A-Za-z0-9_-]{1,80}$")
PHONE_RE = re.compile(r"^[0-9+() .-]{0,40}$")

CONTENT_LABELS = {
    "site_title": "Título de la pestaña del navegador",
    "brand_name": "Nombre de marca",
    "brand_caption": "Bajada junto al logo",
    "menu_label": "Botón del menú móvil",
    "hero_eyebrow": "Frase superior de inicio",
    "hero_title": "Título principal",
    "hero_lead": "Texto de presentación",
    "solutions_eyebrow": "Frase superior de soluciones",
    "solutions_title": "Título de soluciones",
    "solutions_lead": "Presentación de soluciones",
    "chip_title": "Etiqueta flotante",
    "chip_text": "Texto flotante",
    "method_eyebrow": "Frase superior de metodología",
    "method_title": "Título de metodología",
    "method_lead": "Descripción de metodología",
    "step1_title": "Paso 1: título",
    "step1_text": "Paso 1: descripción",
    "step2_title": "Paso 2: título",
    "step2_text": "Paso 2: descripción",
    "step3_title": "Paso 3: título",
    "step3_text": "Paso 3: descripción",
    "contact_eyebrow": "Frase superior de contacto",
    "about_quote": "Frase destacada",
    "about_text": "Texto sobre Criterio",
    "contact_title": "Título de contacto",
    "contact_text": "Texto de contacto",
    "footer_note": "Texto del pie de página",
    "advisor_title": "Título del chat orientador",
    "advisor_welcome": "Bienvenida del chat",
    "advisor_start": "Botón para comenzar el chat",
    "advisor_question_stage": "Chat: pregunta sobre la etapa",
    "advisor_option_stage_start": "Chat: opción etapa START",
    "advisor_option_stage_grow": "Chat: opción etapa GROW",
    "advisor_option_stage_scale": "Chat: opción etapa SCALE",
    "advisor_option_stage_invest": "Chat: opción etapa INVEST",
    "advisor_question_challenge": "Chat: pregunta sobre el desafío",
    "advisor_option_challenge_start": "Chat: opción desafío START",
    "advisor_option_challenge_grow": "Chat: opción desafío GROW",
    "advisor_option_challenge_scale": "Chat: opción desafío SCALE",
    "advisor_option_challenge_invest": "Chat: opción desafío INVEST",
    "advisor_question_goal": "Chat: pregunta sobre el objetivo",
    "advisor_option_goal_start": "Chat: opción objetivo START",
    "advisor_option_goal_grow": "Chat: opción objetivo GROW",
    "advisor_option_goal_scale": "Chat: opción objetivo SCALE",
    "advisor_option_goal_invest": "Chat: opción objetivo INVEST",
    "advisor_recommendation_reason": "Chat: explicación de la recomendación",
    "advisor_recommendation_label": "Chat: etiqueta de recomendación",
    "advisor_meeting_label": "Chat: enlace para agendar",
    "advisor_reset_label": "Chat: botón para reiniciar",
    "advisor_unavailable": "Chat: solución no disponible",
    "booking_page_title": "Reserva: título de pestaña",
    "booking_eyebrow": "Reserva: frase superior",
    "booking_title": "Reserva: título principal",
    "booking_intro": "Reserva: descripción",
    "booking_back_label": "Reserva: enlace para volver",
    "booking_availability_title": "Reserva: título de horarios",
    "booking_date_label": "Reserva: etiqueta de fecha",
    "booking_loading_dates": "Reserva: carga de fechas",
    "booking_no_dates": "Reserva: sin fechas disponibles",
    "booking_availability_empty": "Reserva: aviso sin horarios",
    "booking_notice": "Reserva: nota de zona horaria y calendario",
    "booking_details_title": "Reserva: título de datos",
    "booking_name_label": "Reserva: campo de nombre",
    "booking_email_label": "Reserva: campo de correo",
    "booking_company_label": "Reserva: campo de empresa",
    "booking_notes_label": "Reserva: campo de consulta",
    "booking_confirm_label": "Reserva: botón de confirmación",
    "booking_solution_prefix": "Reserva: etiqueta de solución",
    "booking_solution_notes": "Reserva: texto inicial de consulta",
    "booking_selected_time": "Reserva: horario seleccionado",
    "booking_select_time": "Reserva: instrucción para elegir horario",
    "booking_saved": "Reserva: confirmación",
    "booking_saved_status": "Reserva: estado de confirmación",
}

DEFAULT_CONTENT = {
    "site_title": "CRITERIO — Consultoría estratégica",
    "brand_name": "CRITERIO",
    "brand_caption": "Consultoría estratégica",
    "menu_label": "Menú",
    "hero_eyebrow": "Consultoría para empresas",
    "hero_title": "Tu próximo paso empieza con más claridad.",
    "hero_lead": "Acompañamos a quienes lideran empresas a ordenar la gestión, tomar mejores decisiones y avanzar con un rumbo compartido.",
    "solutions_eyebrow": "Soluciones Criterio",
    "solutions_title": "Un crecimiento sólido se construye desde adentro.",
    "solutions_lead": "Conectamos estrategia, personas y números para que las mejoras funcionen en el día a día de tu empresa.",
    "chip_title": "CRITERIO / 01",
    "chip_text": "Avanzar con intención",
    "method_eyebrow": "Cómo trabajamos",
    "method_title": "Primero entendemos. Después, avanzamos juntos.",
    "method_lead": "Sin recetas cerradas: nos involucramos con las personas y la realidad de cada empresa para que el cambio tenga sentido y continuidad.",
    "step1_title": "Escuchar y entender",
    "step1_text": "Conversamos con quienes conocen el negocio y ponemos sobre la mesa el desafío real.",
    "step2_title": "Dar estructura",
    "step2_text": "Ordenamos la información, definimos prioridades y acordamos objetivos posibles.",
    "step3_title": "Avanzar en conjunto",
    "step3_text": "Acompañamos la implementación y ajustamos el rumbo con lo que aprendemos en el camino.",
    "contact_eyebrow": "Hablemos",
    "about_quote": "Una buena decisión empieza por hacer las preguntas correctas.",
    "about_text": "Criterio es una consultora cercana a quienes hacen empresa. Combinamos mirada estratégica y trabajo concreto para transformar problemas cotidianos en decisiones mejor informadas.",
    "contact_title": "¿Qué necesita tu empresa para dar el próximo paso?",
    "contact_text": "Contanos brevemente qué estás buscando y coordinamos una primera charla.",
    "footer_note": "Estrategia, gestión y planificación para empresas.",
    "advisor_title": "Orientador Criterio",
    "advisor_welcome": "Te ayudo a identificar qué solución puede acompañar mejor el momento de tu empresa.",
    "advisor_start": "Empezar orientación",
    "advisor_question_stage": "¿En qué momento está tu proyecto?",
    "advisor_option_stage_start": "Tengo una idea, todavía sin empresa",
    "advisor_option_stage_grow": "La empresa opera, pero depende mucho de mí",
    "advisor_option_stage_scale": "Ya tenemos equipo y procesos; queremos expandirnos",
    "advisor_option_stage_invest": "Buscamos capital o queremos llegar a inversores",
    "advisor_question_challenge": "¿Qué desafío ocupa más lugar hoy?",
    "advisor_option_challenge_start": "Validar el modelo y empezar",
    "advisor_option_challenge_grow": "Ordenar roles, procesos y gestión",
    "advisor_option_challenge_scale": "Aumentar capacidad y crecer a nuevos mercados",
    "advisor_option_challenge_invest": "Preparar números y propuesta para inversores",
    "advisor_question_goal": "¿Qué resultado te gustaría alcanzar primero?",
    "advisor_option_goal_start": "Lanzar una propuesta viable",
    "advisor_option_goal_grow": "Delegar y profesionalizar la empresa",
    "advisor_option_goal_scale": "Escalar operaciones o ventas",
    "advisor_option_goal_invest": "Conseguir inversión para el proyecto",
    "advisor_recommendation_reason": "Por la etapa que describiste ({stage}), la prioridad que marcaste ({challenge}) y tu objetivo de {goal}, {plan} parece el mejor punto de partida. {summary}",
    "advisor_recommendation_label": "Recomendación:",
    "advisor_meeting_label": "Agendar una reunión",
    "advisor_reset_label": "Empezar de nuevo",
    "advisor_unavailable": "No hay una solución publicada para esa recomendación. Escribinos y la revisamos con vos.",
    "booking_page_title": "Agendar una reunión | CRITERIO",
    "booking_eyebrow": "Una conversación, un próximo paso",
    "booking_title": "Agendar una reunión",
    "booking_intro": "Elegí un día y horario disponible para conversar sobre el próximo paso de tu empresa.",
    "booking_back_label": "Volver al sitio",
    "booking_availability_title": "1. Elegí cuándo",
    "booking_date_label": "Día disponible",
    "booking_loading_dates": "Cargando horarios…",
    "booking_no_dates": "Sin días disponibles",
    "booking_availability_empty": "Todavía no hay horarios publicados. Escribinos para coordinar.",
    "booking_notice": "Horarios expresados en Argentina (UTC−3). La sincronización automática con Google Calendar todavía no está configurada.",
    "booking_details_title": "2. Tus datos",
    "booking_name_label": "Nombre y apellido",
    "booking_email_label": "Correo",
    "booking_company_label": "Empresa (opcional)",
    "booking_notes_label": "¿Qué te gustaría conversar? (opcional)",
    "booking_confirm_label": "Confirmar reunión",
    "booking_solution_prefix": "Consulta por",
    "booking_solution_notes": "Me interesa conversar sobre CRITERIO {solution}.",
    "booking_selected_time": "Seleccionaste las {time}.",
    "booking_select_time": "Elegí uno de los horarios disponibles.",
    "booking_saved": "La reunión quedó reservada para {date} a las {time}. La reserva quedó registrada.",
    "booking_saved_status": "Horario reservado.",
}

DEFAULT_SETTINGS = {
    "logo_url": "/assets/criterio-logo.png",
    "hero_image_url": "/assets/progreso-profesional.png",
    "contact_email": "",
    "contact_phone": "",
    "contact_whatsapp": "",
    "theme_background": "#ffffff",
    "theme_ink": "#1d3348",
    "theme_text": "#435465",
    "theme_muted": "#748292",
    "theme_blue": "#3974d4",
    "theme_blue_dark": "#285db4",
    "theme_blue_pale": "#eff5ff",
    "theme_line": "#e6ebf1",
}

DEFAULT_PLANS = [
    {
        "code": "START",
        "name": "CRITERIO START",
        "tagline": "De una idea a una empresa.",
        "summary": "Convertí una oportunidad en un proyecto claro, validado y listo para empezar.",
        "price": "Consultar",
        "features": ["Modelo de negocio", "Planificación estratégica", "Estructura societaria y fiscal", "Organización inicial", "Presupuesto y flujo de fondos", "Acompañamiento a emprendedores y startups", "Validación de la idea y del producto mínimo (MVP)"],
        "sort_order": 1,
    },
    {
        "code": "GROW",
        "name": "CRITERIO GROW",
        "tagline": "De empresa en marcha a organización profesionalizada.",
        "summary": "Ordená la gestión y construí una estructura que no dependa de una sola persona.",
        "price": "Consultar",
        "features": ["Planificación y objetivos", "Gestión de personas", "Evaluaciones de desempeño", "KPI y tableros", "ERP y procesos", "Gestión contable e impositiva", "Dirección de proyectos e implementaciones"],
        "sort_order": 2,
    },
    {
        "code": "SCALE",
        "name": "CRITERIO SCALE",
        "tagline": "De empresa profesionalizada a empresa preparada para escalar.",
        "summary": "Prepará el negocio para crecer con procesos, información y equipos que acompañen.",
        "price": "Consultar",
        "features": ["Control de gestión", "Proyecciones financieras", "Rentabilidad y flujo de caja", "Estructura organizacional", "Indicadores de desempeño", "Oficina de proyectos y hoja de ruta de crecimiento"],
        "sort_order": 3,
    },
    {
        "code": "INVEST",
        "name": "CRITERIO INVEST",
        "tagline": "Preparación de empresas y proyectos para inversores.",
        "summary": "Presentá tu oportunidad con información ordenada, supuestos claros y un plan sólido.",
        "price": "Consultar",
        "features": ["Business plan", "Proyecciones financieras", "Información contable confiable", "Diagnóstico fiscal y societario", "Presentación de oportunidades de inversión"],
        "sort_order": 4,
    },
]

WEEKDAYS = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")
PUBLIC_ROOT_FILES = {
    "index.html",
    "admin.html",
    "booking.html",
    "site-data.json",
    "googlea630e2447917a374.html",
}
DEFAULT_IMAGE_URLS = {"/assets/criterio-logo.png", "/assets/progreso-profesional.png"}


class RequestError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def connect_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=5)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    with closing(connect_db()) as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS site_content (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS site_links (
                key TEXT PRIMARY KEY,
                label TEXT NOT NULL,
                href TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                tagline TEXT NOT NULL,
                summary TEXT NOT NULL,
                price TEXT NOT NULL,
                features TEXT NOT NULL,
                sort_order INTEGER NOT NULL DEFAULT 0,
                active INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS site_sections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                button_label TEXT NOT NULL DEFAULT '',
                button_href TEXT NOT NULL DEFAULT '',
                sort_order INTEGER NOT NULL DEFAULT 0,
                active INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS uploads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL UNIQUE,
                content_type TEXT NOT NULL,
                uploaded_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS weekly_availability (
                weekday INTEGER PRIMARY KEY CHECK (weekday BETWEEN 0 AND 6),
                active INTEGER NOT NULL DEFAULT 0,
                start_time TEXT NOT NULL DEFAULT '09:00',
                end_time TEXT NOT NULL DEFAULT '17:00'
            );
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL,
                company TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '',
                starts_at TEXT NOT NULL,
                ends_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'confirmed',
                created_at TEXT NOT NULL
            );
            CREATE UNIQUE INDEX IF NOT EXISTS one_confirmed_booking_per_slot
                ON bookings(starts_at) WHERE status = 'confirmed';
            CREATE TABLE IF NOT EXISTS admin_sessions (
                token_hash TEXT PRIMARY KEY,
                expires_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS site_versions (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                snapshot TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        defaults = {
            **{f"content:{key}": value for key, value in DEFAULT_CONTENT.items()},
            **{f"setting:{key}": value for key, value in DEFAULT_SETTINGS.items()},
            "admin_email": ADMIN_EMAIL,
            "cookie_secret": secrets.token_hex(32),
            "admin_password_hash": "",
            "slot_minutes": "30",
        }
        for key, value in defaults.items():
            db.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, value))
        if os.environ.get("CRITERIO_ADMIN_EMAIL"):
            db.execute(
                "UPDATE settings SET value = ? WHERE key = 'admin_email'",
                (ADMIN_EMAIL,),
            )
        for plan in DEFAULT_PLANS:
            db.execute(
                """
                INSERT OR IGNORE INTO plans
                    (code, name, tagline, summary, price, features, sort_order, active)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    plan["code"],
                    plan["name"],
                    plan["tagline"],
                    plan["summary"],
                    plan["price"],
                    json.dumps(plan["features"], ensure_ascii=False),
                    plan["sort_order"],
                ),
            )
        for weekday in range(7):
            db.execute(
                "INSERT OR IGNORE INTO weekly_availability (weekday) VALUES (?)",
                (weekday,),
            )
        db.commit()


def get_setting(db, key, default=""):
    row = db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(db, key, value):
    db.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, str(value)),
    )


def make_password_hash(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS)
    return f"pbkdf2_sha256${PASSWORD_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password, encoded):
    try:
        algorithm, iterations, salt_hex, digest_hex = encoded.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations),
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual, expected)


def clean_text(value, label, maximum=1000, required=False):
    if not isinstance(value, str):
        raise RequestError(400, f"El campo «{label}» no es válido.")
    value = value.strip()
    if required and not value:
        raise RequestError(400, f"Completá el campo «{label}».")
    if len(value) > maximum:
        raise RequestError(400, f"El campo «{label}» supera el límite permitido.")
    return value


def public_plan(row):
    return {
        "id": row["id"],
        "code": row["code"],
        "name": row["name"],
        "tagline": row["tagline"],
        "summary": row["summary"],
        "price": row["price"],
        "features": json.loads(row["features"]),
        "sort_order": row["sort_order"],
        "active": bool(row["active"]),
    }


def public_section(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "body": row["body"],
        "button_label": row["button_label"],
        "button_href": row["button_href"],
        "sort_order": row["sort_order"],
        "active": bool(row["active"]),
    }


def content_values(db):
    result = dict(DEFAULT_CONTENT)
    for row in db.execute("SELECT key, value FROM site_content"):
        result[row["key"]] = row["value"]
    return result


def settings_values(db):
    result = dict(DEFAULT_SETTINGS)
    for key in DEFAULT_SETTINGS:
        result[key] = get_setting(db, f"setting:{key}", result[key])
    return result


def link_values(db):
    return {
        row["key"]: {"label": row["label"], "href": row["href"]}
        for row in db.execute("SELECT key, label, href FROM site_links")
    }


def save_previous_version(db):
    db.execute("BEGIN IMMEDIATE")
    settings = settings_values(db)
    assets = {}
    for key in ("logo_url", "hero_image_url"):
        match = re.fullmatch(r"/uploads/([a-f0-9]{32}\.(?:png|jpg|webp))", settings[key])
        if not match:
            continue
        filename = match.group(1)
        row = db.execute(
            "SELECT content_type, uploaded_at FROM uploads WHERE filename = ?",
            (filename,),
        ).fetchone()
        path = (UPLOADS_DIR / filename).resolve()
        if row and path.parent == UPLOADS_DIR.resolve() and path.is_file():
            assets[filename] = {
                "content_type": row["content_type"],
                "uploaded_at": row["uploaded_at"],
                "data": base64.b64encode(path.read_bytes()).decode("ascii"),
            }
    snapshot = {
        "content": [dict(row) for row in db.execute("SELECT key, value FROM site_content")],
        "settings": settings,
        "links": [dict(row) for row in db.execute("SELECT key, label, href FROM site_links")],
        "plans": [dict(row) for row in db.execute("SELECT * FROM plans ORDER BY id")],
        "sections": [dict(row) for row in db.execute("SELECT * FROM site_sections ORDER BY sort_order, id")],
        "availability": [
            dict(row) for row in db.execute("SELECT * FROM weekly_availability ORDER BY weekday")
        ],
        "slot_minutes": get_setting(db, "slot_minutes", "30"),
        "assets": assets,
    }
    db.execute(
        """
        INSERT INTO site_versions (id, snapshot, created_at)
        VALUES (1, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            snapshot = excluded.snapshot,
            created_at = excluded.created_at
        """,
        (
            json.dumps(snapshot, ensure_ascii=False),
            datetime.now(LOCAL_TZ).isoformat(timespec="seconds"),
        ),
    )


def restore_site_version(db, snapshot):
    for filename, asset in snapshot["assets"].items():
        if not re.fullmatch(r"[a-f0-9]{32}\.(?:png|jpg|webp)", filename):
            raise RequestError(409, "La versión anterior contiene una imagen no válida.")
        try:
            image_data = base64.b64decode(asset["data"], validate=True)
        except (binascii.Error, KeyError, TypeError, ValueError) as exc:
            raise RequestError(409, "La versión anterior contiene una imagen dañada.") from exc
        if len(image_data) > MAX_UPLOAD_BYTES:
            raise RequestError(409, "La versión anterior contiene una imagen demasiado grande.")
        path = (UPLOADS_DIR / filename).resolve()
        if path.parent != UPLOADS_DIR.resolve():
            raise RequestError(409, "La ruta de una imagen de la versión anterior no es válida.")
        path.write_bytes(image_data)
        db.execute(
            """
            INSERT INTO uploads (filename, content_type, uploaded_at)
            VALUES (?, ?, ?)
            ON CONFLICT(filename) DO UPDATE SET
                content_type = excluded.content_type,
                uploaded_at = excluded.uploaded_at
            """,
            (filename, asset["content_type"], asset["uploaded_at"]),
        )

    db.execute("DELETE FROM site_content")
    db.executemany(
        "INSERT INTO site_content (key, value) VALUES (?, ?)",
        [(row["key"], row["value"]) for row in snapshot["content"]],
    )
    for key in DEFAULT_SETTINGS:
        set_setting(db, f"setting:{key}", snapshot["settings"][key])
    set_setting(db, "slot_minutes", snapshot["slot_minutes"])

    db.execute("DELETE FROM site_links")
    db.executemany(
        "INSERT INTO site_links (key, label, href) VALUES (?, ?, ?)",
        [(row["key"], row["label"], row["href"]) for row in snapshot["links"]],
    )
    db.execute("DELETE FROM plans")
    db.executemany(
        """
        INSERT INTO plans
            (id, code, name, tagline, summary, price, features, sort_order, active)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                row["id"],
                row["code"],
                row["name"],
                row["tagline"],
                row["summary"],
                row["price"],
                row["features"],
                row["sort_order"],
                row["active"],
            )
            for row in snapshot["plans"]
        ],
    )
    db.execute("DELETE FROM site_sections")
    db.executemany(
        """
        INSERT INTO site_sections
            (id, title, body, button_label, button_href, sort_order, active)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                row["id"],
                row["title"],
                row["body"],
                row["button_label"],
                row["button_href"],
                row["sort_order"],
                row["active"],
            )
            for row in snapshot.get("sections", [])
        ],
    )
    db.execute("DELETE FROM weekly_availability")
    db.executemany(
        """
        INSERT INTO weekly_availability (weekday, active, start_time, end_time)
        VALUES (?, ?, ?, ?)
        """,
        [
            (row["weekday"], row["active"], row["start_time"], row["end_time"])
            for row in snapshot["availability"]
        ],
    )


def get_slots(db, days=30):
    duration = int(get_setting(db, "slot_minutes", "30"))
    now = datetime.now(LOCAL_TZ)
    windows = {
        row["weekday"]: row
        for row in db.execute("SELECT * FROM weekly_availability")
    }
    booked = {
        row["starts_at"]
        for row in db.execute(
            "SELECT starts_at FROM bookings WHERE status = 'confirmed'"
        )
    }
    slots = []
    for offset in range(days):
        current_date = now.date() + timedelta(days=offset)
        window = windows.get(current_date.weekday())
        if not window or not window["active"]:
            continue
        start = datetime.combine(current_date, datetime_time.fromisoformat(window["start_time"]), LOCAL_TZ)
        close = datetime.combine(current_date, datetime_time.fromisoformat(window["end_time"]), LOCAL_TZ)
        while start + timedelta(minutes=duration) <= close:
            starts_at = start.isoformat(timespec="minutes")
            if start > now and starts_at not in booked:
                slots.append(
                    {
                        "starts_at": starts_at,
                        "date": start.date().isoformat(),
                        "time": start.strftime("%H:%M"),
                    }
                )
            start += timedelta(minutes=duration)
    return slots


class CriterioHandler(SimpleHTTPRequestHandler):
    server_version = "Criterio/1.0"

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
            "script-src 'self' 'unsafe-inline'; connect-src 'self'; base-uri 'self'; "
            "form-action 'self'; frame-ancestors 'self'",
        )
        super().end_headers()

    def translate_path(self, path):
        relative = PurePosixPath(unquote(urlsplit(path).path).lstrip("/"))
        if not relative.parts:
            return str(ROOT / "index.html")
        if any(part in ("", ".", "..") for part in relative.parts):
            return str(ROOT / "__not_found__")
        if len(relative.parts) == 2 and relative.parts[0] == "uploads":
            candidate = (UPLOADS_DIR / relative.parts[1]).resolve()
            if candidate.parent == UPLOADS_DIR.resolve():
                return str(candidate)
            return str(ROOT / "__not_found__")
        candidate = (ROOT / Path(*relative.parts)).resolve()
        try:
            candidate.relative_to(ROOT.resolve())
        except ValueError:
            return str(ROOT / "__not_found__")
        if len(relative.parts) == 1 and relative.name in PUBLIC_ROOT_FILES:
            return str(candidate)
        if len(relative.parts) == 2 and relative.parts[0] == "assets" and candidate.parent == ASSETS_DIR.resolve():
            return str(candidate)
        return str(ROOT / "__not_found__")

    def send_page(self, filename):
        path = ROOT / filename
        if not path.is_file():
            self.send_json(404, {"error": "No se encontró la página."})
            return
        content = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def send_json(self, status, payload, headers=None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if headers:
            for name, value in headers.items():
                self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def request_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise RequestError(400, "El tamaño de la solicitud no es válido.") from exc
        if length < 1 or length > MAX_JSON_BYTES:
            raise RequestError(413, "La solicitud está vacía o es demasiado grande.")
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RequestError(400, "El contenido JSON no es válido.") from exc
        if not isinstance(data, dict):
            raise RequestError(400, "El formato de la solicitud no es válido.")
        return data

    def same_origin(self):
        origin = self.headers.get("Origin")
        host = self.headers.get("Host", "").casefold()
        if not origin or not host:
            return False
        parsed = urlsplit(origin)
        return parsed.scheme in ("http", "https") and parsed.netloc.casefold() == host

    def loopback_request(self):
        try:
            return ipaddress.ip_address(self.client_address[0]).is_loopback
        except ValueError:
            return False

    def current_session(self, db):
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
        except CookieError:
            return None
        morsel = cookie.get("criterio_session")
        if not morsel:
            return None
        parts = morsel.value.split(".", 1)
        if len(parts) != 2:
            return None
        token, signature = parts
        secret = get_setting(db, "cookie_secret")
        expected = hmac.new(secret.encode("utf-8"), token.encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        row = db.execute(
            "SELECT expires_at FROM admin_sessions WHERE token_hash = ?",
            (token_hash,),
        ).fetchone()
        if not row or row["expires_at"] < int(time.time()):
            return None
        return token_hash

    def require_admin(self, db):
        if self.current_session(db):
            return True
        self.send_json(401, {"error": "Iniciá sesión para continuar."})
        return False

    def serve_api(self, path, query):
        with closing(connect_db()) as db:
            if path == "/api/health":
                self.send_json(200, {"ok": True})
                return
            if path == "/api/setup-status":
                configured = bool(get_setting(db, "admin_password_hash"))
                self.send_json(
                    200,
                    {
                        "configured": configured,
                        "email": get_setting(db, "admin_email", ADMIN_EMAIL),
                    },
                )
                return
            if path == "/api/session":
                authenticated = bool(self.current_session(db))
                self.send_json(200, {"authenticated": authenticated})
                return
            if path == "/api/site":
                plans = [
                    public_plan(row)
                    for row in db.execute(
                        "SELECT * FROM plans WHERE active = 1 ORDER BY sort_order, id"
                    )
                ]
                self.send_json(
                    200,
                    {
                        "content": content_values(db),
                        "links": link_values(db),
                        "plans": plans,
                        "sections": [
                            public_section(row)
                            for row in db.execute(
                                "SELECT * FROM site_sections WHERE active = 1 ORDER BY sort_order, id"
                            )
                        ],
                        "settings": settings_values(db),
                    },
                )
                return
            if path == "/api/availability":
                params = parse_qs(query)
                try:
                    days = int(params.get("days", ["30"])[0])
                except ValueError:
                    raise RequestError(400, "El rango de fechas no es válido.")
                if days < 1 or days > 45:
                    raise RequestError(400, "El rango debe ser de 1 a 45 días.")
                self.send_json(
                    200,
                    {"slots": get_slots(db, days), "timezone": "America/Argentina/Buenos_Aires"},
                )
                return
            if path == "/api/admin/state":
                if not self.require_admin(db):
                    return
                previous_version = db.execute(
                    "SELECT created_at FROM site_versions WHERE id = 1"
                ).fetchone()
                plans = [
                    public_plan(row)
                    for row in db.execute("SELECT * FROM plans ORDER BY sort_order, id")
                ]
                bookings = [
                    dict(row)
                    for row in db.execute(
                        "SELECT * FROM bookings ORDER BY starts_at DESC LIMIT 200"
                    )
                ]
                availability = [
                    dict(row)
                    for row in db.execute("SELECT * FROM weekly_availability ORDER BY weekday")
                ]
                uploads = [
                    {
                        "id": row["id"],
                        "filename": row["filename"],
                        "url": f"/uploads/{row['filename']}",
                        "uploaded_at": row["uploaded_at"],
                    }
                    for row in db.execute("SELECT * FROM uploads ORDER BY id DESC")
                ]
                self.send_json(
                    200,
                    {
                        "admin_email": get_setting(db, "admin_email", ADMIN_EMAIL),
                        "content": content_values(db),
                        "content_labels": CONTENT_LABELS,
                        "links": link_values(db),
                        "plans": plans,
                        "sections": [
                            public_section(row)
                            for row in db.execute(
                                "SELECT * FROM site_sections ORDER BY sort_order, id"
                            )
                        ],
                        "settings": settings_values(db),
                        "availability": availability,
                        "slot_minutes": int(get_setting(db, "slot_minutes", "30")),
                        "bookings": bookings,
                        "uploads": uploads,
                        "previous_version": {
                            "available": previous_version is not None,
                            "created_at": previous_version["created_at"] if previous_version else None,
                        },
                    },
                )
                return
        if path.startswith("/api/"):
            self.send_json(404, {"error": "No se encontró ese recurso."})
        else:
            self.path = path
            super().do_GET()

    def do_GET(self):
        parsed = urlsplit(self.path)
        if parsed.path == "/admin":
            self.send_page("admin.html")
            return
        if parsed.path == "/agendar":
            self.send_page("booking.html")
            return
        try:
            if parsed.path.startswith("/api/"):
                self.serve_api(parsed.path, parsed.query)
            else:
                super().do_GET()
        except RequestError as exc:
            self.send_json(exc.status, {"error": exc.message})
        except sqlite3.Error as exc:
            self.log_error("Database error: %s", exc)
            self.send_json(500, {"error": "No se pudo leer la información. Intentá nuevamente."})

    def login(self, data, db):
        if not get_setting(db, "admin_password_hash"):
            raise RequestError(409, "Primero completá la configuración inicial en /admin.")
        email = clean_text(data.get("email"), "correo", 254, required=True).lower()
        password = data.get("password")
        if not isinstance(password, str) or not password or len(password) > 256:
            raise RequestError(400, "Ingresá una contraseña válida.")
        admin_email = get_setting(db, "admin_email", ADMIN_EMAIL)
        encoded = get_setting(db, "admin_password_hash")
        email_matches = hmac.compare_digest(email, admin_email)
        password_matches = verify_password(password, encoded)
        if not email_matches or not password_matches:
            raise RequestError(401, "El correo o la contraseña no coinciden.")
        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        expires_at = int(time.time()) + SESSION_SECONDS
        db.execute("DELETE FROM admin_sessions WHERE expires_at < ?", (int(time.time()),))
        db.execute(
            "INSERT INTO admin_sessions (token_hash, expires_at) VALUES (?, ?)",
            (token_hash, expires_at),
        )
        db.commit()
        secret = get_setting(db, "cookie_secret")
        signature = hmac.new(secret.encode("utf-8"), token.encode("utf-8"), hashlib.sha256).hexdigest()
        self.send_json(
            200,
            {"ok": True},
            {
                "Set-Cookie": (
                    f"criterio_session={token}.{signature}; Path=/; Max-Age={SESSION_SECONDS}; "
                    "HttpOnly; SameSite=Strict"
                )
            },
        )

    def setup_admin(self, data, db):
        if not self.loopback_request():
            raise RequestError(403, "La configuración inicial solo se permite desde este equipo.")
        if get_setting(db, "admin_password_hash"):
            raise RequestError(409, "El administrador ya está configurado.")
        password = data.get("password")
        if not isinstance(password, str) or not password or len(password) > 256:
            raise RequestError(400, "Ingresá una contraseña.")
        if len(password) < 12:
            raise RequestError(400, "Usá una contraseña de al menos 12 caracteres.")
        set_setting(db, "admin_password_hash", make_password_hash(password))
        db.commit()
        self.send_json(200, {"ok": True})

    def logout(self, db):
        token_hash = self.current_session(db)
        if token_hash:
            db.execute("DELETE FROM admin_sessions WHERE token_hash = ?", (token_hash,))
            db.commit()
        self.send_json(
            200,
            {"ok": True},
            {"Set-Cookie": "criterio_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict"},
        )

    def restore_previous_version(self, db):
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            "SELECT snapshot FROM site_versions WHERE id = 1"
        ).fetchone()
        if not row:
            raise RequestError(409, "Todavía no hay una versión anterior para restaurar.")
        try:
            snapshot = json.loads(row["snapshot"])
        except json.JSONDecodeError as exc:
            raise RequestError(409, "La versión anterior está dañada y no se pudo restaurar.") from exc
        expected_types = {
            "content": list,
            "settings": dict,
            "links": list,
            "plans": list,
            "availability": list,
            "slot_minutes": str,
            "assets": dict,
        }
        if not isinstance(snapshot, dict) or any(
            not isinstance(snapshot.get(key), expected_type)
            for key, expected_type in expected_types.items()
        ):
            raise RequestError(409, "La versión anterior no tiene un formato válido.")
        if not isinstance(snapshot.get("sections", []), list):
            raise RequestError(409, "La versión anterior no tiene secciones válidas.")
        snapshot["settings"] = {**DEFAULT_SETTINGS, **snapshot["settings"]}
        try:
            restore_site_version(db, snapshot)
        except (KeyError, TypeError) as exc:
            raise RequestError(409, "La versión anterior no tiene un formato válido.") from exc
        db.execute("DELETE FROM site_versions WHERE id = 1")
        db.commit()
        self.send_json(200, {"ok": True})

    def save_content(self, data, db):
        values = data.get("content")
        if not isinstance(values, dict) or not values:
            raise RequestError(400, "No se recibieron textos para guardar.")
        save_previous_version(db)
        for key, value in values.items():
            if key not in CONTENT_LABELS:
                raise RequestError(400, "Hay un campo de contenido desconocido.")
            clean = clean_text(value, CONTENT_LABELS[key], 1200, required=True)
            db.execute(
                "INSERT INTO site_content (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, clean),
            )
        db.commit()
        self.send_json(200, {"ok": True})

    def save_settings(self, data, db):
        values = data.get("settings")
        if not isinstance(values, dict):
            raise RequestError(400, "La configuración no tiene un formato válido.")
        allowed = set(DEFAULT_SETTINGS)
        if not values or any(key not in allowed for key in values):
            raise RequestError(400, "Hay una configuración desconocida.")
        cleaned = {}
        for key, value in values.items():
            cleaned[key] = clean_text(value, key, 240)
            if key.startswith("theme_") and not re.fullmatch(r"#[0-9a-fA-F]{6}", cleaned[key]):
                raise RequestError(400, "Los colores deben usar el formato hexadecimal de seis dígitos.")
        email = cleaned.get("contact_email", settings_values(db)["contact_email"])
        if email and not EMAIL_RE.fullmatch(email):
            raise RequestError(400, "El correo de contacto no es válido.")
        for key in ("contact_phone", "contact_whatsapp"):
            value = cleaned.get(key, settings_values(db)[key])
            if value and not PHONE_RE.fullmatch(value):
                raise RequestError(400, "El teléfono solo puede contener números y signos comunes.")
        save_previous_version(db)
        for key in ("logo_url", "hero_image_url"):
            if key in cleaned:
                self.validate_asset_url(cleaned[key], db)
        for key, value in cleaned.items():
            set_setting(db, f"setting:{key}", value)
        db.commit()
        self.send_json(200, {"ok": True})

    def save_links(self, data, db):
        values = data.get("links")
        if not isinstance(values, dict) or not values or len(values) > 100:
            raise RequestError(400, "Los enlaces no tienen un formato válido.")
        save_previous_version(db)
        for key, link in values.items():
            if not isinstance(key, str) or not LINK_KEY_RE.fullmatch(key) or not isinstance(link, dict):
                raise RequestError(400, "Uno de los enlaces no tiene un formato válido.")
            label = clean_text(link.get("label"), "texto del enlace", 120, required=True)
            href = clean_text(link.get("href"), "destino del enlace", 1000, required=True)
            try:
                parsed = urlsplit(href)
                hostname = parsed.hostname
            except ValueError as exc:
                raise RequestError(400, "El destino del enlace no es válido.") from exc
            same_site = (
                (href.startswith("#") and re.fullmatch(r"#[A-Za-z][A-Za-z0-9_-]*", href))
                or (
                    href.startswith("/")
                    and not href.startswith("//")
                    and "\\" not in href
                    and not parsed.scheme
                    and not parsed.netloc
                )
            )
            external_web = (
                parsed.scheme in ("http", "https")
                and hostname
                and not parsed.username
                and not parsed.password
            )
            email_link = parsed.scheme == "mailto" and EMAIL_RE.fullmatch(parsed.path) and not parsed.netloc
            phone_link = parsed.scheme == "tel" and PHONE_RE.fullmatch(parsed.path) and not parsed.netloc
            if not (same_site or external_web or email_link or phone_link):
                raise RequestError(400, "Usá una dirección del sitio, HTTPS, correo o teléfono válido.")
            db.execute(
                """
                INSERT INTO site_links (key, label, href) VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET label = excluded.label, href = excluded.href
                """,
                (key, label, href),
            )
        db.commit()
        self.send_json(200, {"ok": True})

    def validate_asset_url(self, url, db):
        if url in DEFAULT_IMAGE_URLS:
            return
        match = re.fullmatch(r"/uploads/([a-f0-9]{32}\.(?:png|jpg|webp))", url)
        if not match:
            raise RequestError(400, "Elegí una imagen cargada desde este panel.")
        row = db.execute("SELECT 1 FROM uploads WHERE filename = ?", (match.group(1),)).fetchone()
        if not row:
            raise RequestError(400, "La imagen seleccionada ya no existe.")

    def normalize_plan(self, data):
        code = clean_text(data.get("code"), "código", 20, required=True).upper()
        if not PLAN_CODE_RE.fullmatch(code):
            raise RequestError(400, "El código debe usar entre 2 y 20 letras, números o guiones.")
        features = data.get("features")
        if not isinstance(features, list) or len(features) > 12:
            raise RequestError(400, "Las características deben ser una lista de hasta 12 elementos.")
        features = [
            clean_text(feature, "característica", 160, required=True)
            for feature in features
            if isinstance(feature, str) and feature.strip()
        ]
        try:
            sort_order = int(data.get("sort_order", 0))
        except (ValueError, TypeError) as exc:
            raise RequestError(400, "El orden debe ser un número entero.") from exc
        active = data.get("active", True)
        if not isinstance(active, bool):
            raise RequestError(400, "El estado de publicación no es válido.")
        return {
            "code": code,
            "name": clean_text(data.get("name"), "nombre", 80, required=True),
            "tagline": clean_text(data.get("tagline"), "frase", 180, required=True),
            "summary": clean_text(data.get("summary"), "descripción", 500, required=True),
            "price": clean_text(data.get("price"), "precio", 80, required=True),
            "features": json.dumps(features, ensure_ascii=False),
            "sort_order": max(-1000, min(1000, sort_order)),
            "active": int(active),
        }

    def normalize_section(self, data):
        if not isinstance(data, dict):
            raise RequestError(400, "Los datos de la sección no tienen un formato válido.")
        title = clean_text(data.get("title"), "título de sección", 120, required=True)
        body = clean_text(data.get("body"), "texto de sección", 2000, required=True)
        button_label = clean_text(data.get("button_label", ""), "texto del botón", 100)
        button_href = clean_text(data.get("button_href", ""), "destino del botón", 1000)
        if bool(button_label) != bool(button_href):
            raise RequestError(400, "Completá el texto y el destino del botón, o dejá ambos vacíos.")
        if button_href:
            try:
                parsed = urlsplit(button_href)
                hostname = parsed.hostname
            except ValueError as exc:
                raise RequestError(400, "El destino del botón no es válido.") from exc
            same_site = (
                (button_href.startswith("#") and re.fullmatch(r"#[A-Za-z][A-Za-z0-9_-]*", button_href))
                or (
                    button_href.startswith("/")
                    and not button_href.startswith("//")
                    and "\\" not in button_href
                    and not parsed.scheme
                    and not parsed.netloc
                )
            )
            external_web = (
                parsed.scheme in ("http", "https")
                and hostname
                and not parsed.username
                and not parsed.password
            )
            email_link = parsed.scheme == "mailto" and EMAIL_RE.fullmatch(parsed.path) and not parsed.netloc
            phone_link = parsed.scheme == "tel" and PHONE_RE.fullmatch(parsed.path) and not parsed.netloc
            if not (same_site or external_web or email_link or phone_link):
                raise RequestError(400, "Usá una dirección del sitio, HTTPS, correo o teléfono válido.")
        try:
            sort_order = int(data.get("sort_order", 0))
        except (ValueError, TypeError) as exc:
            raise RequestError(400, "El orden de la sección debe ser un número entero.") from exc
        active = data.get("active", True)
        if not isinstance(active, bool):
            raise RequestError(400, "El estado de publicación de la sección no es válido.")
        return {
            "title": title,
            "body": body,
            "button_label": button_label,
            "button_href": button_href,
            "sort_order": max(-1000, min(1000, sort_order)),
            "active": int(active),
        }

    def save_availability(self, data, db):
        windows = data.get("windows")
        if not isinstance(windows, list) or len(windows) != 7:
            raise RequestError(400, "Configurá los siete días de la semana.")
        try:
            duration = int(data.get("slot_minutes"))
        except (ValueError, TypeError) as exc:
            raise RequestError(400, "La duración de la reunión no es válida.") from exc
        if duration not in (30, 45, 60):
            raise RequestError(400, "Elegí una duración de 30, 45 o 60 minutos.")
        seen = set()
        normalized = []
        for window in windows:
            if not isinstance(window, dict):
                raise RequestError(400, "Uno de los horarios no es válido.")
            try:
                weekday = int(window.get("weekday"))
            except (ValueError, TypeError) as exc:
                raise RequestError(400, "Uno de los días no es válido.") from exc
            if weekday not in range(7) or weekday in seen:
                raise RequestError(400, "Cada día debe aparecer una sola vez.")
            seen.add(weekday)
            active = window.get("active")
            if not isinstance(active, bool):
                raise RequestError(400, "El estado de un horario no es válido.")
            start = clean_text(window.get("start_time"), "hora inicial", 5, required=True)
            end = clean_text(window.get("end_time"), "hora final", 5, required=True)
            try:
                start_time = datetime_time.fromisoformat(start)
                end_time = datetime_time.fromisoformat(end)
            except ValueError as exc:
                raise RequestError(400, "Ingresá horarios en formato HH:MM.") from exc
            if start_time >= end_time:
                raise RequestError(400, "La hora final debe ser posterior a la inicial.")
            normalized.append((weekday, int(active), start, end))
        if len(seen) != 7:
            raise RequestError(400, "Falta configurar algún día.")
        save_previous_version(db)
        for row in normalized:
            db.execute(
                "UPDATE weekly_availability SET active = ?, start_time = ?, end_time = ? "
                "WHERE weekday = ?",
                (row[1], row[2], row[3], row[0]),
            )
        set_setting(db, "slot_minutes", str(duration))
        db.commit()
        self.send_json(200, {"ok": True})

    def save_booking(self, data, db):
        full_name = clean_text(data.get("full_name"), "nombre", 120, required=True)
        email = clean_text(data.get("email"), "correo", 254, required=True)
        company = clean_text(data.get("company", ""), "empresa", 120)
        notes = clean_text(data.get("notes", ""), "comentario", 1000)
        starts_at = clean_text(data.get("starts_at"), "horario", 40, required=True)
        if not EMAIL_RE.fullmatch(email):
            raise RequestError(400, "Ingresá un correo válido.")
        db.execute("BEGIN IMMEDIATE")
        valid_slots = {slot["starts_at"] for slot in get_slots(db, 45)}
        if starts_at not in valid_slots:
            db.rollback()
            raise RequestError(409, "Ese horario ya no está disponible. Elegí otro.")
        start = datetime.fromisoformat(starts_at)
        duration = int(get_setting(db, "slot_minutes", "30"))
        end = start + timedelta(minutes=duration)
        created_at = datetime.now(LOCAL_TZ).isoformat(timespec="seconds")
        cursor = db.execute(
            """
            INSERT INTO bookings
                (full_name, email, company, notes, starts_at, ends_at, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'confirmed', ?)
            """,
            (
                full_name,
                email,
                company,
                notes,
                starts_at,
                end.isoformat(timespec="minutes"),
                created_at,
            ),
        )
        booking_id = cursor.lastrowid
        db.commit()
        self.send_json(
            201,
            {
                "ok": True,
                "booking_id": booking_id,
                "starts_at": starts_at,
                "message": "La reserva quedó guardada en la agenda de Criterio.",
                "calendar_connected": False,
            },
        )

    def parse_upload(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise RequestError(400, "El tamaño del archivo no es válido.") from exc
        if length < 1 or length > MAX_UPLOAD_BYTES + 32_000:
            raise RequestError(413, "El archivo está vacío o supera los 5 MB.")
        content_type = self.headers.get("Content-Type", "")
        if not content_type.lower().startswith("multipart/form-data;"):
            raise RequestError(415, "Subí una imagen PNG, JPG o WebP.")
        raw = self.rfile.read(length)
        header = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("ascii")
        message = BytesParser(policy=default).parsebytes(header + raw)
        for part in message.iter_parts():
            if part.get_param("name", header="content-disposition") != "file":
                continue
            payload = part.get_payload(decode=True) or b""
            if not payload or len(payload) > MAX_UPLOAD_BYTES:
                raise RequestError(413, "La imagen debe pesar menos de 5 MB.")
            if payload.startswith(b"\x89PNG\r\n\x1a\n"):
                extension, mime = ".png", "image/png"
            elif payload.startswith(b"\xff\xd8\xff"):
                extension, mime = ".jpg", "image/jpeg"
            elif payload.startswith(b"RIFF") and payload[8:12] == b"WEBP":
                extension, mime = ".webp", "image/webp"
            else:
                raise RequestError(415, "El archivo no es una imagen PNG, JPG o WebP válida.")
            return payload, extension, mime
        raise RequestError(400, "No se recibió una imagen.")

    def upload_image(self, db):
        payload, extension, mime = self.parse_upload()
        filename = f"{uuid.uuid4().hex}{extension}"
        destination = UPLOADS_DIR / filename
        with destination.open("xb") as uploaded_file:
            uploaded_file.write(payload)
        uploaded_at = datetime.now(LOCAL_TZ).isoformat(timespec="seconds")
        cursor = db.execute(
            "INSERT INTO uploads (filename, content_type, uploaded_at) VALUES (?, ?, ?)",
            (filename, mime, uploaded_at),
        )
        db.commit()
        self.send_json(
            201,
            {
                "id": cursor.lastrowid,
                "filename": filename,
                "url": f"/uploads/{filename}",
                "uploaded_at": uploaded_at,
            },
        )

    def delete_upload(self, asset_id, db):
        save_previous_version(db)
        row = db.execute("SELECT * FROM uploads WHERE id = ?", (asset_id,)).fetchone()
        if not row:
            raise RequestError(404, "No se encontró esa imagen.")
        filename = row["filename"]
        path = (UPLOADS_DIR / filename).resolve()
        if path.parent != UPLOADS_DIR.resolve():
            raise RequestError(400, "La ruta de la imagen no es válida.")
        for setting_key, fallback in (
            ("setting:logo_url", DEFAULT_SETTINGS["logo_url"]),
            ("setting:hero_image_url", DEFAULT_SETTINGS["hero_image_url"]),
        ):
            if get_setting(db, setting_key) == f"/uploads/{filename}":
                set_setting(db, setting_key, fallback)
        if path.exists():
            path.unlink()
        db.execute("DELETE FROM uploads WHERE id = ?", (asset_id,))
        db.commit()
        self.send_json(200, {"ok": True})

    def delete_plan(self, plan_id, db):
        save_previous_version(db)
        if not db.execute("SELECT 1 FROM plans WHERE id = ?", (plan_id,)).fetchone():
            raise RequestError(404, "No se encontró esa solución.")
        db.execute("DELETE FROM plans WHERE id = ?", (plan_id,))
        db.commit()
        self.send_json(200, {"ok": True})

    def create_section(self, data, db):
        section = self.normalize_section(data.get("section", {}))
        save_previous_version(db)
        cursor = db.execute(
            """
            INSERT INTO site_sections
                (title, body, button_label, button_href, sort_order, active)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            tuple(section[key] for key in ("title", "body", "button_label", "button_href", "sort_order", "active")),
        )
        db.commit()
        self.send_json(201, {"id": cursor.lastrowid})

    def update_section(self, section_id, data, db):
        section = self.normalize_section(data.get("section", {}))
        if not db.execute("SELECT 1 FROM site_sections WHERE id = ?", (section_id,)).fetchone():
            raise RequestError(404, "No se encontró esa sección.")
        save_previous_version(db)
        db.execute(
            """
            UPDATE site_sections
            SET title = ?, body = ?, button_label = ?, button_href = ?, sort_order = ?, active = ?
            WHERE id = ?
            """,
            tuple(section[key] for key in ("title", "body", "button_label", "button_href", "sort_order", "active"))
            + (section_id,),
        )
        db.commit()
        self.send_json(200, {"ok": True})

    def delete_section(self, section_id, db):
        if not db.execute("SELECT 1 FROM site_sections WHERE id = ?", (section_id,)).fetchone():
            raise RequestError(404, "No se encontró esa sección.")
        save_previous_version(db)
        db.execute("DELETE FROM site_sections WHERE id = ?", (section_id,))
        db.commit()
        self.send_json(200, {"ok": True})

    def cancel_booking(self, booking_id, db):
        cursor = db.execute(
            "UPDATE bookings SET status = 'cancelled' WHERE id = ? AND status = 'confirmed'",
            (booking_id,),
        )
        if cursor.rowcount == 0:
            raise RequestError(404, "No se encontró una reserva activa con ese número.")
        db.commit()
        self.send_json(200, {"ok": True})

    def do_POST(self):
        if not self.same_origin():
            self.send_json(403, {"error": "La solicitud no tiene un origen válido."})
            return
        parsed = urlsplit(self.path)
        try:
            if parsed.path == "/api/auth/setup":
                data = self.request_json()
                with closing(connect_db()) as db:
                    self.setup_admin(data, db)
                return
            if parsed.path == "/api/auth/login":
                data = self.request_json()
                with closing(connect_db()) as db:
                    self.login(data, db)
                return
            if parsed.path == "/api/auth/logout":
                with closing(connect_db()) as db:
                    self.logout(db)
                return
            if parsed.path == "/api/bookings":
                data = self.request_json()
                with closing(connect_db()) as db:
                    self.save_booking(data, db)
                return
            if parsed.path == "/api/admin/restore-previous":
                with closing(connect_db()) as db:
                    if self.require_admin(db):
                        self.restore_previous_version(db)
                return
            if parsed.path == "/api/admin/plans":
                data = self.request_json()
                with closing(connect_db()) as db:
                    if not self.require_admin(db):
                        return
                    plan = self.normalize_plan(data.get("plan", {}))
                    save_previous_version(db)
                    cursor = db.execute(
                        """
                        INSERT INTO plans
                            (code, name, tagline, summary, price, features, sort_order, active)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        tuple(plan[key] for key in ("code", "name", "tagline", "summary", "price", "features", "sort_order", "active")),
                    )
                    db.commit()
                    self.send_json(201, {"id": cursor.lastrowid})
                return
            if parsed.path == "/api/admin/sections":
                data = self.request_json()
                with closing(connect_db()) as db:
                    if self.require_admin(db):
                        self.create_section(data, db)
                return
            if parsed.path == "/api/admin/uploads":
                with closing(connect_db()) as db:
                    if self.require_admin(db):
                        self.upload_image(db)
                return
            self.send_json(404, {"error": "No se encontró ese recurso."})
        except RequestError as exc:
            self.send_json(exc.status, {"error": exc.message})
        except sqlite3.IntegrityError:
            self.send_json(409, {"error": "Ya existe una solución con ese código."})
        except (sqlite3.Error, OSError) as exc:
            self.log_error("Error processing POST: %s", exc)
            self.send_json(500, {"error": "No se pudo guardar la información. Intentá nuevamente."})

    def do_PUT(self):
        if not self.same_origin():
            self.send_json(403, {"error": "La solicitud no tiene un origen válido."})
            return
        parsed = urlsplit(self.path)
        try:
            data = self.request_json()
            with closing(connect_db()) as db:
                if not self.require_admin(db):
                    return
                if parsed.path == "/api/admin/content":
                    self.save_content(data, db)
                    return
                if parsed.path == "/api/admin/settings":
                    self.save_settings(data, db)
                    return
                if parsed.path == "/api/admin/links":
                    self.save_links(data, db)
                    return
                if parsed.path == "/api/admin/availability":
                    self.save_availability(data, db)
                    return
                match = re.fullmatch(r"/api/admin/sections/(\d+)", parsed.path)
                if match:
                    self.update_section(int(match.group(1)), data, db)
                    return
                match = re.fullmatch(r"/api/admin/plans/(\d+)", parsed.path)
                if match:
                    plan_id = int(match.group(1))
                    plan = self.normalize_plan(data.get("plan", {}))
                    save_previous_version(db)
                    if not db.execute("SELECT 1 FROM plans WHERE id = ?", (plan_id,)).fetchone():
                        raise RequestError(404, "No se encontró esa solución.")
                    db.execute(
                        """
                        UPDATE plans SET code = ?, name = ?, tagline = ?, summary = ?,
                            price = ?, features = ?, sort_order = ?, active = ?
                        WHERE id = ?
                        """,
                        tuple(plan[key] for key in ("code", "name", "tagline", "summary", "price", "features", "sort_order", "active"))
                        + (plan_id,),
                    )
                    db.commit()
                    self.send_json(200, {"ok": True})
                    return
            self.send_json(404, {"error": "No se encontró ese recurso."})
        except RequestError as exc:
            self.send_json(exc.status, {"error": exc.message})
        except sqlite3.IntegrityError:
            self.send_json(409, {"error": "Ya existe una solución con ese código."})
        except sqlite3.Error as exc:
            self.log_error("Error processing PUT: %s", exc)
            self.send_json(500, {"error": "No se pudo guardar la información. Intentá nuevamente."})

    def do_DELETE(self):
        if not self.same_origin():
            self.send_json(403, {"error": "La solicitud no tiene un origen válido."})
            return
        parsed = urlsplit(self.path)
        match_plan = re.fullmatch(r"/api/admin/plans/(\d+)", parsed.path)
        match_section = re.fullmatch(r"/api/admin/sections/(\d+)", parsed.path)
        match_upload = re.fullmatch(r"/api/admin/uploads/(\d+)", parsed.path)
        match_booking = re.fullmatch(r"/api/admin/bookings/(\d+)", parsed.path)
        try:
            with closing(connect_db()) as db:
                if not self.require_admin(db):
                    return
                if match_plan:
                    self.delete_plan(int(match_plan.group(1)), db)
                    return
                if match_section:
                    self.delete_section(int(match_section.group(1)), db)
                    return
                if match_upload:
                    self.delete_upload(int(match_upload.group(1)), db)
                    return
                if match_booking:
                    self.cancel_booking(int(match_booking.group(1)), db)
                    return
            self.send_json(404, {"error": "No se encontró ese recurso."})
        except RequestError as exc:
            self.send_json(exc.status, {"error": exc.message})
        except (sqlite3.Error, OSError) as exc:
            self.log_error("Error processing DELETE: %s", exc)
            self.send_json(500, {"error": "No se pudo completar la operación. Intentá nuevamente."})


def main():
    if not ADMIN_EMAIL or not ADMIN_EMAIL.endswith("@gmail.com"):
        raise SystemExit("CRITERIO_ADMIN_EMAIL debe ser una dirección Gmail válida.")
    init_db()
    handler = partial(CriterioHandler, directory=str(ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    server.daemon_threads = True
    print(f"Criterio está disponible en http://127.0.0.1:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
