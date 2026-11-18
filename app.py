import os
from flask import Flask, render_template, session
from database import init_db
from models import User, Category, Notification

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def create_app():
    app = Flask(__name__)
    
    # Configuración de la aplicación
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "reporte-ciudadano-secret-key-2026-bat-security")
    app.config["UPLOAD_FOLDER"] = os.path.join(BASE_DIR, "static", "uploads")
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB máximo por subida

    # Asegurar que existan directorios de subidas
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Inicializar Base de Datos SQLite y datos de prueba
    init_db()

    # Registrar Blueprints
    from routes.public import public_bp
    from routes.auth import auth_bp
    from routes.citizen import citizen_bp
    from routes.admin import admin_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(citizen_bp)
    app.register_blueprint(admin_bp)

    # Inyección de contexto global para plantillas Jinja2
    @app.context_processor
    def inject_global_vars():
        current_user = None
        notificaciones_unread_count = 0
        notificaciones_recientes = []
        if "user_id" in session:
            current_user = User.find_by_id(session["user_id"])
            if current_user:
                notificaciones_unread_count = Notification.get_unread_count(session["user_id"])
                notificaciones_recientes = Notification.get_by_user(session["user_id"], limit=5)

        categorias_globales = Category.get_all(include_inactive=False)
        return {
            "current_user": current_user,
            "categorias_globales": categorias_globales,
            "notificaciones_unread_count": notificaciones_unread_count,
            "notificaciones_recientes": notificaciones_recientes
        }

    # Rutas para Progressive Web App (PWA) instalable en Android y Apple
    @app.route("/manifest.json")
    def manifest():
        return app.send_static_file("manifest.json")

    @app.route("/sw.js")
    def service_worker():
        response = app.send_static_file("sw.js")
        response.headers["Content-Type"] = "application/javascript"
        response.headers["Service-Worker-Allowed"] = "/"
        return response

    # Manejo de errores personalizados
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(500)
    def internal_server_error(e):
        return render_template("errors/500.html"), 500

    return app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)

