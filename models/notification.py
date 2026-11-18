import sqlite3
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import get_db_connection

class Notification:
    @staticmethod
    def create(usuario_id, reporte_id, titulo, mensaje):
        """Crea una nueva notificación para un usuario."""
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO notificaciones (usuario_id, reporte_id, titulo, mensaje, leida)
                VALUES (?, ?, ?, ?, 0)
            """, (usuario_id, reporte_id, titulo.strip(), mensaje.strip()))
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    @staticmethod
    def get_by_user(usuario_id, unread_only=False, limit=20):
        """Retorna las notificaciones dirigidas a un usuario."""
        conn = get_db_connection()
        query = """
            SELECT n.*, r.folio as reporte_folio
            FROM notificaciones n
            LEFT JOIN reportes r ON n.reporte_id = r.id
            WHERE n.usuario_id = ?
        """
        params = [usuario_id]
        if unread_only:
            query += " AND n.leida = 0"
        query += " ORDER BY n.fecha DESC"
        if limit:
            query += " LIMIT ?"
            params.append(limit)

        notifs = conn.execute(query, tuple(params)).fetchall()
        conn.close()
        return [dict(n) for n in notifs]

    @staticmethod
    def get_unread_count(usuario_id):
        """Retorna el número de notificaciones sin leer de un usuario."""
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) as count FROM notificaciones WHERE usuario_id = ? AND leida = 0", (usuario_id,))
        count = cursor.fetchone()["count"]
        conn.close()
        return count

    @staticmethod
    def mark_as_read(notif_id, usuario_id):
        """Marca una notificación como leída."""
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE notificaciones
            SET leida = 1
            WHERE id = ? AND usuario_id = ?
        """, (notif_id, usuario_id))
        conn.commit()
        conn.close()
        return True

    @staticmethod
    def mark_all_as_read(usuario_id):
        """Marca todas las notificaciones de un usuario como leídas."""
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE notificaciones
            SET leida = 1
            WHERE usuario_id = ?
        """, (usuario_id,))
        conn.commit()
        conn.close()
        return True
