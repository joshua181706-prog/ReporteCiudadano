// Service Worker para Reporte Ciudadano (PWA)
const CACHE_NAME = 'reporte-ciudadano-v1';
const ASSETS_TO_CACHE = [
  '/',
  '/mapa',
  '/static/css/styles.css',
  '/static/js/main.js',
  '/static/img/logo.svg',
  '/static/img/logo-white.svg',
  '/static/img/hero-city.svg',
  '/static/img/placeholder.svg',
  '/static/img/icons/icon-192.png',
  '/static/img/icons/icon-512.png',
  '/static/img/icons/apple-touch-icon.png',
  '/static/manifest.json'
];

// Instalación del Service Worker
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      console.log('[PWA] Precaché de activos esenciales completado');
      return cache.addAll(ASSETS_TO_CACHE);
    })
  );
  self.skipWaiting();
});

// Activación y limpieza de cachés antiguos
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((cacheNames) => {
      return Promise.all(
        cacheNames.map((cache) => {
          if (cache !== CACHE_NAME) {
            console.log('[PWA] Eliminando caché antiguo:', cache);
            return caches.delete(cache);
          }
        })
      );
    })
  );
  self.clients.claim();
});

// Estrategia Network-First con fallback a caché
self.addEventListener('fetch', (event) => {
  // Ignorar peticiones que no sean GET (como uploads POST o apis)
  if (event.request.method !== 'GET') return;

  event.respondWith(
    fetch(event.request)
      .then((networkResponse) => {
        // Si la respuesta es válida, clonamos y guardamos en caché dinámico
        if (networkResponse && networkResponse.status === 200) {
          const responseToCache = networkResponse.clone();
          caches.open(CACHE_NAME).then((cache) => {
            cache.put(event.request, responseToCache);
          });
        }
        return networkResponse;
      })
      .catch(() => {
        // Si no hay red, responder desde el caché
        return caches.match(event.request);
      })
  );
});

