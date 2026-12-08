import sqlite3
from datetime import datetime
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import get_db_connection
from models.notification import Notification

class Report:
    @staticmethod
    def generate_folio():
        """Genera un folio único consecutivo en formato RC-AAAA-0001."""
        conn = get_db_connection()
        year = datetime.now().year
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) as count FROM reportes")
        total = cursor.fetchone()["count"] + 1
        conn.close()
        return f"RC-{year}-{total:04d}"

    @staticmethod
    def create(usuario_id, categoria_id, titulo, descripcion, direccion, latitud=None, longitud=None, foto=None, prioridad="Media", fuente_origen="Plataforma"):
        """Inserta un nuevo reporte en la base de datos y genera su registro inicial en el historial."""
        folio = Report.generate_folio()
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO reportes (
                    folio, usuario_id, categoria_id, titulo, descripcion,
                    foto, direccion, latitud, longitud, estado, prioridad, fuente_origen
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pendiente', ?, ?)
            """, (
                folio, usuario_id, categoria_id, titulo.strip(),
                descripcion.strip(), foto, direccion.strip(),
                float(latitud) if latitud else None,
                float(longitud) if longitud else None,
                prioridad, fuente_origen
            ))
            report_id = cursor.lastrowid

            # Registrar evento inicial en la línea de tiempo (Timeline)
            cursor.execute("""
                INSERT INTO historial_reportes (reporte_id, usuario_id, estado_anterior, estado_nuevo, comentario)
                VALUES (?, ?, NULL, 'Pendiente', 'Reporte ciudadano registrado exitosamente en la plataforma.')
            """, (report_id, usuario_id))

            conn.commit()
            return {"success": True, "id": report_id, "folio": folio, "error": None}
        except Exception as e:
            return {"success": False, "id": None, "folio": None, "error": str(e)}
        finally:
            conn.close()

    @staticmethod
    def get_by_id(report_id):
        """Retorna el detalle completo de un reporte por ID con usuario, categoría y conteo de votos."""
        conn = get_db_connection()
        query = """
            SELECT r.*,
                   u.nombre as usuario_nombre, u.email as usuario_email, u.telefono as usuario_telefono,
                   c.nombre as categoria_nombre, c.icono as categoria_icono,
                   COALESCE(v.votos_count, 0) as votos_count
            FROM reportes r
            INNER JOIN usuarios u ON r.usuario_id = u.id
            INNER JOIN categorias c ON r.categoria_id = c.id
            LEFT JOIN (
                SELECT reporte_id, COUNT(*) as votos_count
                FROM votos_reporte
                GROUP BY reporte_id
            ) v ON r.id = v.reporte_id
            WHERE r.id = ?
        """
        report = conn.execute(query, (report_id,)).fetchone()
        conn.close()
        return dict(report) if report else None

    @staticmethod
    def get_by_folio(folio):
        """Retorna un reporte por su número de folio (tolerante a mayúsculas/minúsculas)."""
        conn = get_db_connection()
        query = """
            SELECT r.*,
                   u.nombre as usuario_nombre, u.email as usuario_email,
                   c.nombre as categoria_nombre, c.icono as categoria_icono,
                   COALESCE(v.votos_count, 0) as votos_count
            FROM reportes r
            INNER JOIN usuarios u ON r.usuario_id = u.id
            INNER JOIN categorias c ON r.categoria_id = c.id
            LEFT JOIN (
                SELECT reporte_id, COUNT(*) as votos_count
                FROM votos_reporte
                GROUP BY reporte_id
            ) v ON r.id = v.reporte_id
            WHERE UPPER(TRIM(r.folio)) = UPPER(TRIM(?))
        """
        report = conn.execute(query, (folio,)).fetchone()
        conn.close()
        return dict(report) if report else None

    @staticmethod
    def get_by_user(user_id, status=None):
        """Retorna los reportes creados por un usuario específico con conteo de votos."""
        conn = get_db_connection()
        query = """
            SELECT r.*, c.nombre as categoria_nombre, c.icono as categoria_icono,
                   COALESCE(v.votos_count, 0) as votos_count
            FROM reportes r
            INNER JOIN categorias c ON r.categoria_id = c.id
            LEFT JOIN (
                SELECT reporte_id, COUNT(*) as votos_count
                FROM votos_reporte
                GROUP BY reporte_id
            ) v ON r.id = v.reporte_id
            WHERE r.usuario_id = ?
        """
        params = [user_id]
        if status:
            query += " AND r.estado = ?"
            params.append(status)
        query += " ORDER BY r.fecha_creacion DESC"

        reports = conn.execute(query, tuple(params)).fetchall()
        conn.close()
        return [dict(r) for r in reports]

    @staticmethod
    def get_all(categoria_id=None, estado=None, fecha_inicio=None, fecha_fin=None, busqueda=None, limit=None, orden_votos=False):
        """Retorna reportes con múltiples filtros dinámicos y conteo de votos comunitarios."""
        conn = get_db_connection()
        query = """
            SELECT r.*,
                   u.nombre as usuario_nombre, u.email as usuario_email, u.telefono as usuario_telefono,
                   c.nombre as categoria_nombre, c.icono as categoria_icono,
                   COALESCE(v.votos_count, 0) as votos_count
            FROM reportes r
            INNER JOIN usuarios u ON r.usuario_id = u.id
            INNER JOIN categorias c ON r.categoria_id = c.id
            LEFT JOIN (
                SELECT reporte_id, COUNT(*) as votos_count
                FROM votos_reporte
                GROUP BY reporte_id
            ) v ON r.id = v.reporte_id
            WHERE 1=1
        """
        params = []

        if categoria_id:
            query += " AND r.categoria_id = ?"
            params.append(categoria_id)

        if estado:
            query += " AND r.estado = ?"
            params.append(estado)

        if fecha_inicio:
            query += " AND DATE(r.fecha_creacion) >= DATE(?)"
            params.append(fecha_inicio)

        if fecha_fin:
            query += " AND DATE(r.fecha_creacion) <= DATE(?)"
            params.append(fecha_fin)

        if busqueda:
            query += " AND (r.folio LIKE ? OR r.titulo LIKE ? OR r.descripcion LIKE ? OR r.direccion LIKE ? OR u.nombre LIKE ?)"
            wildcard = f"%{busqueda.strip()}%"
            params.extend([wildcard, wildcard, wildcard, wildcard, wildcard])

        if orden_votos:
            query += " ORDER BY votos_count DESC, r.fecha_creacion DESC"
        else:
            query += " ORDER BY r.fecha_creacion DESC"

        if limit:
            query += " LIMIT ?"
            params.append(limit)

        reports = conn.execute(query, tuple(params)).fetchall()
        conn.close()
        return [dict(r) for r in reports]

    @staticmethod
    def get_for_map(categoria_id=None, estado=None):
        """Retorna reportes que tengan coordenadas válidas para mostrar en Leaflet."""
        conn = get_db_connection()
        query = """
            SELECT r.id, r.folio, r.titulo, r.descripcion, r.direccion, r.latitud, r.longitud,
                   r.estado, r.prioridad, r.foto, r.foto_resolucion, r.fecha_creacion,
                   c.nombre as categoria_nombre, c.icono as categoria_icono,
                   COALESCE(v.votos_count, 0) as votos_count
            FROM reportes r
            INNER JOIN categorias c ON r.categoria_id = c.id
            LEFT JOIN (
                SELECT reporte_id, COUNT(*) as votos_count
                FROM votos_reporte
                GROUP BY reporte_id
            ) v ON r.id = v.reporte_id
            WHERE r.latitud IS NOT NULL AND r.longitud IS NOT NULL
        """
        params = []
        if categoria_id:
            query += " AND r.categoria_id = ?"
            params.append(categoria_id)
        if estado:
            query += " AND r.estado = ?"
            params.append(estado)

        query += " ORDER BY r.fecha_creacion DESC"
        reports = conn.execute(query, tuple(params)).fetchall()
        conn.close()
        return [dict(r) for r in reports]

    @staticmethod
    def update_status(report_id, nuevo_estado, respuesta_admin=None, foto_resolucion=None, admin_id=None):
        """Actualiza el estado de un reporte, guarda evidencia de resolución, timeline y envía notificación."""
        if nuevo_estado not in ["Pendiente", "En proceso", "Resuelto"]:
            return False

        conn = get_db_connection()
        cursor = conn.cursor()

        # Obtener estado anterior y datos para notificación
        cursor.execute("SELECT id, folio, titulo, estado, usuario_id, foto_resolucion FROM reportes WHERE id = ?", (report_id,))
        rep_actual = cursor.fetchone()
        if not rep_actual:
            conn.close()
            return False

        estado_anterior = rep_actual["estado"]
        foto_res_final = foto_resolucion if foto_resolucion else rep_actual["foto_resolucion"]

        cursor.execute("""
            UPDATE reportes
            SET estado = ?,
                respuesta_admin = COALESCE(?, respuesta_admin),
                foto_resolucion = ?,
                fecha_actualizacion = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (nuevo_estado, respuesta_admin, foto_res_final, report_id))

        # Registrar en la línea de tiempo (Timeline) si hay cambio o comentario
        comentario_historial = respuesta_admin or f"El reporte cambió a estado {nuevo_estado}."
        cursor.execute("""
            INSERT INTO historial_reportes (reporte_id, usuario_id, estado_anterior, estado_nuevo, comentario)
            VALUES (?, ?, ?, ?, ?)
        """, (report_id, admin_id, estado_anterior, nuevo_estado, comentario_historial))

        # Notificar al ciudadano titular del reporte
        cursor.execute("""
            INSERT INTO notificaciones (usuario_id, reporte_id, titulo, mensaje)
            VALUES (?, ?, ?, ?)
        """, (
            rep_actual["usuario_id"],
            report_id,
            f"Actualización en reporte {rep_actual['folio']}",
            f"Tu reporte '{rep_actual['titulo']}' cambió a estado: '{nuevo_estado}'. Observación: {respuesta_admin or 'Sin comentarios adicionales.'}"
        ))

        conn.commit()
        conn.close()
        return True

    @staticmethod
    def delete(report_id):
        """Elimina un reporte."""
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM reportes WHERE id = ?", (report_id,))
        conn.commit()
        conn.close()
        return True

    @staticmethod
    def get_history(report_id):
        """Obtiene la línea de tiempo cronológica de un reporte."""
        conn = get_db_connection()
        query = """
            SELECT h.*, u.nombre as autor_nombre, u.rol as autor_rol
            FROM historial_reportes h
            LEFT JOIN usuarios u ON h.usuario_id = u.id
            WHERE h.reporte_id = ?
            ORDER BY h.fecha ASC
        """
        history = conn.execute(query, (report_id,)).fetchall()
        conn.close()
        return [dict(h) for h in history]

    @staticmethod
    def toggle_vote(reporte_id, usuario_id):
        """Permite a un ciudadano apoyar un reporte ('A mí también me afecta') o retirar su voto."""
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT id FROM votos_reporte WHERE reporte_id = ? AND usuario_id = ?", (reporte_id, usuario_id))
        existente = cursor.fetchone()

        if existente:
            cursor.execute("DELETE FROM votos_reporte WHERE id = ?", (existente["id"],))
            voted = False
        else:
            cursor.execute("INSERT INTO votos_reporte (reporte_id, usuario_id) VALUES (?, ?)", (reporte_id, usuario_id))
            voted = True

            # Notificar al autor del reporte si es otro usuario
            cursor.execute("SELECT usuario_id, folio, titulo FROM reportes WHERE id = ?", (reporte_id,))
            rep = cursor.fetchone()
            if rep and rep["usuario_id"] != usuario_id:
                cursor.execute("""
                    INSERT INTO notificaciones (usuario_id, reporte_id, titulo, mensaje)
                    VALUES (?, ?, ?, ?)
                """, (
                    rep["usuario_id"],
                    reporte_id,
                    f"Nuevo apoyo en tu reporte {rep['folio']}",
                    f"Un vecino ha manifestado que también le afecta tu reporte: '{rep['titulo']}'."
                ))

        conn.commit()

        # Recalcular conteo total
        cursor.execute("SELECT COUNT(*) as count FROM votos_reporte WHERE reporte_id = ?", (reporte_id,))
        total_votos = cursor.fetchone()["count"]
        conn.close()

        return {"voted": voted, "votes_count": total_votos}

    @staticmethod
    def has_user_voted(reporte_id, usuario_id):
        """Verifica si un usuario específico ya apoyó un reporte."""
        if not usuario_id:
            return False
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM votos_reporte WHERE reporte_id = ? AND usuario_id = ?", (reporte_id, usuario_id))
        result = cursor.fetchone() is not None
        conn.close()
        return result

    @staticmethod
    def get_statistics():
        """Calcula estadísticas generales para el panel administrativo y la página principal."""
        conn = get_db_connection()

        # Conteo por estado
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN estado = 'Pendiente' THEN 1 ELSE 0 END) as pendientes,
                SUM(CASE WHEN estado = 'En proceso' THEN 1 ELSE 0 END) as en_proceso,
                SUM(CASE WHEN estado = 'Resuelto' THEN 1 ELSE 0 END) as resueltos
            FROM reportes
        """)
        stats_counts = dict(cursor.fetchone() or {})

        # Conteo por categorías
        cursor.execute("""
            SELECT c.nombre, COUNT(r.id) as cantidad
            FROM categorias c
            LEFT JOIN reportes r ON r.categoria_id = c.id
            WHERE c.activa = 1
            GROUP BY c.id
            ORDER BY cantidad DESC
        """)
        por_categoria = [dict(row) for row in cursor.fetchall()]

        # Conteo mensual (últimos 6 meses)
        cursor.execute("""
            SELECT strftime('%Y-%m', fecha_creacion) as mes, COUNT(*) as cantidad
            FROM reportes
            GROUP BY mes
            ORDER BY mes ASC
            LIMIT 6
        """)
        por_mes = [dict(row) for row in cursor.fetchall()]

        # Total de apoyos comunitarios emitidos
        cursor.execute("SELECT COUNT(*) as total_votos FROM votos_reporte")
        total_votos = cursor.fetchone()["total_votos"]

        conn.close()
        return {
            "total": stats_counts.get("total") or 0,
            "pendientes": stats_counts.get("pendientes") or 0,
            "en_proceso": stats_counts.get("en_proceso") or 0,
            "resueltos": stats_counts.get("resueltos") or 0,
            "por_categoria": por_categoria,
            "por_mes": por_mes,
            "total_votos": total_votos
        }
