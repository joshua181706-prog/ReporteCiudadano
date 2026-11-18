import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import sys
import os

# Asegurar import de database
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import get_db_connection

class User:
    @staticmethod
    def create(nombre, email, password, telefono=None, colonia=None, rol="ciudadano"):
        """Crea un nuevo usuario con contraseña hasheada."""
        password_hash = generate_password_hash(password)
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO usuarios (nombre, email, password_hash, telefono, colonia, rol)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (nombre.strip(), email.strip().lower(), password_hash, telefono, colonia, rol))
            conn.commit()
            user_id = cursor.lastrowid
            return {"success": True, "id": user_id, "error": None}
        except sqlite3.IntegrityError:
            return {"success": False, "id": None, "error": "El correo electrónico ya está registrado."}
        except Exception as e:
            return {"success": False, "id": None, "error": str(e)}
        finally:
            conn.close()

    @staticmethod
    def find_by_email(email):
        """Busca un usuario por su correo electrónico."""
        conn = get_db_connection()
        user = conn.execute("SELECT * FROM usuarios WHERE email = ?", (email.strip().lower(),)).fetchone()
        conn.close()
        return dict(user) if user else None

    @staticmethod
    def find_by_id(user_id):
        """Busca un usuario por su ID."""
        conn = get_db_connection()
        user = conn.execute("SELECT * FROM usuarios WHERE id = ?", (user_id,)).fetchone()
        conn.close()
        return dict(user) if user else None

    @staticmethod
    def verify_password(stored_hash, password):
        """Comprueba el hash de la contraseña."""
        return check_password_hash(stored_hash, password)

    @staticmethod
    def get_all(search_query=None):
        """Obtiene la lista completa de usuarios con búsqueda opcional."""
        conn = get_db_connection()
        if search_query:
            query = """
                SELECT id, nombre, email, telefono, colonia, rol, activo, fecha_registro,
                       (SELECT COUNT(*) FROM reportes WHERE reportes.usuario_id = usuarios.id) as total_reportes
                FROM usuarios
                WHERE nombre LIKE ? OR email LIKE ? OR colonia LIKE ?
                ORDER BY fecha_registro DESC
            """
            wildcard = f"%{search_query}%"
            users = conn.execute(query, (wildcard, wildcard, wildcard)).fetchall()
        else:
            query = """
                SELECT id, nombre, email, telefono, colonia, rol, activo, fecha_registro,
                       (SELECT COUNT(*) FROM reportes WHERE reportes.usuario_id = usuarios.id) as total_reportes
                FROM usuarios
                ORDER BY fecha_registro DESC
            """
            users = conn.execute(query).fetchall()
        conn.close()
        return [dict(u) for u in users]

    @staticmethod
    def update_profile(user_id, nombre, telefono, colonia):
        """Actualiza la información del perfil del usuario."""
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE usuarios
            SET nombre = ?, telefono = ?, colonia = ?
            WHERE id = ?
        """, (nombre.strip(), telefono, colonia, user_id))
        conn.commit()
        conn.close()
        return True

    @staticmethod
    def update_password(user_id, new_password):
        """Actualiza la contraseña del usuario."""
        conn = get_db_connection()
        cursor = conn.cursor()
        password_hash = generate_password_hash(new_password)
        cursor.execute("UPDATE usuarios SET password_hash = ? WHERE id = ?", (password_hash, user_id))
        conn.commit()
        conn.close()
        return True

    @staticmethod
    def toggle_active(user_id):
        """Activa o desactiva un usuario."""
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE usuarios SET activo = CASE WHEN activo = 1 THEN 0 ELSE 1 END WHERE id = ?", (user_id,))
        conn.commit()
        conn.close()
        return True

    @staticmethod
    def change_role(user_id, new_role):
        """Cambia el rol del usuario (ciudadano / admin)."""
        if new_role not in ["ciudadano", "admin"]:
            return False
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE usuarios SET rol = ? WHERE id = ?", (new_role, user_id))
        conn.commit()
        conn.close()
        return True

