from flask import Blueprint, render_template, request, jsonify, flash, session
from models import Category, Report

public_bp = Blueprint("public", __name__)

@public_bp.route("/")
def index():
    categorias = Category.get_all(include_inactive=False)
    stats = Report.get_statistics()
    # Últimos reportes resueltos o recientes para mostrar transparencia comunitaria
    recientes = Report.get_all(limit=4)
    return render_template("index.html", categorias=categorias, stats=stats, recientes=recientes)

@public_bp.route("/mapa")
def mapa():
    categorias = Category.get_all(include_inactive=False)
    categoria_id = request.args.get("categoria_id", type=int)
    estado = request.args.get("estado", type=str)
    
    reportes_mapa = Report.get_for_map(categoria_id=categoria_id, estado=estado)
    return render_template(
        "mapa.html",
        categorias=categorias,
        reportes=reportes_mapa,
        selected_cat=categoria_id,
        selected_estado=estado
    )

@public_bp.route("/api/reportes-mapa")
def api_reportes_mapa():
    categoria_id = request.args.get("categoria_id", type=int)
    estado = request.args.get("estado", type=str)
    reportes = Report.get_for_map(categoria_id=categoria_id, estado=estado)
    return jsonify(reportes)

@public_bp.route("/consultar", methods=["GET", "POST"])
@public_bp.route("/consulta-folio", methods=["GET", "POST"])
def consulta_folio():
    """Permite a cualquier ciudadano consultar el estatus en vivo y bitácora de su reporte sin iniciar sesión."""
    folio = request.values.get("folio", "").strip()
    reporte = None
    historial = []
    ha_votado = False

    if folio:
        reporte = Report.get_by_folio(folio)
        if reporte:
            historial = Report.get_history(reporte["id"])
            if "user_id" in session:
                ha_votado = Report.has_user_voted(reporte["id"], session["user_id"])
        else:
            flash(f"No se encontró ningún reporte registrado con el folio '{folio}'. Revisa que esté escrito correctamente.", "warning")

    return render_template(
        "consulta_folio.html",
        folio=folio,
        reporte=reporte,
        historial=historial,
        ha_votado=ha_votado
    )
