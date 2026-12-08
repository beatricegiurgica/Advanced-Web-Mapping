// EverydayRadius Service Worker
// Strategy: cache-first for map tiles, network-first for API, offline fallback for pages.

const CACHE_NAME = 'everydayradius-v1';
const TILE_CACHE = 'er-tiles-v1';
const OFFLINE_URL = '/';

const PRECACHE = [
    '/',
    '/saved/',
    '/my-places/',
    '/about/',
];

// ── Install: precache shell pages ──────────────────────────────────────────
self.addEventListener('install', event => {
    event.waitUntil(
        caches.open(CACHE_NAME).then(cache => cache.addAll(PRECACHE))
    );
    self.skipWaiting();
});

// ── Activate: clean up old caches ─────────────────────────────────────────
self.addEventListener('activate', event => {
    event.waitUntil(
        caches.keys().then(keys =>
            Promise.all(
                keys.filter(k => k !== CACHE_NAME && k !== TILE_CACHE).map(k => caches.delete(k))
            )
        )
    );
    self.clients.claim();
});

// ── Fetch ──────────────────────────────────────────────────────────────────
self.addEventListener('fetch', event => {
    const url = new URL(event.request.url);

    // Map tiles: cache-first (they don't change)
    if (url.hostname.includes('openstreetmap.org') || url.hostname.includes('tile.')) {
        event.respondWith(
            caches.open(TILE_CACHE).then(cache =>
                cache.match(event.request).then(cached =>
                    cached || fetch(event.request).then(response => {
                        if (response.ok) cache.put(event.request, response.clone());
                        return response;
                    })
                )
            )
        );
        return;
    }

    // API endpoints: network-first, no caching
    if (url.pathname.startsWith('/api/') || url.pathname === '/health/') {
        event.respondWith(
            fetch(event.request).catch(() =>
                new Response(
                    JSON.stringify({error: 'You are offline. API unavailable.'}),
                    {headers: {'Content-Type': 'application/json'}}
                )
            )
        );
        return;
    }

    // Static assets: cache-first
    if (url.pathname.startsWith('/static/')) {
        event.respondWith(
            caches.match(event.request).then(cached =>
                cached || fetch(event.request).then(response => {
                    if (response.ok) {
                        caches.open(CACHE_NAME).then(c => c.put(event.request, response.clone()));
                    }
                    return response;
                })
            )
        );
        return;
    }

    // HTML pages: network-first, fall back to cache then offline page
    event.respondWith(
        fetch(event.request)
            .then(response => {
                if (response.ok) {
                    caches.open(CACHE_NAME).then(c => c.put(event.request, response.clone()));
                }
                return response;
            })
            .catch(() =>
                caches.match(event.request).then(cached => cached || caches.match(OFFLINE_URL))
            )
    );
});
