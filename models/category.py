import sqlite3
import sys
import os
import re

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import get_db_connection

def slugify(text):
    text = text.lower().strip()
    text = re.sub(r'[áàäâ]', 'a', text)
    text = re.sub(r'[éèëê]', 'e', text)
    text = re.sub(r'[íìïî]', 'i', text)
    text = re.sub(r'[óòöô]', 'o', text)
    text = re.sub(r'[úùüû]', 'u', text)
    text = re.sub(r'[ñ]', 'n', text)
    text = re.sub(r'[^a-z0-9]+', '-', text)
    return text.strip('-')

class Category:
    @staticmethod
    def get_all(include_inactive=False):
        """Retorna todas las categorías con el conteo de reportes asociados."""
        conn = get_db_connection()
        query = """
            SELECT c.*, COUNT(r.id) as total_reportes
            FROM categorias c
            LEFT JOIN reportes r ON r.categoria_id = c.id
        """
        if not include_inactive:
            query += " WHERE c.activa = 1"
        query += " GROUP BY c.id ORDER BY c.nombre ASC"
        
        categories = conn.execute(query).fetchall()
        conn.close()
        return [dict(c) for c in categories]

    @staticmethod
    def get_by_id(cat_id):
        conn = get_db_connection()
        cat = conn.execute("SELECT * FROM categorias WHERE id = ?", (cat_id,)).fetchone()
        conn.close()
        return dict(cat) if cat else None

    @staticmethod
    def create(nombre, icono="bi-exclamation-triangle", descripcion=""):
        slug = slugify(nombre)
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO categorias (nombre, slug, icono, descripcion, activa)
                VALUES (?, ?, ?, ?, 1)
            """, (nombre.strip(), slug, icono.strip(), descripcion.strip()))
            conn.commit()
            return {"success": True, "id": cursor.lastrowid, "error": None}
        except sqlite3.IntegrityError:
            return {"success": False, "id": None, "error": "Ya existe una categoría con ese nombre."}
        except Exception as e:
            return {"success": False, "id": None, "error": str(e)}
        finally:
            conn.close()

    @staticmethod
    def update(cat_id, nombre, icono, descripcion, activa=1):
        slug = slugify(nombre)
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                UPDATE categorias
                SET nombre = ?, slug = ?, icono = ?, descripcion = ?, activa = ?
                WHERE id = ?
            """, (nombre.strip(), slug, icono.strip(), descripcion.strip(), activa, cat_id))
            conn.commit()
            return {"success": True, "error": None}
        except sqlite3.IntegrityError:
            return {"success": False, "error": "Ya existe otra categoría con ese nombre."}
        except Exception as e:
            return {"success": False, "error": str(e)}
        finally:
            conn.close()

    @staticmethod
    def toggle_active(cat_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE categorias SET activa = CASE WHEN activa = 1 THEN 0 ELSE 1 END WHERE id = ?", (cat_id,))
        conn.commit()
        conn.close()
        return True

