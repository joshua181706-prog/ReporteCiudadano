from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from models import User

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        if session.get("user_rol") == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("citizen.mis_reportes"))

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Por favor completa todos los campos requeridos.", "warning")
            return render_template("auth/login.html")

        user = User.find_by_email(email)
        if not user or not User.verify_password(user["password_hash"], password):
            flash("Credenciales incorrectas. Verifica tu correo y contraseña.", "danger")
            return render_template("auth/login.html")

        if not user.get("activo", 1):
            flash("Tu cuenta ha sido desactivada temporalmente. Contacta a soporte.", "danger")
            return render_template("auth/login.html")

        # Iniciar sesión en session
        session["user_id"] = user["id"]
        session["user_nombre"] = user["nombre"]
        session["user_email"] = user["email"]
        session["user_rol"] = user["rol"]

        flash(f"¡Bienvenido de vuelta, {user['nombre']}!", "success")

        next_page = request.args.get("next")
        if next_page and next_page.startswith("/"):
            return redirect(next_page)

        if user["rol"] == "admin":
            return redirect(url_for("admin.dashboard"))
        else:
            return redirect(url_for("citizen.mis_reportes"))

    return render_template("auth/login.html")

@auth_bp.route("/registro", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("public.index"))

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        email = request.form.get("email", "").strip().lower()
        telefono = request.form.get("telefono", "").strip()
        colonia = request.form.get("colonia", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        # Validaciones de servidor
        if not nombre or not email or not password or not confirm_password:
            flash("Por favor completa los campos obligatorios.", "warning")
            return render_template("auth/register.html")

        if len(password) < 6:
            flash("La contraseña debe tener al menos 6 caracteres.", "warning")
            return render_template("auth/register.html")

        if password != confirm_password:
            flash("Las contraseñas no coinciden. Inténtalo nuevamente.", "warning")
            return render_template("auth/register.html")

        result = User.create(
            nombre=nombre,
            email=email,
            password=password,
            telefono=telefono,
            colonia=colonia,
            rol="ciudadano"
        )

        if not result["success"]:
            flash(result["error"], "danger")
            return render_template("auth/register.html")

        flash("¡Registro exitoso! Ya puedes iniciar sesión con tu cuenta.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")

@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("Has cerrado sesión correctamente. ¡Hasta pronto!", "info")
    return redirect(url_for("public.index"))

