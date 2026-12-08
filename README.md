# 🏛️ REPORTE CIUDADANO - Plataforma Web Comunitaria

**Reporte Ciudadano** es una aplicación web integral diseñada para fortalecer el vínculo entre los habitantes de una comunidad y sus administraciones locales. Permite registrar incidencias urbanas (baches, luminarias apagadas, fugas de agua, acumulación de basura, áreas verdes y señalamientos), geolocalizarlas sobre un mapa interactivo en tiempo real y darles seguimiento puntual desde su captura hasta su resolución definitiva.

---

## 🎨 Identidad Visual y Diseño

- **Color Primario (Institucional):** Azul Marino (`#0B192C` / `#1E3E62`).
- **Color de Fondo:** Blanco y gris sutil (`#FFFFFF` / `#F8FAFC`).
- **Secciones y Tarjetas:** Azul Claro (`#E0F2FE` / `#F0F7FF`).
- **Reportes Resueltos:** Verde Esmeralda (`#10B981`).
- **Detalles y Botones Clave:** Amarillo / Ámbar Cálido (`#F59E0B`).
- **Logotipo:** Escudo cívico moderno con una sutil silueta abstracta de murciélago como elemento secundario de vigilancia comunitaria, manteniendo el protagonismo en el texto **REPORTE CIUDADANO**.
- **Diseño Adaptable (Responsive):** Totalmente optimizado para computadoras de escritorio, portátiles, tabletas y dispositivos móviles celulares.

---

## 🛠️ Tecnologías Empleadas

- **Lenguaje:** Python 3.10 o superior (compatible con Python 3.14).
- **Backend / Servidor:** Flask con arquitectura modular basada en Blueprints.
- **Base de Datos:** SQLite (`reporte_ciudadano.db`) con soporte de llaves foráneas e integridad referencial.
- **Frontend:** HTML5, CSS3 personalizado y JavaScript (ES6+).
- **Framework UI:** Bootstrap 5.3 + Bootstrap Icons.
- **Mapeo y Geolocalización:** Leaflet 1.9 + OpenStreetMap configurado y centrado en el **Estado de Tamaulipas** (Tampico, Cd. Madero, Altamira, Cd. Victoria, Reynosa, Matamoros, Nuevo Laredo).
- **Gráficas y Estadísticas:** Chart.js 4.4.
- **Soporte Móvil Nativo (PWA):** Web App Manifest, Service Worker y metaetiquetas para instalación directa en teléfonos **Android** y **Apple (iOS)** sin depender de tiendas de pago.
- **Seguridad:** Encriptación y comprobación de contraseñas mediante hashing (`Werkzeug`), protección de rutas y control estricto de roles.

---

## 📁 Estructura del Proyecto

```text
ReporteCiudadano/
├── app.py                      # Punto de entrada, configuración de Flask y registro de rutas
├── database.py                 # Conexión SQLite, creación de tablas y sembrado de datos iniciales
├── requirements.txt            # Dependencias del proyecto
├── test_app.py                 # Suite de pruebas unitarias y de integración
├── README.md                   # Documentación completa y guía de uso
├── models/
│   ├── __init__.py             # Exportación unificada de modelos
│   ├── user.py                 # Gestión de usuarios, autenticación y contraseñas
│   ├── category.py             # Gestión de categorías de incidencias
│   ├── report.py               # Gestión de reportes, folios, votos y estadísticas
│   ├── notification.py         # Centro de notificaciones y avisos automáticos
│   └── external_source.py      # Recopilación RSS, clasificación automática y moderación
├── routes/
│   ├── __init__.py             # Decoradores de autenticación (@login_required, @admin_required)
│   ├── auth.py                 # Rutas de login, registro y logout
│   ├── public.py               # Portada principal, consulta por folio y mapa público
│   ├── citizen.py              # Creación de reportes, votos comunitarios y notificaciones
│   └── admin.py                # Dashboard, exportación CSV, fichas oficiales e incidencias
├── templates/
│   ├── base.html               # Plantilla maestra con navbar, campanita y buscador
│   ├── index.html              # Portada institucional con rastreo de folio
│   ├── mapa.html               # Mapa interactivo con clustering (Leaflet)
│   ├── consulta_folio.html     # Consulta pública con seguimiento en vivo y timeline
│   ├── auth/
│   │   ├── login.html          # Inicio de sesión con botones de prueba rápida
│   │   └── register.html       # Registro de nuevos ciudadanos
│   ├── citizen/
│   │   ├── nuevo_reporte.html  # Formulario con geocodificación inversa automática
│   │   ├── mis_reportes.html   # Tabla e historial con badges de colores
│   │   ├── detalle_reporte.html# Comparativa Antes/Después, timeline y apoyos
│   │   ├── notificaciones.html # Bandeja de avisos y actualizaciones
│   │   └── perfil.html         # Datos personales y cambio de contraseña
│   ├── admin/
│   │   ├── dashboard.html      # Panel con métricas y gráficas (Chart.js)
│   │   ├── reportes.html       # Gestión con ordenamiento por votos y descarga CSV
│   │   ├── detalle_reporte.html# Subida de evidencia de solución y bitácora
│   │   ├── ficha_imprimible.html# Ficha oficial con código QR y firmas de entrega
│   │   ├── fuentes.html        # Bandeja de moderación de fuentes externas RSS
│   │   ├── categorias.html     # Alta, edición y activación de categorías
│   │   └── usuarios.html       # Control de roles y estado de cuentas
│   └── errors/
│       ├── 404.html            # Error página no encontrada
│       ├── 403.html            # Error acceso restringido
│       └── 500.html            # Error interno del servidor
└── static/
    ├── css/
    │   └── styles.css          # Estilos institucionales y diseño responsive
    ├── js/
    │   ├── main.js             # Interacciones del mapa, geolocalización y previsualización
    │   └── admin_charts.js     # Configuración de gráficas con Chart.js
    ├── img/
    │   ├── logo.svg            # Logotipo principal con murciélago discreto
    │   ├── logo-white.svg      # Logotipo en versión clara para navbar
    │   ├── hero-city.svg       # Ilustración comunitaria vectorial para portada
    │   └── placeholder.svg     # Imagen por defecto para reportes sin foto
    └── uploads/
        └── .gitkeep            # Directorio de almacenamiento de fotografías subidas
```

---

## 🚀 Instalación y Puesta en Marcha

### 1. Clonar el repositorio e ingresar al directorio
Abre una terminal y ejecuta:

```bash
git clone https://github.com/joshua181706-prog/ReporteCiudadano.git
cd ReporteCiudadano
```

> **Opcional (Entorno virtual):**
> ```bash
> py -m venv .venv
> .venv\Scripts\activate
> ```

### 2. Instalar dependencias
Asegúrate de contar con Python 3.10 o superior y ejecuta:

```bash
py -m pip install -r requirements.txt
# O bien en entornos estándar:
# pip install -r requirements.txt
```

### 3. Inicializar la base de datos (Opcional, se ejecuta automáticamente)
La base de datos SQLite y los datos de prueba se configuran y pueblan automáticamente al arrancar la aplicación por primera vez. Si deseas forzar la inicialización manual, ejecuta:

```bash
py database.py
```

### 4. Iniciar el servidor web
Ejecuta:

```bash
py app.py
```

Abre tu navegador de preferencia en:
👉 **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 👥 Cuentas de Acceso de Demostración

El sistema incluye usuarios preconfigurados para pruebas académicas y de evaluación:

| Rol | Correo Electrónico | Contraseña | Funcionalidades |
| :--- | :--- | :--- | :--- |
| **Administrador** | `admin@reporteciudadano.gob.mx` | `AdminPassword123!` | Acceso total al panel, cambio de estados, estadísticas, categorías y usuarios. |
| **Ciudadano** | `ciudadano@ejemplo.com` | `Ciudadano123!` | Crear reportes, subir fotos, ver "Mis Reportes", consultar perfil. |

*(En la pantalla de inicio de sesión dispones de botones de un solo clic para autocompletar estas credenciales).*

---

## 📱 Instalación en Dispositivos Móviles (Android y Apple iOS)

La aplicación está construida con tecnología **Progressive Web App (PWA)**, lo que permite instalarla directamente en cualquier smartphone con icono oficial, pantalla de inicio independiente y ejecución en pantalla completa sin barra de direcciones:

### En Android (Chrome / Edge / Samsung Internet):
1. Conecta tu teléfono a la misma red Wi-Fi de tu computadora.
2. Abre Google Chrome o Edge en tu celular y entra a `http://<IP_LOCAL>:5000` (ej. `http://192.168.1.138:5000`).
3. Toca el menú de opciones (**⋮**) en la esquina superior derecha.
4. Presiona **"Instalar aplicación"** o **"Agregar a pantalla principal"**.
5. ¡Listo! Se creará el acceso directo con el icono institucional en tu menú de apps.

### En Apple (iPhone / iPad - Safari):
1. Conecta tu dispositivo a la misma red Wi-Fi.
2. Abre **Safari** e ingresa a `http://<IP_LOCAL>:5000` (ej. `http://192.168.1.138:5000`).
3. Presiona el botón **Compartir** (icono de cuadro con flecha hacia arriba).
4. Desplázate hacia abajo y selecciona **"Agregar a pantalla de inicio"** (ícono de `+`).
5. Presiona **"Agregar"** en la esquina superior derecha. La app se abrirá en pantalla completa como una app nativa de iOS.

---

## 📋 Módulos del Sistema

### 1. Página Principal (Home)
- Logotipo oficial con isotipo discreto.
- Menú de navegación adaptable y contextual (varía según sesión iniciada).
- Eslogan central: *"Una comunidad mejor comienza con un reporte"*.
- Acceso directo a **"Crear nuevo reporte"** y **"Consultar reportes"**.
- Despliegue de las 6 categorías principales en tarjetas:
  1. **Baches**
  2. **Alumbrado público**
  3. **Basura**
  4. **Fugas de agua**
  5. **Parques**
  6. **Señalamientos**
- Métricas comunitarias en tiempo real y vitrina de reportes recientemente resueltos.

### 2. Sistema de Autenticación y Usuarios
- Registro de ciudadanos con validación en servidor de nombres, colonia, teléfono y contraseñas.
- Contraseñas almacenadas de forma segura con algoritmo `pbkdf2:sha256`.
- Separación de privilegios mediante decoradores `@login_required` y `@admin_required`.
- Los ciudadanos son bloqueados con alerta informativa si intentan ingresar a módulos de administración.

### 3. Módulo de Nuevos Reportes
- Selector de categoría dinámica desde base de datos.
- Título y descripción detallada del problema.
- Carga de fotografía con previsualización inmediata en navegador y validación de extensiones seguras (`.jpg`, `.jpeg`, `.png`, `.webp`).
- Ubicación doble: dirección textual + selector visual interactivo sobre mapa OpenStreetMap / Leaflet con marcador arrastrable y botón *"Obtener mi ubicación actual"*.
- Generación automática de Folio consecutivo institucional (ej. `RC-2026-0001`).

### 4. Módulo Mis Reportes (Ciudadano)
- Listado de incidencias generadas por el usuario autenticado.
- Vista de tabla en computadoras y tarjetas adaptadas en teléfonos celulares.
- Identificación visual de estados por código de color institucional:
  - 🟡 **Pendiente:** Ámbar / Amarillo.
  - 🔵 **En proceso:** Azul Institucional.
  - 🟢 **Resuelto:** Verde Esmeralda.
- Vista detallada con línea de tiempo de atención, respuesta oficial de las cuadrillas y mapa de ubicación.

### 5. Panel Administrativo
- **Tarjetas KPI:** Total de reportes, pendientes, en proceso y resueltos.
- **Gráficas Interactivas (Chart.js):**
  - Donut de distribución porcentual por estado.
  - Gráfica de barras de volumen por categoría de incidencia.
- **Filtros Avanzados:** Filtrado simultáneo por categoría, estado, rango de fechas y buscador de texto libre.
- **Atención Técnica:** Modificación del estado del reporte y registro de observaciones/dictámenes públicos para los vecinos.
- **Administrador de Categorías:** Alta de nuevas tipologías, modificación de iconos y activación/desactivación.
- **Administrador de Usuarios:** Visualización de ciudadanos, conteo de reportes aportados, alternancia de rol (Ciudadano/Admin) y suspensión de cuentas.
- **Fuentes Externas (RSS / Noticias):** Sincronización de feeds RSS locales, detección automática de categoría y municipio de Tamaulipas mediante palabras clave, y bandeja de moderación para aprobar o descartar incidentes antes de publicarlos en el mapa.

### 6. Mapa Interactivo Comunitario
- Integración completa con **Leaflet** y teselas de **OpenStreetMap**.
- Marcadores diferenciados por color de estado con iconos temáticos.
- Ventana emergente (*Popup*) con miniatura de fotografía, folio, título, dirección y enlace a la ficha técnica.
- Filtros reactivos por categoría y estado de reporte.

---

## 🧪 Pruebas Automatizadas

El proyecto incluye una suite de pruebas automatizadas con `unittest`. Para ejecutarla:

```bash
py test_app.py
```

Se validan automáticamente:
1. Existencia e integridad de tablas SQLite.
2. Renderizado de la página principal y textos requeridos.
3. Carga del mapa y respuesta del endpoint JSON de coordenadas.
4. Flujo de registro y autenticación ciudadana.
5. Restricción de seguridad de usuarios no autorizados al área de administración.
6. Acceso del administrador a métricas y gráficas.
7. Ciclo de vida completo de un reporte (Creación por ciudadano -> Revisión admin -> Cambio a "En proceso" -> Cambio a "Resuelto" con respuesta técnica).

---

## 🤖 Uso de Inteligencia Artificial

Durante el desarrollo de este proyecto se utilizó asistencia de Inteligencia Artificial como herramienta de apoyo técnico, manteniendo en todo momento la supervisión, validación y pruebas por parte del autor:

| Herramienta | Propósito de uso |
| :--- | :--- |
| **Antigravity (Google DeepMind / Gemini)** | Apoyo en el diseño de la arquitectura modular en Flask, generación y refactorización de plantillas HTML/Bootstrap 5 y scripts de Leaflet/Chart.js, implementación del módulo de fuentes externas RSS, redacción de pruebas automatizadas (`unittest`), estructuración del `README.md` y maquetación del informe final. |

> Todo el código generado o asistido por IA fue revisado, adaptado al contexto local (Tamaulipas), integrado manualmente y verificado mediante la suite de pruebas (`py test_app.py`) y ejecución en vivo.

---

## 🔗 Repositorio

- **GitHub:** [https://github.com/joshua181706-prog/ReporteCiudadano](https://github.com/joshua181706-prog/ReporteCiudadano)

---

## 📄 Licencia y Uso Académico

Proyecto desarrollado como solución integral de participación ciudadana y gobierno digital bajo arquitectura limpia y modular en Python y Flask.

