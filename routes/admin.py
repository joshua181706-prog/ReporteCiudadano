import os
import io
import csv
import uuid
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, Response, current_app, session
from models import Report, Category, User
from . import admin_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@admin_bp.route("/")
@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    stats = Report.get_statistics()
    categorias = Category.get_all(include_inactive=True)
    ultimos_reportes = Report.get_all(limit=8)
    usuarios_total = len(User.get_all())

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        categorias=categorias,
        ultimos_reportes=ultimos_reportes,
        usuarios_total=usuarios_total
    )

@admin_bp.route("/reportes")
@admin_required
def reportes():
    categoria_id = request.args.get("categoria_id", type=int)
    estado = request.args.get("estado")
    fecha_inicio = request.args.get("fecha_inicio")
    fecha_fin = request.args.get("fecha_fin")
    busqueda = request.args.get("busqueda")
    orden_votos = request.args.get("orden_votos") == "1"

    lista_reportes = Report.get_all(
        categoria_id=categoria_id,
        estado=estado,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        busqueda=busqueda,
        orden_votos=orden_votos
    )
    categorias = Category.get_all(include_inactive=True)

    return render_template(
        "admin/reportes.html",
        reportes=lista_reportes,
        categorias=categorias,
        filtro_categoria=categoria_id,
        filtro_estado=estado,
        filtro_fecha_inicio=fecha_inicio,
        filtro_fecha_fin=fecha_fin,
        filtro_busqueda=busqueda,
        orden_votos=orden_votos
    )

@admin_bp.route("/reportes/<int:id>", methods=["GET", "POST"])
@admin_required
def detalle_reporte(id):
    reporte = Report.get_by_id(id)
    if not reporte:
        flash("El reporte solicitado no existe.", "warning")
        return redirect(url_for("admin.reportes"))

    if request.method == "POST":
        nuevo_estado = request.form.get("estado")
        respuesta_admin = request.form.get("respuesta_admin", "").strip()

        # Manejo de fotografía de resolución (trabajo terminado)
        foto_res_filename = None
        if "foto_resolucion" in request.files:
            file = request.files["foto_resolucion"]
            if file and file.filename != "":
                if allowed_file(file.filename):
                    ext = file.filename.rsplit(".", 1)[1].lower()
                    unique_name = f"res_{uuid.uuid4().hex[:12]}.{ext}"
                    upload_path = os.path.join(current_app.config["UPLOAD_FOLDER"], unique_name)
                    os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
                    file.save(upload_path)
                    foto_res_filename = unique_name
                else:
                    flash("Formato de imagen no permitido para evidencia. Usa JPG, PNG o WEBP.", "danger")
                    return redirect(url_for("admin.detalle_reporte", id=id))

        if nuevo_estado in ["Pendiente", "En proceso", "Resuelto"]:
            admin_id = session.get("user_id")
            Report.update_status(
                report_id=id,
                nuevo_estado=nuevo_estado,
                respuesta_admin=respuesta_admin,
                foto_resolucion=foto_res_filename,
                admin_id=admin_id
            )
            flash(f"Estado del reporte #{reporte['folio']} actualizado a '{nuevo_estado}' y notificado al ciudadano.", "success")
            return redirect(url_for("admin.detalle_reporte", id=id))
        else:
            flash("Estado inválido seleccionado.", "danger")

    historial = Report.get_history(id)
    return render_template("admin/detalle_reporte.html", reporte=reporte, historial=historial)

@admin_bp.route("/reportes/exportar/csv")
@admin_required
def exportar_csv():
    """Exporta los reportes filtrados a un archivo CSV con formato legible en Excel (UTF-8 con BOM)."""
    categoria_id = request.args.get("categoria_id", type=int)
    estado = request.args.get("estado")
    fecha_inicio = request.args.get("fecha_inicio")
    fecha_fin = request.args.get("fecha_fin")
    busqueda = request.args.get("busqueda")

    lista_reportes = Report.get_all(
        categoria_id=categoria_id,
        estado=estado,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        busqueda=busqueda
    )

    output = io.StringIO()
    # Escribir BOM de UTF-8 para compatibilidad directa con Microsoft Excel en español
    output.write('\ufeff')
    writer = csv.writer(output, delimiter=',', quoting=csv.QUOTE_MINIMAL)

    # Cabeceras del reporte
    writer.writerow([
        "Folio",
        "Categoría",
        "Título",
        "Descripción",
        "Estado",
        "Apoyos Ciudadanos (+1)",
        "Dirección",
        "Latitud",
        "Longitud",
        "Ciudadano",
        "Email",
        "Teléfono",
        "Fecha Registro",
        "Respuesta Autoridad",
        "Tiene Evidencia Inicial",
        "Tiene Evidencia Resolución"
    ])

    for r in lista_reportes:
        writer.writerow([
            r["folio"],
            r["categoria_nombre"],
            r["titulo"],
            r["descripcion"].replace("\r\n", " ").replace("\n", " "),
            r["estado"],
            r.get("votos_count", 0),
            r["direccion"],
            r["latitud"] or "",
            r["longitud"] or "",
            r.get("usuario_nombre", ""),
            r.get("usuario_email", ""),
            r.get("usuario_telefono") or "No registrado",
            r["fecha_creacion"],
            (r["respuesta_admin"] or "Sin respuesta aún").replace("\r\n", " ").replace("\n", " "),
            "Sí" if r["foto"] else "No",
            "Sí" if r.get("foto_resolucion") else "No"
        ])

    filename = f"reportes_ciudadanos_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    csv_bytes = output.getvalue().encode("utf-8-sig")

    return Response(
        csv_bytes,
        mimetype="text/csv; charset=utf-8-sig",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@admin_bp.route("/reportes/<int:id>/imprimir")
@admin_required
def ficha_imprimible(id):
    """Genera la ficha técnica oficial imprimible y exportable a PDF con folio y firmas."""
    reporte = Report.get_by_id(id)
    if not reporte:
        flash("El reporte solicitado no existe.", "warning")
        return redirect(url_for("admin.reportes"))

    historial = Report.get_history(id)
    return render_template("admin/ficha_imprimible.html", reporte=reporte, historial=historial)

@admin_bp.route("/reportes/<int:id>/eliminar", methods=["POST"])
@admin_required
def eliminar_reporte(id):
    reporte = Report.get_by_id(id)
    if reporte:
        Report.delete(id)
        flash(f"Reporte {reporte['folio']} eliminado permanentemente.", "info")
    return redirect(url_for("admin.reportes"))

@admin_bp.route("/categorias", methods=["GET", "POST"])
@admin_required
def categorias():
    if request.method == "POST":
        action = request.form.get("action")

        if action == "crear":
            nombre = request.form.get("nombre", "").strip()
            icono = request.form.get("icono", "bi-exclamation-triangle").strip()
            descripcion = request.form.get("descripcion", "").strip()

            if not nombre:
                flash("El nombre de la categoría es obligatorio.", "warning")
            else:
                res = Category.create(nombre, icono, descripcion)
                if res["success"]:
                    flash(f"Categoría '{nombre}' creada exitosamente.", "success")
                else:
                    flash(res["error"], "danger")

        elif action == "editar":
            cat_id = request.form.get("cat_id", type=int)
            nombre = request.form.get("nombre", "").strip()
            icono = request.form.get("icono", "").strip()
            descripcion = request.form.get("descripcion", "").strip()
            activa = 1 if request.form.get("activa") == "on" else 0

            res = Category.update(cat_id, nombre, icono, descripcion, activa)
            if res["success"]:
                flash("Categoría actualizada correctamente.", "success")
            else:
                flash(res["error"], "danger")

        elif action == "toggle":
            cat_id = request.form.get("cat_id", type=int)
            Category.toggle_active(cat_id)
            flash("Estado de la categoría modificado.", "info")

        return redirect(url_for("admin.categorias"))

    lista_categorias = Category.get_all(include_inactive=True)
    return render_template("admin/categorias.html", categorias=lista_categorias)

@admin_bp.route("/usuarios")
@admin_required
def usuarios():
    busqueda = request.args.get("busqueda")
    lista_usuarios = User.get_all(search_query=busqueda)
    return render_template("admin/usuarios.html", usuarios=lista_usuarios, busqueda=busqueda)

@admin_bp.route("/usuarios/<int:id>/toggle-activo", methods=["POST"])
@admin_required
def toggle_usuario_activo(id):
    if id == session.get("user_id"):
        flash("No puedes desactivar tu propia cuenta de administrador en sesión.", "warning")
    else:
        User.toggle_active(id)
        flash("Estado del usuario modificado exitosamente.", "info")
    return redirect(url_for("admin.usuarios"))

@admin_bp.route("/usuarios/<int:id>/cambiar-rol", methods=["POST"])
@admin_required
def cambiar_rol_usuario(id):
    nuevo_rol = request.form.get("rol")
    if nuevo_rol in ["ciudadano", "admin"]:
        User.change_role(id, nuevo_rol)
        flash(f"Rol del usuario actualizado a '{nuevo_rol}'.", "success")
    return redirect(url_for("admin.usuarios"))

@admin_bp.route("/api/estadisticas")
@admin_required
def api_estadisticas():
    stats = Report.get_statistics()
    return jsonify(stats)
