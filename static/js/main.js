// ==========================================================================
// REPORTE CIUDADANO - INTERACCIONES JS PRINCIPALES
// ==========================================================================

document.addEventListener('DOMContentLoaded', function () {
    // 1. Auto-cerrar alertas Flash después de 6 segundos
    const flashAlerts = document.querySelectorAll('.alert-dismissible');
    flashAlerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) bsAlert.close();
        }, 6000);
    });

    // 2. Previsualización de imagen al subir foto en formulario
    const fotoInput = document.getElementById('foto');
    const fotoPreview = document.getElementById('fotoPreview');
    const previewContainer = document.getElementById('previewContainer');

    if (fotoInput && fotoPreview) {
        fotoInput.addEventListener('change', function () {
            const file = this.files[0];
            if (file) {
                // Validación tamaño máximo (10 MB en frontend)
                if (file.size > 10 * 1024 * 1024) {
                    alert('El archivo es demasiado grande. El límite máximo es de 10 MB.');
                    this.value = '';
                    fotoPreview.style.display = 'none';
                    if (previewContainer) previewContainer.style.display = 'flex';
                    return;
                }

                // Validación de tipo de archivo
                if (!['image/jpeg', 'image/png', 'image/webp', 'image/jpg'].includes(file.type)) {
                    alert('Por favor selecciona una imagen válida (.jpg, .jpeg, .png, .webp).');
                    this.value = '';
                    fotoPreview.style.display = 'none';
                    return;
                }

                const reader = new FileReader();
                reader.onload = function (e) {
                    fotoPreview.src = e.target.result;
                    fotoPreview.style.display = 'block';
                    if (previewContainer) previewContainer.style.display = 'none';
                };
                reader.readAsDataURL(file);
            }
        });
    }

    // 3. Confirmaciones para acciones críticas
    const confirmButtons = document.querySelectorAll('[data-confirm]');
    confirmButtons.forEach(btn => {
        btn.addEventListener('click', function (e) {
            const message = this.getAttribute('data-confirm') || '¿Está seguro de realizar esta acción?';
            if (!confirm(message)) {
                e.preventDefault();
            }
        });
    });
});

// 4. Utilidad para inicializar el Selector de Ubicación en Leaflet (Centrado en Tamaulipas / Tampico)
function initMapPicker(defaultLat = 22.2550, defaultLng = -97.8686) {
    const mapElement = document.getElementById('map-picker');
    if (!mapElement) return;

    const latInput = document.getElementById('latitud');
    const lngInput = document.getElementById('longitud');

    // Revisar si ya existen coordenadas previas
    const initLat = parseFloat(latInput.value) || defaultLat;
    const initLng = parseFloat(lngInput.value) || defaultLng;

    const map = L.map('map-picker').setView([initLat, initLng], 14);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(map);

    let marker = L.marker([initLat, initLng], {
        draggable: true,
        title: "Ubicación del problema"
    }).addTo(map);

    marker.bindPopup("<b>Ubicación seleccionada</b><br>Arrastra este marcador o haz clic en el mapa.").openPopup();

    const direccionInput = document.getElementById('direccion');
    if (direccionInput) {
        direccionInput.addEventListener('input', function() {
            this.dataset.autofilled = "false";
        });
    }

    function reverseGeocode(lat, lng) {
        if (!direccionInput) return;
        // Consultar OpenStreetMap Nominatim para autocompletar calle y colonia en español
        fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lng}&zoom=18&addressdetails=1`, {
            headers: { 'Accept-Language': 'es' }
        })
        .then(res => res.json())
        .then(data => {
            if (data && data.address) {
                const road = data.address.road || data.address.pedestrian || '';
                const houseNumber = data.address.house_number ? `#${data.address.house_number}` : '';
                const suburb = data.address.neighbourhood || data.address.suburb || data.address.city_district || '';
                const city = data.address.city || data.address.town || data.address.municipality || 'Tamaulipas';
                
                const parts = [road ? `${road} ${houseNumber}`.trim() : '', suburb, city].filter(Boolean);
                if (parts.length > 0) {
                    const fullAddress = parts.join(', ');
                    if (!direccionInput.value || direccionInput.dataset.autofilled === "true") {
                        direccionInput.value = fullAddress;
                        direccionInput.dataset.autofilled = "true";
                    }
                }
            }
        })
        .catch(err => console.log('[Geocoding] No disponible temporalmente:', err));
    }

    function updateCoordinates(lat, lng) {
        latInput.value = lat.toFixed(6);
        lngInput.value = lng.toFixed(6);
        reverseGeocode(lat, lng);
    }

    // Actualizar coordenadas iniciales si estaban vacías
    if (!latInput.value || !lngInput.value) {
        updateCoordinates(initLat, initLng);
    }

    // Al arrastrar marcador
    marker.on('dragend', function (event) {
        const position = marker.getLatLng();
        updateCoordinates(position.lat, position.lng);
    });

    // Al hacer clic en el mapa
    map.on('click', function (event) {
        marker.setLatLng(event.latlng);
        updateCoordinates(event.latlng.lat, event.latlng.lng);
    });

    // Botón para geolocalización actual
    const btnGeo = document.getElementById('btn-get-location');
    if (btnGeo) {
        btnGeo.addEventListener('click', function () {
            if ("geolocation" in navigator) {
                btnGeo.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Localizando...';
                btnGeo.disabled = true;

                navigator.geolocation.getCurrentPosition(
                    function (position) {
                        const userLat = position.coords.latitude;
                        const userLng = position.coords.longitude;
                        map.setView([userLat, userLng], 16);
                        marker.setLatLng([userLat, userLng]);
                        updateCoordinates(userLat, userLng);
                        marker.bindPopup("<b>Tu ubicación detectada</b>").openPopup();
                        btnGeo.innerHTML = '<i class="bi bi-geo-alt-fill me-1"></i> Ubicación obtenida';
                        btnGeo.disabled = false;
                    },
                    function (error) {
                        alert("No fue posible obtener tu ubicación automáticamente: " + error.message);
                        btnGeo.innerHTML = '<i class="bi bi-geo-alt me-1"></i> Obtener mi ubicación actual';
                        btnGeo.disabled = false;
                    },
                    { enableHighAccuracy: true, timeout: 8000 }
                );
            } else {
                alert("La geolocalización no está soportada por tu navegador.");
            }
        });
    }

    // Invalida tamaño para corregir render al estar en pestañas o contenedores dinámicos
    setTimeout(() => { map.invalidateSize(); }, 300);
}

