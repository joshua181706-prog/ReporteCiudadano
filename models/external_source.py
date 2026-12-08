import html
import os
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import get_db_connection
from models.category import Category
from models.report import Report


CATEGORY_KEYWORDS = {
    "baches": ["bache", "baches", "socavon", "socavón", "pavimento", "asfalto", "hundimiento", "calle dañada", "vialidad"],
    "alumbrado-publico": ["alumbrado", "luminaria", "luminarias", "lampara", "lámpara", "poste", "sin luz", "oscuras"],
    "basura": ["basura", "residuos", "desechos", "basurero", "recoleccion", "recolección", "escombro", "limpieza"],
    "fugas-agua": ["fuga", "fugas", "agua", "tuberia", "tubería", "drenaje", "alcantarilla", "comapa", "inundacion", "inundación"],
    "parques": ["parque", "area verde", "área verde", "arbol", "árbol", "poda", "jardin", "jardín", "plaza", "juegos"],
    "senalamientos": ["semaforo", "semáforo", "señalamiento", "senalamiento", "señal", "transito", "tránsito", "cruce"]
}

TAMAULIPAS_MUNICIPALITIES = [
    ("Tampico", ["tampico"], 22.2331, -97.8611),
    ("Ciudad Madero", ["madero", "cd. madero", "ciudad madero", "miramar"], 22.2764, -97.8317),
    ("Altamira", ["altamira"], 22.3921, -97.9372),
    ("Ciudad Victoria", ["victoria", "cd. victoria", "ciudad victoria"], 23.7369, -99.1411),
    ("Reynosa", ["reynosa"], 26.0508, -98.2979),
    ("Matamoros", ["matamoros"], 25.8690, -97.5027),
    ("Nuevo Laredo", ["nuevo laredo", "laredo"], 27.4763, -99.5164),
    ("El Mante", ["mante", "el mante", "ciudad mante"], 22.7431, -98.9739),
]


def _clean_html(raw_text):
    """Elimina etiquetas HTML y decodifica entidades para mostrar texto limpio."""
    if not raw_text:
        return ""
    unescaped = html.unescape(raw_text)
    stripped = re.sub(r"<[^>]+>", " ", unescaped)
    normalized = re.sub(r"\s+", " ", stripped).strip()
    return normalized


class ExternalSource:
    @staticmethod
    def get_all_sources(include_inactive=True):
        """Retorna todas las fuentes externas configuradas."""
        conn = get_db_connection()
        query = "SELECT * FROM fuentes_externas"
        if not include_inactive:
            query += " WHERE activa = 1"
        query += " ORDER BY id ASC"
        rows = conn.execute(query).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def add_source(nombre, url, tipo="RSS"):
        """Registra una nueva fuente RSS externa."""
        nombre = (nombre or "").strip()
        url = (url or "").strip()
        if not nombre or not url:
            return {"success": False, "error": "Nombre y URL son obligatorios."}
        if not url.startswith(("http://", "https://")):
            return {"success": False, "error": "La URL debe iniciar con http:// o https://."}

        conn = get_db_connection()
        try:
            conn.execute(
                "INSERT INTO fuentes_externas (nombre, tipo, url, activa) VALUES (?, ?, ?, 1)",
                (nombre, tipo, url)
            )
            conn.commit()
            return {"success": True, "error": None}
        except Exception as e:
            return {"success": False, "error": str(e)}
        finally:
            conn.close()

    @staticmethod
    def toggle_source(source_id):
        """Activa o desactiva una fuente externa."""
        conn = get_db_connection()
        conn.execute(
            "UPDATE fuentes_externas SET activa = CASE WHEN activa = 1 THEN 0 ELSE 1 END WHERE id = ?",
            (source_id,)
        )
        conn.commit()
        conn.close()

    @staticmethod
    def delete_source(source_id):
        """Elimina una fuente externa."""
        conn = get_db_connection()
        conn.execute("DELETE FROM fuentes_externas WHERE id = ?", (source_id,))
        conn.commit()
        conn.close()

    @staticmethod
    def classify_incident(titulo, descripcion="", categorias=None):
        """Asigna la categoría más probable según palabras clave en título y descripción."""
        if categorias is None:
            categorias = Category.get_all(include_inactive=False)
        if not categorias:
            return None

        text = f"{titulo or ''} {descripcion or ''}".lower()
        slug_to_id = {c["slug"]: c["id"] for c in categorias}

        best_id = categorias[0]["id"]
        best_score = 0

        for slug, keywords in CATEGORY_KEYWORDS.items():
            if slug not in slug_to_id:
                continue
            score = sum(1 for kw in keywords if kw in text)
            if score > best_score:
                best_score = score
                best_id = slug_to_id[slug]

        return best_id

    @staticmethod
    def detect_municipality(texto):
        """Detecta el municipio de Tamaulipas mencionado y devuelve coordenadas aproximadas."""
        lower_text = (texto or "").lower()
        for nombre, aliases, lat, lng in TAMAULIPAS_MUNICIPALITIES:
            if any(alias in lower_text for alias in aliases):
                return nombre, lat, lng
        # Centro por defecto: Ciudad Victoria, Tamaulipas
        return "Tamaulipas (General)", 23.7369, -99.1411

    @staticmethod
    def parse_rss_xml(xml_bytes, max_items=15):
        """Parsea un documento XML en formato RSS 2.0 o Atom y retorna una lista de incidentes."""
        root = ET.fromstring(xml_bytes)
        items = []

        # RSS 2.0 (<channel><item>...)
        rss_items = root.findall(".//item")
        if rss_items:
            for item in rss_items[:max_items]:
                title = _clean_html(item.findtext("title"))
                link = (item.findtext("link") or "").strip()
                desc = _clean_html(item.findtext("description"))
                pub_date = (item.findtext("pubDate") or "").strip()
                if title and link:
                    items.append({
                        "titulo": title[:200],
                        "descripcion": (desc or title)[:600],
                        "url_origen": link,
                        "fecha_publicacion": pub_date
                    })
            return items

        # Atom (<entry>...)
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        atom_entries = root.findall(".//atom:entry", ns) or root.findall(".//entry")
        for entry in atom_entries[:max_items]:
            title_el = entry.find("atom:title", ns) if entry.find("atom:title", ns) is not None else entry.find("title")
            link_el = entry.find("atom:link", ns) if entry.find("atom:link", ns) is not None else entry.find("link")
            summary_el = entry.find("atom:summary", ns) if entry.find("atom:summary", ns) is not None else entry.find("summary")
            updated_el = entry.find("atom:updated", ns) if entry.find("atom:updated", ns) is not None else entry.find("updated")

            title = _clean_html(title_el.text if title_el is not None else "")
            link = ""
            if link_el is not None:
                link = link_el.attrib.get("href", "") or (link_el.text or "")
                link = link.strip()
            desc = _clean_html(summary_el.text if summary_el is not None else "")
            pub_date = (updated_el.text or "").strip() if updated_el is not None else ""

            if title and link:
                items.append({
                    "titulo": title[:200],
                    "descripcion": (desc or title)[:600],
                    "url_origen": link,
                    "fecha_publicacion": pub_date
                })

        return items

    @staticmethod
    def fetch_rss_feed(url, timeout=10):
        """Descarga el contenido XML de un feed RSS."""
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "ReporteCiudadanoBot/1.0 (+https://github.com/joshua181706-prog/ReporteCiudadano)"
            }
        )
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.read()

    @staticmethod
    def sync_source(source_row, fetcher=None):
        """Sincroniza una fuente RSS específica e inserta incidentes nuevos en la bandeja de moderación."""
        fetcher = fetcher or ExternalSource.fetch_rss_feed
        xml_bytes = fetcher(source_row["url"])
        parsed_items = ExternalSource.parse_rss_xml(xml_bytes)
        categorias = Category.get_all(include_inactive=False)

        conn = get_db_connection()
        cursor = conn.cursor()
        nuevos = 0

        for item in parsed_items:
            cat_id = ExternalSource.classify_incident(item["titulo"], item["descripcion"], categorias=categorias)
            municipio, lat, lng = ExternalSource.detect_municipality(f"{item['titulo']} {item['descripcion']}")
            try:
                cursor.execute("""
                    INSERT OR IGNORE INTO incidentes_externos (
                        fuente_id, titulo, descripcion, url_origen, fecha_publicacion,
                        categoria_sugerida_id, municipio_detectado, latitud_sugerida, longitud_sugerida,
                        estado_moderacion
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pendiente')
                """, (
                    source_row["id"],
                    item["titulo"],
                    item["descripcion"],
                    item["url_origen"],
                    item["fecha_publicacion"],
                    cat_id,
                    municipio,
                    lat,
                    lng
                ))
                if cursor.rowcount > 0:
                    nuevos += 1
            except Exception:
                continue

        cursor.execute(
            "UPDATE fuentes_externas SET ultima_sincronizacion = CURRENT_TIMESTAMP WHERE id = ?",
            (source_row["id"],)
        )
        conn.commit()
        conn.close()
        return nuevos

    @staticmethod
    def sync_all_active(fetcher=None):
        """Sincroniza todas las fuentes activas y retorna un resumen."""
        sources = ExternalSource.get_all_sources(include_inactive=False)
        total_nuevos = 0
        errores = []

        for src in sources:
            try:
                total_nuevos += ExternalSource.sync_source(src, fetcher=fetcher)
            except Exception as e:
                errores.append(f"{src['nombre']}: {str(e)}")

        return {
            "fuentes_procesadas": len(sources),
            "total_nuevos": total_nuevos,
            "errores": errores
        }

    @staticmethod
    def get_incidents(estado_moderacion=None, limit=100):
        """Lista los incidentes externos capturados con información de fuente y categoría sugerida."""
        conn = get_db_connection()
        query = """
            SELECT ie.*,
                   fe.nombre as fuente_nombre,
                   c.nombre as categoria_nombre,
                   c.icono as categoria_icono,
                   r.folio as reporte_folio
            FROM incidentes_externos ie
            LEFT JOIN fuentes_externas fe ON ie.fuente_id = fe.id
            LEFT JOIN categorias c ON ie.categoria_sugerida_id = c.id
            LEFT JOIN reportes r ON ie.reporte_id = r.id
            WHERE 1=1
        """
        params = []
        if estado_moderacion:
            query += " AND ie.estado_moderacion = ?"
            params.append(estado_moderacion)

        query += " ORDER BY ie.fecha_captura DESC, ie.id DESC LIMIT ?"
        params.append(limit)

        rows = conn.execute(query, tuple(params)).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_moderation_counts():
        """Retorna el conteo de incidentes externos por estado de moderación."""
        conn = get_db_connection()
        row = conn.execute("""
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN estado_moderacion = 'Pendiente' THEN 1 ELSE 0 END) as pendientes,
                SUM(CASE WHEN estado_moderacion = 'Aprobado' THEN 1 ELSE 0 END) as aprobados,
                SUM(CASE WHEN estado_moderacion = 'Descartado' THEN 1 ELSE 0 END) as descartados
            FROM incidentes_externos
        """).fetchone()
        conn.close()
        return {
            "total": row["total"] or 0,
            "pendientes": row["pendientes"] or 0,
            "aprobados": row["aprobados"] or 0,
            "descartados": row["descartados"] or 0
        }

    @staticmethod
    def approve_incident(incident_id, admin_user_id, categoria_id=None, direccion=None, latitud=None, longitud=None, prioridad="Media"):
        """Convierte un incidente externo en un reporte oficial visible en el mapa y listado público."""
        conn = get_db_connection()
        inc = conn.execute("""
            SELECT ie.*, fe.nombre as fuente_nombre
            FROM incidentes_externos ie
            LEFT JOIN fuentes_externas fe ON ie.fuente_id = fe.id
            WHERE ie.id = ?
        """, (incident_id,)).fetchone()
        conn.close()

        if not inc:
            return {"success": False, "error": "Incidente externo no encontrado."}
        if inc["estado_moderacion"] == "Aprobado" and inc["reporte_id"]:
            return {"success": False, "error": "Este incidente ya fue aprobado y publicado."}

        cat_id = categoria_id or inc["categoria_sugerida_id"]
        if not cat_id:
            cats = Category.get_all(include_inactive=False)
            cat_id = cats[0]["id"] if cats else 1

        dir_final = (direccion or "").strip() or f"{inc['municipio_detectado'] or 'Tamaulipas'} (Detectado vía {inc['fuente_nombre'] or 'Fuente Externa'})"
        lat_final = latitud if latitud not in (None, "") else inc["latitud_sugerida"]
        lng_final = longitud if longitud not in (None, "") else inc["longitud_sugerida"]

        descripcion_final = f"{inc['descripcion']}\n\nFuente original: {inc['url_origen']}"
        fuente_label = f"Fuente Externa: {inc['fuente_nombre'] or 'RSS'}"

        res = Report.create(
            usuario_id=admin_user_id,
            categoria_id=cat_id,
            titulo=inc["titulo"],
            descripcion=descripcion_final,
            direccion=dir_final,
            latitud=lat_final,
            longitud=lng_final,
            prioridad=prioridad,
            fuente_origen=fuente_label
        )

        if not res["success"]:
            return res

        conn = get_db_connection()
        conn.execute("""
            UPDATE incidentes_externos
            SET estado_moderacion = 'Aprobado', reporte_id = ?
            WHERE id = ?
        """, (res["id"], incident_id))
        conn.commit()
        conn.close()

        return {"success": True, "reporte_id": res["id"], "folio": res["folio"]}

    @staticmethod
    def discard_incident(incident_id):
        """Marca un incidente externo como descartado en la bandeja de moderación."""
        conn = get_db_connection()
        conn.execute(
            "UPDATE incidentes_externos SET estado_moderacion = 'Descartado' WHERE id = ?",
            (incident_id,)
        )
        conn.commit()
        conn.close()
