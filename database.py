import sqlite3
import os
from werkzeug.security import generate_password_hash
from datetime import datetime

DB_NAME = "reporte_ciudadano.db"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, DB_NAME)

def get_db_connection():
    """Establece conexión con la base de datos SQLite y retorna filas como diccionarios."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    """Crea las tablas de la base de datos si no existen."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Tabla Usuarios
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        telefono TEXT,
        colonia TEXT,
        rol TEXT NOT NULL DEFAULT 'ciudadano',
        activo INTEGER NOT NULL DEFAULT 1,
        fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Tabla Categorias
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS categorias (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL UNIQUE,
        slug TEXT NOT NULL UNIQUE,
        icono TEXT NOT NULL DEFAULT 'bi-exclamation-triangle',
        descripcion TEXT,
        activa INTEGER NOT NULL DEFAULT 1
    );
    """)

    # Tabla Reportes
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS reportes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        folio TEXT NOT NULL UNIQUE,
        usuario_id INTEGER NOT NULL,
        categoria_id INTEGER NOT NULL,
        titulo TEXT NOT NULL,
        descripcion TEXT NOT NULL,
        foto TEXT,
        foto_resolucion TEXT,
        direccion TEXT NOT NULL,
        latitud REAL,
        longitud REAL,
        estado TEXT NOT NULL DEFAULT 'Pendiente',
        prioridad TEXT NOT NULL DEFAULT 'Media',
        respuesta_admin TEXT,
        fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (usuario_id) REFERENCES usuarios (id) ON DELETE CASCADE,
        FOREIGN KEY (categoria_id) REFERENCES categorias (id) ON DELETE RESTRICT
    );
    """)

    # Tabla Votos / Validación Comunitaria ("A mí también me afecta")
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS votos_reporte (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        reporte_id INTEGER NOT NULL,
        usuario_id INTEGER NOT NULL,
        fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (reporte_id) REFERENCES reportes (id) ON DELETE CASCADE,
        FOREIGN KEY (usuario_id) REFERENCES usuarios (id) ON DELETE CASCADE,
        UNIQUE (reporte_id, usuario_id)
    );
    """)

    # Tabla Historial de Estados y Bitácora (Timeline)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS historial_reportes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        reporte_id INTEGER NOT NULL,
        usuario_id INTEGER,
        estado_anterior TEXT,
        estado_nuevo TEXT NOT NULL,
        comentario TEXT,
        fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (reporte_id) REFERENCES reportes (id) ON DELETE CASCADE,
        FOREIGN KEY (usuario_id) REFERENCES usuarios (id) ON DELETE SET NULL
    );
    """)

    # Tabla Centro de Notificaciones
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS notificaciones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER NOT NULL,
        reporte_id INTEGER,
        titulo TEXT NOT NULL,
        mensaje TEXT NOT NULL,
        leida INTEGER NOT NULL DEFAULT 0,
        fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (usuario_id) REFERENCES usuarios (id) ON DELETE CASCADE,
        FOREIGN KEY (reporte_id) REFERENCES reportes (id) ON DELETE CASCADE
    );
    """)

    # Tabla Fuentes Externas (RSS / Noticias locales)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS fuentes_externas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        tipo TEXT NOT NULL DEFAULT 'RSS',
        url TEXT NOT NULL UNIQUE,
        activa INTEGER NOT NULL DEFAULT 1,
        ultima_sincronizacion TIMESTAMP,
        fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Tabla Incidentes Externos (Bandeja de moderación antes de publicar en mapa)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS incidentes_externos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fuente_id INTEGER,
        titulo TEXT NOT NULL,
        descripcion TEXT,
        url_origen TEXT NOT NULL UNIQUE,
        fecha_publicacion TEXT,
        categoria_sugerida_id INTEGER,
        municipio_detectado TEXT,
        latitud_sugerida REAL,
        longitud_sugerida REAL,
        estado_moderacion TEXT NOT NULL DEFAULT 'Pendiente',
        reporte_id INTEGER,
        fecha_captura TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (fuente_id) REFERENCES fuentes_externas (id) ON DELETE SET NULL,
        FOREIGN KEY (categoria_sugerida_id) REFERENCES categorias (id) ON DELETE SET NULL,
        FOREIGN KEY (reporte_id) REFERENCES reportes (id) ON DELETE SET NULL
    );
    """)

    # Migración segura para bases de datos existentes
    cursor.execute("PRAGMA table_info(reportes)")
    columnas_reportes = [col[1] for col in cursor.fetchall()]
    if "foto_resolucion" not in columnas_reportes:
        cursor.execute("ALTER TABLE reportes ADD COLUMN foto_resolucion TEXT")
    if "prioridad" not in columnas_reportes:
        cursor.execute("ALTER TABLE reportes ADD COLUMN prioridad TEXT NOT NULL DEFAULT 'Media'")
    if "fuente_origen" not in columnas_reportes:
        cursor.execute("ALTER TABLE reportes ADD COLUMN fuente_origen TEXT DEFAULT 'Plataforma'")

    conn.commit()
    conn.close()
    seed_data()

def seed_data():
    """Inserta datos iniciales de categorías, usuarios y reportes si la BD está vacía."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Categorías iniciales requeridas
    categorias_iniciales = [
        ("Baches", "baches", "bi-cone-striped", "Desperfectos, hoyos o hundimientos en la carpeta asfáltica."),
        ("Alumbrado público", "alumbrado-publico", "bi-lightbulb-fill", "Lámparas apagadas, postes dañados o falta de iluminación pública."),
        ("Basura", "basura", "bi-trash3-fill", "Acumulación de residuos sólidos, basureros clandestinos o falta de recolección."),
        ("Fugas de agua", "fugas-agua", "bi-droplet-half", "Fugas en tuberías principales, tomas de agua potable o drenaje."),
        ("Parques", "parques", "bi-tree-fill", "Mantenimiento de áreas verdes, poda de árboles o juegos infantiles dañados."),
        ("Señalamientos", "senalamientos", "bi-signpost-2-fill", "Señales de tránsito caídas, despintadas, semáforos descompuestos.")
    ]

    for nombre, slug, icono, desc in categorias_iniciales:
        cursor.execute("""
            INSERT OR IGNORE INTO categorias (nombre, slug, icono, descripcion, activa)
            VALUES (?, ?, ?, ?, 1)
        """, (nombre, slug, icono, desc))

    # 2. Usuarios predeterminados (Admin y Ciudadano)
    admin_email = "admin@reporteciudadano.gob.mx"
    cursor.execute("SELECT id FROM usuarios WHERE email = ?", (admin_email,))
    admin_user = cursor.fetchone()

    if not admin_user:
        cursor.execute("""
            INSERT INTO usuarios (nombre, email, password_hash, telefono, colonia, rol)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            "Administrador General",
            admin_email,
            generate_password_hash("AdminPassword123!"),
            "555-010-2026",
            "Centro Administrativo",
            "admin"
        ))
        admin_id = cursor.lastrowid
    else:
        admin_id = admin_user["id"]

    ciudadano_email = "ciudadano@ejemplo.com"
    cursor.execute("SELECT id FROM usuarios WHERE email = ?", (ciudadano_email,))
    ciudadano_user = cursor.fetchone()

    if not ciudadano_user:
        cursor.execute("""
            INSERT INTO usuarios (nombre, email, password_hash, telefono, colonia, rol)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            "Ciudadano Demo",
            ciudadano_email,
            generate_password_hash("Ciudadano123!"),
            "833-214-5500",
            "Colonia Petrolera, Tampico, Tamaulipas",
            "ciudadano"
        ))
        ciudadano_id = cursor.lastrowid
    else:
        ciudadano_id = ciudadano_user["id"]

    # 3. Reportes de demostración en Tamaulipas (Tampico, Cd. Madero, Altamira, Cd. Victoria)
    cursor.execute("SELECT COUNT(*) as count FROM reportes")
    count_reportes = cursor.fetchone()["count"]

    if count_reportes == 0:
        # Obtener IDs de categorías
        cursor.execute("SELECT id, slug FROM categorias")
        cat_map = {row["slug"]: row["id"] for row in cursor.fetchall()}

        reportes_demo = [
            (
                "RC-2026-0001",
                ciudadano_id,
                cat_map.get("baches", 1),
                "Bache profundo sobre carril de alta velocidad",
                "Desperfecto de 80 cm de diámetro en la carpeta asfáltica que daña neumáticos y suspensiones de vehículos.",
                "demo_bache_antes.png",
                "demo_bache_despues.png",
                "Av. Hidalgo esq. Marqués de Guadalupe, Col. Petrolera, Tampico, Tamps.",
                22.2570,
                -97.8690,
                "Resuelto",
                "Bache rellenado con mezcla asfáltica en frío y compactado por cuadrilla de Servicios Públicos.",
                "2026-11-10 09:30:00"
            ),
            (
                "RC-2026-0002",
                ciudadano_id,
                cat_map.get("alumbrado-publico", 2),
                "Postes apagados en zona turística de Playa Miramar",
                "Tres luminarias consecutivas se encuentran fuera de servicio, generando zona oscura para turistas y transeúntes.",
                "demo_alumbrado_antes.png",
                "demo_alumbrado_despues.png",
                "Boulevard Costero s/n, Playa Miramar, Cd. Madero, Tamps.",
                22.2720,
                -97.8040,
                "En proceso",
                "Dirección de Servicios Públicos de Cd. Madero programó cuadrilla de Alumbrado para cambio de balastras y lámparas LED.",
                "2026-11-12 14:15:00"
            ),
            (
                "RC-2026-0003",
                ciudadano_id,
                cat_map.get("fugas-agua", 4),
                "Fuga de agua potable constante en banqueta comercial",
                "Brote considerable de agua limpia sobre la banqueta desde hace 48 horas frente a locales comerciales.",
                "demo_fuga_antes.png",
                "demo_fuga_despues.png",
                "Calle Cristóbal Colón y Emilio Carranza, Zona Centro, Tampico, Tamps.",
                22.2155,
                -97.8570,
                "Resuelto",
                "Comapa Sur acudió al sitio, reparó la toma domiciliaria de 1/2 pulgada y colocó concreto hidráulico.",
                "2026-11-05 11:00:00"
            ),
            (
                "RC-2026-0004",
                ciudadano_id,
                cat_map.get("parques", 5),
                "Mantenimiento y poda en Parque Laguna del Carpintero",
                "Ramas caídas por viento obstruyen el andador peatonal y área de ciclovía familiar.",
                "demo_parques_antes.png",
                "demo_parques_despues.png",
                "Parque Urbano Laguna del Carpintero, Tampico, Tamps.",
                22.2350,
                -97.8590,
                "En proceso",
                "Cuadrilla de Ecología y Parques en sitio retirando ramas y realizando limpieza de andadores.",
                "2026-11-14 08:45:00"
            ),
            (
                "RC-2026-0005",
                ciudadano_id,
                cat_map.get("basura", 3),
                "Acumulación de residuos en camellón central",
                "Vecinos reportan acumulación de desechos de poda y basura que requieren camión recolector de volteo.",
                "demo_basura_antes.png",
                "demo_basura_despues.png",
                "Av. Monterrey esq. Calle Tamaulipas, Col. Ampliación Unidad Nacional, Cd. Madero, Tamps.",
                22.2680,
                -97.8420,
                "Pendiente",
                None,
                "2026-11-15 16:20:00"
            ),
            (
                "RC-2026-0006",
                ciudadano_id,
                cat_map.get("senalamientos", 6),
                "Semáforo peatonal intermitente frente a zona escolar",
                "Semáforo destella en preventivo descontrolado y no permite el cruce seguro de estudiantes en horario de entrada.",
                "demo_semaforo_antes.png",
                "demo_semaforo_despues.png",
                "Av. Tamaulipas (Calle 8) y Calle Berriozábal, Cd. Victoria, Tamps.",
                23.7380,
                -99.1550,
                "Resuelto",
                "Ingeniería Vial del Municipio reprogramó tarjeta de control semafórica y restableció sincronía normal.",
                "2026-11-08 17:50:00"
            ),
            (
                "RC-2026-0007",
                ciudadano_id,
                cat_map.get("baches", 1),
                "Hundimiento en acceso a Parque Industrial Altamira",
                "Socavón en el asfalto provocado por tránsito de carga pesada que requiere bacheo profundo.",
                "demo_socavon_antes.png",
                "demo_socavon_despues.png",
                "Carretera Tampico-Mante Km 14.5, Altamira, Tamps.",
                22.3850,
                -97.9350,
                "En proceso",
                "Obras Públicas de Altamira acordonó la zona y tiene programado colado con mezcla asfáltica.",
                "2026-11-13 10:00:00"
            )
        ]

        for rep in reportes_demo:
            cursor.execute("""
                INSERT INTO reportes (
                    folio, usuario_id, categoria_id, titulo, descripcion, foto, foto_resolucion,
                    direccion, latitud, longitud, estado, respuesta_admin, fecha_creacion
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, rep)

    # 4. Sembrado de historial de estados para reportes demo si está vacío
    cursor.execute("SELECT COUNT(*) as count FROM historial_reportes")
    if cursor.fetchone()["count"] == 0:
        cursor.execute("SELECT id, estado, respuesta_admin, fecha_creacion, usuario_id FROM reportes")
        all_reps = cursor.fetchall()
        for r in all_reps:
            # Entrada inicial: creación del reporte
            cursor.execute("""
                INSERT INTO historial_reportes (reporte_id, usuario_id, estado_anterior, estado_nuevo, comentario, fecha)
                VALUES (?, ?, NULL, 'Pendiente', 'Reporte ciudadano registrado en la plataforma.', ?)
            """, (r["id"], r["usuario_id"], r["fecha_creacion"]))

            # Si el reporte ya está en proceso o resuelto, agregamos el segundo evento
            if r["estado"] in ["En proceso", "Resuelto"]:
                cursor.execute("""
                    INSERT INTO historial_reportes (reporte_id, usuario_id, estado_anterior, estado_nuevo, comentario, fecha)
                    VALUES (?, ?, 'Pendiente', ?, ?, ?)
                """, (r["id"], admin_id, r["estado"], r["respuesta_admin"] or "Atención programada por el departamento municipal correspondiente.", r["fecha_creacion"]))

    # 5. Sembrado de votos de validación comunitaria si está vacío
    cursor.execute("SELECT COUNT(*) as count FROM votos_reporte")
    if cursor.fetchone()["count"] == 0:
        cursor.execute("SELECT id FROM reportes LIMIT 4")
        reps = cursor.fetchall()
        for r in reps:
            cursor.execute("""
                INSERT OR IGNORE INTO votos_reporte (reporte_id, usuario_id)
                VALUES (?, ?)
            """, (r["id"], ciudadano_id))

    # 6. Sembrado de notificaciones iniciales si está vacío
    cursor.execute("SELECT COUNT(*) as count FROM notificaciones")
    if cursor.fetchone()["count"] == 0:
        cursor.execute("""
            INSERT INTO notificaciones (usuario_id, reporte_id, titulo, mensaje, leida)
            VALUES (?, NULL, 'Bienvenido a Reporte Ciudadano', 'Tu cuenta ciudadana está activa. Puedes reportar incidencias urbanas y consultar el mapa en tiempo real.', 0)
        """, (ciudadano_id,))

    # 7. Sembrado de fuentes externas RSS por defecto (Tamaulipas)
    cursor.execute("SELECT COUNT(*) as count FROM fuentes_externas")
    if cursor.fetchone()["count"] == 0:
        fuentes_iniciales = [
            (
                "Google News - Baches y Socavones (Tamaulipas)",
                "RSS",
                "https://news.google.com/rss/search?q=(bache+OR+socavon+OR+pavimento)+(Tamaulipas+OR+Tampico+OR+Madero+OR+Altamira+OR+Victoria+OR+Reynosa)&hl=es-419&gl=MX&ceid=MX:es-419"
            ),
            (
                "Google News - Fugas de Agua y Alumbrado (Tamaulipas)",
                "RSS",
                "https://news.google.com/rss/search?q=(%22fuga+de+agua%22+OR+%22alumbrado+publico%22+OR+basura)+(Tamaulipas+OR+Tampico+OR+Reynosa+OR+Matamoros)&hl=es-419&gl=MX&ceid=MX:es-419"
            ),
            (
                "Google News - Semáforos y Parques (Tamaulipas)",
                "RSS",
                "https://news.google.com/rss/search?q=(semaforo+OR+%22parque+publico%22+OR+senalizacion)+(Tamaulipas+OR+Tampico+OR+%22Nuevo+Laredo%22)&hl=es-419&gl=MX&ceid=MX:es-419"
            )
        ]
        for nombre, tipo, url in fuentes_iniciales:
            cursor.execute("""
                INSERT OR IGNORE INTO fuentes_externas (nombre, tipo, url, activa)
                VALUES (?, ?, ?, 1)
            """, (nombre, tipo, url))

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Base de datos inicializada y datos de prueba cargados con éxito.")

