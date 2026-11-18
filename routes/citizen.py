import os
import uuid
from werkzeug.utils import secure_filename
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app, jsonify
from models import Report, Category, User, Notification
from . import login_required

citizen_bp = Blueprint("citizen", __name__)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@citizen_bp.route("/reportes/nuevo", methods=["GET", "POST"])
@login_required
def nuevo_reporte():
    categorias = Category.get_all(include_inactive=False)

    if request.method == "POST":
        categoria_id = request.form.get("categoria_id", type=int)
        titulo = request.form.get("titulo", "").strip()
        descripcion = request.form.get("descripcion", "").strip()
        direccion = request.form.get("direccion", "").strip()
        latitud = request.form.get("latitud")
        longitud = request.form.get("longitud")

        # Validaciones
        if not categoria_id or not titulo or not descripcion or not direccion:
            flash("Por favor completa todos los campos marcados como obligatorios.", "warning")
            return render_template("citizen/nuevo_reporte.html", categorias=categorias, form_data=request.form)

        # Manejo de fotografía
        foto_filename = None
        if "foto" in request.files:
            file = request.files["foto"]
            if file and file.filename != "":
                if allowed_file(file.filename):
                    ext = file.filename.rsplit(".", 1)[1].lower()
                    unique_name = f"rep_{uuid.uuid4().hex[:12]}.{ext}"
                    upload_path = os.path.join(current_app.config["UPLOAD_FOLDER"], unique_name)
                    os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
                    file.save(upload_path)
                    foto_filename = unique_name
                else:
                    flash("Formato de imagen no permitido. Utiliza JPG, PNG o WEBP.", "danger")
                    return render_template("citizen/nuevo_reporte.html", categorias=categorias, form_data=request.form)

        result = Report.create(
            usuario_id=session["user_id"],
            categoria_id=categoria_id,
            titulo=titulo,
            descripcion=descripcion,
            direccion=direccion,
            latitud=latitud if latitud else None,
            longitud=longitud if longitud else None,
            foto=foto_filename
        )

        if result["success"]:
            flash(f"¡Reporte registrado exitosamente con folio {result['folio']}! Las autoridades han sido notificadas.", "success")
            return redirect(url_for("citizen.mis_reportes"))
        else:
            flash(f"Error al guardar el reporte: {result['error']}", "danger")
            return render_template("citizen/nuevo_reporte.html", categorias=categorias, form_data=request.form)

    return render_template("citizen/nuevo_reporte.html", categorias=categorias, form_data={})

@citizen_bp.route("/mis-reportes")
@login_required
def mis_reportes():
    estado = request.args.get("estado")
    reportes = Report.get_by_user(session["user_id"], status=estado)
    return render_template("citizen/mis_reportes.html", reportes=reportes, selected_estado=estado)

@citizen_bp.route("/reportes/<int:id>")
@login_required
def detalle_reporte(id):
    reporte = Report.get_by_id(id)
    if not reporte:
        flash("El reporte solicitado no existe.", "warning")
        return redirect(url_for("citizen.mis_reportes"))

    # Los ciudadanos pueden ver su propio reporte o si son admin
    if session.get("user_rol") != "admin" and reporte["usuario_id"] != session["user_id"]:
        # Si no es de su autoría directa, redirigir a la consulta pública por folio para que lo vea sin restricciones privadas
        return redirect(url_for("public.consulta_folio", folio=reporte["folio"]))

    historial = Report.get_history(id)
    ha_votado = Report.has_user_voted(id, session["user_id"])

    return render_template(
        "citizen/detalle_reporte.html",
        reporte=reporte,
        historial=historial,
        ha_votado=ha_votado
    )

@citizen_bp.route("/reportes/<int:id>/votar", methods=["POST"])
@login_required
def votar_reporte(id):
    """Permite votar o retirar voto 'A mí también me afecta'."""
    reporte = Report.get_by_id(id)
    if not reporte:
        return jsonify({"success": False, "error": "Reporte no encontrado"}), 404

    res = Report.toggle_vote(id, session["user_id"])
    if request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json:
        return jsonify({"success": True, **res})

    msg = "¡Has manifestado tu apoyo a este reporte comunitario!" if res["voted"] else "Has retirado tu apoyo a este reporte."
    flash(msg, "info")
    return redirect(request.referrer or url_for("public.consulta_folio", folio=reporte["folio"]))

@citizen_bp.route("/notificaciones")
@login_required
def notificaciones():
    """Centro de avisos y notificaciones del ciudadano."""
    notifs = Notification.get_by_user(session["user_id"], limit=50)
    return render_template("citizen/notificaciones.html", notificaciones=notifs)

@citizen_bp.route("/api/notificaciones/marcar-leida/<int:id>", methods=["POST"])
@login_required
def marcar_notificacion(id):
    """Marca una notificación como leída vía AJAX."""
    Notification.mark_as_read(id, session["user_id"])
    return jsonify({"success": True})

@citizen_bp.route("/api/notificaciones/marcar-todas-leidas", methods=["POST"])
@login_required
def marcar_todas_notificaciones():
    """Marca todas las notificaciones del usuario como leídas."""
    Notification.mark_all_as_read(session["user_id"])
    flash("Todas tus notificaciones se han marcado como leídas.", "success")
    return redirect(url_for("citizen.notificaciones"))

@citizen_bp.route("/perfil", methods=["GET", "POST"])
@login_required
def perfil():
    user = User.find_by_id(session["user_id"])
    if not user:
        session.clear()
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        action = request.form.get("action")

        if action == "update_info":
            nombre = request.form.get("nombre", "").strip()
            telefono = request.form.get("telefono", "").strip()
            colonia = request.form.get("colonia", "").strip()

            if not nombre:
                flash("El nombre completo no puede estar vacío.", "warning")
            else:
                User.update_profile(user["id"], nombre, telefono, colonia)
                session["user_nombre"] = nombre
                flash("Perfil actualizado correctamente.", "success")
                return redirect(url_for("citizen.perfil"))

        elif action == "change_password":
            current_pass = request.form.get("current_password", "")
            new_pass = request.form.get("new_password", "")
            confirm_pass = request.form.get("confirm_password", "")

            if not User.verify_password(user["password_hash"], current_pass):
                flash("La contraseña actual es incorrecta.", "danger")
            elif len(new_pass) < 6:
                flash("La nueva contraseña debe tener al menos 6 caracteres.", "warning")
            elif new_pass != confirm_pass:
                flash("Las nuevas contraseñas no coinciden.", "warning")
            else:
                User.update_password(user["id"], new_pass)
                flash("Contraseña actualizada con éxito.", "success")
                return redirect(url_for("citizen.perfil"))

    return render_template("citizen/perfil.html", user=user)
