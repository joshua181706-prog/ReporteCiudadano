import unittest
import os
import io
import json
from app import create_app
from database import init_db, get_db_connection
from models import User, Category, Report, ExternalSource

TINY_PNG = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\rIDATx\x9cc\xf8\xff\xff?\x00\x05\xfe\x02\xfe\xa7V\x01w\x00\x00\x00\x00IEND\xaeB`\x82'

class ReporteCiudadanoTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.app.config["WTF_CSRF_ENABLED"] = False
        self.client = self.app.test_client()

    def test_01_database_tables_exist(self):
        """Verifica que las tablas de la base de datos existan y tengan registros."""
        conn = get_db_connection()
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        table_names = [t["name"] for t in tables]
        conn.close()
        
        self.assertIn("usuarios", table_names)
        self.assertIn("categorias", table_names)
        self.assertIn("reportes", table_names)

    def test_02_home_page_renders_successfully(self):
        """Verifica que la página principal cargue con status 200 y contenga los textos clave."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        content = response.data.decode("utf-8")
        self.assertIn("REPORTE", content)
        self.assertIn("CIUDADANO", content)
        self.assertIn("Una comunidad mejor comienza con un reporte", content)
        self.assertIn("Crear nuevo reporte", content)
        self.assertIn("Consultar reportes", content)
        self.assertIn("Baches", content)
        self.assertIn("Alumbrado público", content)

    def test_03_map_page_and_api(self):
        """Verifica el mapa interactivo y el endpoint JSON."""
        response = self.client.get("/mapa")
        self.assertEqual(response.status_code, 200)

        api_resp = self.client.get("/api/reportes-mapa")
        self.assertEqual(api_resp.status_code, 200)
        data = json.loads(api_resp.data)
        self.assertIsInstance(data, list)
        self.assertGreater(len(data), 0)
        self.assertIn("latitud", data[0])
        self.assertIn("longitud", data[0])

        # Verificar PWA manifest y service worker
        res_manifest = self.client.get("/manifest.json")
        self.assertEqual(res_manifest.status_code, 200)
        manifest_data = json.loads(res_manifest.data)
        self.assertEqual(manifest_data["display"], "standalone")

        res_sw = self.client.get("/sw.js")
        self.assertEqual(res_sw.status_code, 200)

    def test_04_user_registration_and_login(self):
        """Prueba registro e inicio de sesión de un nuevo ciudadano."""
        email_test = "vecino_prueba@ciudadano.mx"
        # 1. Registro
        res_reg = self.client.post("/registro", data={
            "nombre": "Vecino Prueba",
            "email": email_test,
            "telefono": "555-111-2222",
            "colonia": "Colonia Moderna",
            "password": "Password123!",
            "confirm_password": "Password123!"
        }, follow_redirects=True)
        self.assertEqual(res_reg.status_code, 200)

        # 2. Login con credenciales correctas
        res_login = self.client.post("/login", data={
            "email": email_test,
            "password": "Password123!"
        }, follow_redirects=True)
        self.assertEqual(res_login.status_code, 200)
        self.assertIn("Mis Reportes Comunitarios", res_login.data.decode("utf-8"))

    def test_05_admin_security_restriction(self):
        """Comprueba que un usuario ciudadano normal NO pueda ingresar al panel administrativo."""
        # Login como ciudadano
        self.client.post("/login", data={
            "email": "ciudadano@ejemplo.com",
            "password": "Ciudadano123!"
        }, follow_redirects=True)

        # Intento de acceso a ruta protegida de admin
        res_admin = self.client.get("/admin/dashboard", follow_redirects=True)
        self.assertEqual(res_admin.status_code, 200)
        content = res_admin.data.decode("utf-8")
        # Debe redirigir a index y mostrar mensaje de advertencia
        self.assertIn("No tienes permisos suficientes", content)

    def test_06_admin_full_access(self):
        """Comprueba que el administrador acceda al dashboard y visualice métricas."""
        # Login como admin
        self.client.post("/login", data={
            "email": "admin@reporteciudadano.gob.mx",
            "password": "AdminPassword123!"
        }, follow_redirects=True)

        res_dashboard = self.client.get("/admin/dashboard")
        self.assertEqual(res_dashboard.status_code, 200)
        content = res_dashboard.data.decode("utf-8")
        self.assertIn("Tablero de Control Institucional", content)
        self.assertIn("Total de Reportes", content)

    def test_07_citizen_create_report_and_admin_update(self):
        """Flujo completo: Ciudadano crea reporte, Administrador lo revisa y actualiza estado."""
        # 1. Login como ciudadano
        self.client.post("/login", data={
            "email": "ciudadano@ejemplo.com",
            "password": "Ciudadano123!"
        }, follow_redirects=True)

        # 2. Crear nuevo reporte con foto simulada
        fake_photo = (io.BytesIO(TINY_PNG), "bache_foto.png")
        post_data = {
            "categoria_id": 1,
            "titulo": "Bache urgente en esquina escolar",
            "descripcion": "Bache de grandes dimensiones que pone en riesgo a los niños.",
            "direccion": "Calle Escolar #10, Col. Centro",
            "latitud": "19.3850",
            "longitud": "-99.1750",
            "foto": fake_photo
        }
        res_create = self.client.post("/reportes/nuevo", data=post_data, content_type="multipart/form-data", follow_redirects=True)
        self.assertEqual(res_create.status_code, 200)
        self.assertIn("Reporte registrado exitosamente", res_create.data.decode("utf-8"))

        # Obtener el reporte recién creado
        conn = get_db_connection()
        rep = conn.execute("SELECT * FROM reportes WHERE titulo = ? ORDER BY id DESC LIMIT 1", ("Bache urgente en esquina escolar",)).fetchone()
        conn.close()
        self.assertIsNotNone(rep)
        rep_id = rep["id"]
        self.assertEqual(rep["estado"], "Pendiente")

        # 3. Logout ciudadano y Login admin
        self.client.get("/logout", follow_redirects=True)
        self.client.post("/login", data={
            "email": "admin@reporteciudadano.gob.mx",
            "password": "AdminPassword123!"
        }, follow_redirects=True)

        # 4. Admin actualiza estado a 'En proceso' con respuesta
        res_update = self.client.post(f"/admin/reportes/{rep_id}", data={
            "estado": "En proceso",
            "respuesta_admin": "Cuadrilla 4 enviada al sitio para bacheo asfáltico."
        }, follow_redirects=True)
        self.assertEqual(res_update.status_code, 200)

        # 5. Admin actualiza a 'Resuelto'
        res_resolved = self.client.post(f"/admin/reportes/{rep_id}", data={
            "estado": "Resuelto",
            "respuesta_admin": "Bache reparado con mezcla asfáltica en frío y compactado."
        }, follow_redirects=True)
        self.assertEqual(res_resolved.status_code, 200)

        # 6. Verificar en base de datos
        conn = get_db_connection()
        rep_updated = conn.execute("SELECT * FROM reportes WHERE id = ?", (rep_id,)).fetchone()
        conn.close()
        self.assertEqual(rep_updated["estado"], "Resuelto")
        self.assertIn("Bache reparado", rep_updated["respuesta_admin"])

    def test_08_evidence_before_after_and_timeline(self):
        """Verifica la carga de evidencia de solución ('Después'), bitácora (Timeline) y notificación."""
        # Login como admin
        self.client.post("/login", data={
            "email": "admin@reporteciudadano.gob.mx",
            "password": "AdminPassword123!"
        }, follow_redirects=True)

        fake_res_photo = (io.BytesIO(TINY_PNG), "bache_reparado.png")
        res_post = self.client.post("/admin/reportes/1", data={
            "estado": "Resuelto",
            "respuesta_admin": "Bache completamente rellenado y pavimentado.",
            "foto_resolucion": fake_res_photo
        }, content_type="multipart/form-data", follow_redirects=True)
        self.assertEqual(res_post.status_code, 200)

        # Comprobar en base de datos que se guardó la foto de resolución
        conn = get_db_connection()
        rep = conn.execute("SELECT foto_resolucion FROM reportes WHERE id = 1").fetchone()
        self.assertIsNotNone(rep["foto_resolucion"])

        # Comprobar que existe historial de línea de tiempo
        historial = conn.execute("SELECT * FROM historial_reportes WHERE reporte_id = 1").fetchall()
        self.assertGreater(len(historial), 0)

        # Comprobar que se generó notificación al usuario
        notifs = conn.execute("SELECT * FROM notificaciones WHERE reporte_id = 1").fetchall()
        self.assertGreater(len(notifs), 0)
        conn.close()

    def test_09_community_votes_validation(self):
        """Verifica el sistema de validación comunitaria ('A mí también me afecta' / Votos)."""
        # Login como ciudadano
        self.client.post("/login", data={
            "email": "ciudadano@ejemplo.com",
            "password": "Ciudadano123!"
        }, follow_redirects=True)

        # Votar reporte 2 vía AJAX
        res_vote = self.client.post("/reportes/2/votar", headers={"X-Requested-With": "XMLHttpRequest"})
        self.assertEqual(res_vote.status_code, 200)
        data = json.loads(res_vote.data)
        self.assertTrue(data["success"])
        self.assertIn("voted", data)
        self.assertIn("votes_count", data)

    def test_10_public_folio_lookup(self):
        """Verifica la consulta pública de reportes por folio sin necesidad de login."""
        # 1. Consulta con folio existente
        res_found = self.client.get("/consultar?folio=RC-2026-0001")
        self.assertEqual(res_found.status_code, 200)
        content = res_found.data.decode("utf-8")
        self.assertIn("RC-2026-0001", content)
        self.assertIn("Evidencia Fotográfica", content)
        self.assertIn("Línea de Tiempo", content)

        # 2. Consulta con folio inexistente
        res_not_found = self.client.get("/consultar?folio=RC-INEXISTENTE-9999")
        self.assertEqual(res_not_found.status_code, 200)
        self.assertIn("No se encontró ningún reporte", res_not_found.data.decode("utf-8"))

    def test_11_admin_export_csv(self):
        """Verifica la exportación de reportes a archivo CSV con codificación Excel en el panel admin."""
        # Login como admin
        self.client.post("/login", data={
            "email": "admin@reporteciudadano.gob.mx",
            "password": "AdminPassword123!"
        }, follow_redirects=True)

        res_csv = self.client.get("/admin/reportes/exportar/csv")
        self.assertEqual(res_csv.status_code, 200)
        self.assertIn("text/csv", res_csv.headers.get("Content-Type", ""))
        self.assertIn("attachment; filename=", res_csv.headers.get("Content-Disposition", ""))
        csv_text = res_csv.data.decode("utf-8-sig")
        self.assertIn("Folio,Categoría,Título", csv_text)
        self.assertIn("RC-2026-0001", csv_text)

    def test_12_admin_printable_sheet(self):
        """Verifica la generación de la ficha técnica oficial imprimible con QR."""
        # Login como admin
        self.client.post("/login", data={
            "email": "admin@reporteciudadano.gob.mx",
            "password": "AdminPassword123!"
        }, follow_redirects=True)

        res_sheet = self.client.get("/admin/reportes/1/imprimir")
        self.assertEqual(res_sheet.status_code, 200)
        content = res_sheet.data.decode("utf-8")
        self.assertIn("FOLIO DE CONTROL", content)
        self.assertIn("RESPONSABLE DE CUADRILLA", content)

    def test_13_notifications_center(self):
        """Verifica la visualización de notificaciones y la acción de marcarlas como leídas."""
        # Login como ciudadano
        self.client.post("/login", data={
            "email": "ciudadano@ejemplo.com",
            "password": "Ciudadano123!"
        }, follow_redirects=True)

        res_notifs = self.client.get("/notificaciones")
        self.assertEqual(res_notifs.status_code, 200)
        self.assertIn("Centro de Notificaciones", res_notifs.data.decode("utf-8"))

        # Marcar notificación 1 como leída vía AJAX
        res_mark = self.client.post("/api/notificaciones/marcar-leida/1")
        self.assertEqual(res_mark.status_code, 200)
        data = json.loads(res_mark.data)
        self.assertTrue(data["success"])

    def test_14_external_rss_collector_and_moderation(self):
        """Verifica el parseo RSS, clasificación automática y flujo de moderación en Admin."""
        sample_rss = b"""<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0">
            <channel>
                <title>Noticias Tamaulipas</title>
                <item>
                    <title>Enorme bache en avenida principal de Tampico afecta circulacion</title>
                    <link>https://ejemplo.local/noticias/bache-tampico-test-1</link>
                    <description>Vecinos reportan hundimiento y baches peligrosos en Tampico.</description>
                    <pubDate>Mon, 30 Nov 2026 12:00:00 GMT</pubDate>
                </item>
                <item>
                    <title>Fuga de agua potable en colonia centro de Reynosa</title>
                    <link>https://ejemplo.local/noticias/fuga-reynosa-test-2</link>
                    <description>Reportan fuga de agua en tuberia principal.</description>
                    <pubDate>Mon, 30 Nov 2026 13:00:00 GMT</pubDate>
                </item>
            </channel>
        </rss>"""

        # 1. Verificar parseo y clasificación
        items = ExternalSource.parse_rss_xml(sample_rss)
        self.assertEqual(len(items), 2)
        municipio, lat, lng = ExternalSource.detect_municipality(items[0]["titulo"])
        self.assertEqual(municipio, "Tampico")
        self.assertIsNotNone(lat)

        # 2. Sincronizar usando un fetcher simulado sobre la primera fuente
        sources = ExternalSource.get_all_sources()
        self.assertGreater(len(sources), 0)

        try:
            nuevos = ExternalSource.sync_source(sources[0], fetcher=lambda url: sample_rss)
            self.assertEqual(nuevos, 2)

            # 3. Login como admin y acceder a la bandeja /admin/fuentes
            self.client.post("/login", data={
                "email": "admin@reporteciudadano.gob.mx",
                "password": "AdminPassword123!"
            }, follow_redirects=True)

            res_fuentes = self.client.get("/admin/fuentes")
            self.assertEqual(res_fuentes.status_code, 200)
            html_fuentes = res_fuentes.data.decode("utf-8")
            self.assertIn("Enorme bache en avenida principal de Tampico", html_fuentes)

            # 4. Obtener los IDs insertados y probar aprobar uno y descartar el otro
            pendientes = ExternalSource.get_incidents(estado_moderacion="Pendiente")
            inc_bache = next(i for i in pendientes if i["url_origen"] == "https://ejemplo.local/noticias/bache-tampico-test-1")
            inc_fuga = next(i for i in pendientes if i["url_origen"] == "https://ejemplo.local/noticias/fuga-reynosa-test-2")

            res_aprobar = self.client.post(f"/admin/fuentes/incidentes/{inc_bache['id']}/aprobar", data={
                "categoria_id": inc_bache["categoria_sugerida_id"],
                "direccion": "Av. Hidalgo, Tampico",
                "prioridad": "Alta"
            }, follow_redirects=True)
            self.assertEqual(res_aprobar.status_code, 200)
            self.assertIn("Incidente aprobado y publicado en el mapa", res_aprobar.data.decode("utf-8"))

            res_descartar = self.client.post(f"/admin/fuentes/incidentes/{inc_fuga['id']}/descartar", follow_redirects=True)
            self.assertEqual(res_descartar.status_code, 200)
            self.assertIn("Incidente descartado", res_descartar.data.decode("utf-8"))
        finally:
            # Limpiar registros de prueba para no contaminar la BD
            conn = get_db_connection()
            row = conn.execute(
                "SELECT reporte_id FROM incidentes_externos WHERE url_origen = ?",
                ("https://ejemplo.local/noticias/bache-tampico-test-1",)
            ).fetchone()
            if row and row["reporte_id"]:
                conn.execute("DELETE FROM reportes WHERE id = ?", (row["reporte_id"],))
            conn.execute("DELETE FROM incidentes_externos WHERE url_origen LIKE 'https://ejemplo.local/%'")
            conn.commit()
            conn.close()

if __name__ == "__main__":
    unittest.main()

