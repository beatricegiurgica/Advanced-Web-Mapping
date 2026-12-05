console.log('map.js (Week 5) loaded');

// ── State ───────────────────────────────────────────────────────────────────
let citiesData   = [];
let markers      = {};
let map          = null;
let heatLayer    = null;

let proximityMode  = null;   // 'nearest' | 'radius' | null
let searchMarker   = null;
let radiusCircle   = null;
let proximityLayer = null;
let radiusLayer    = null;

const DUBLIN     = [53.3498, -6.2603];
const INITIAL_ZOOM = 6;
const API_URL    = '/api/cities/';

// ── Gradients ───────────────────────────────────────────────────────────────
const GRADIENTS = {
    default: { 0.2: '#0000ff', 0.5: '#00ffff', 0.75: '#ffff00', 1: '#ff0000' },
    nearest: { 0.2: '#00ffff', 0.5: '#00ff00', 0.75: '#ffff00', 1: '#ff7f00' },
    radius:  { 0.2: '#00ff00', 0.5: '#ffff00', 0.75: '#ff7f00', 1: '#ff0000' },
};

// ── Helpers ─────────────────────────────────────────────────────────────────
function formatNumber(n) {
    return n.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
}

function showLoading(show) {
    document.getElementById('loading').style.display = show ? 'block' : 'none';
}

function replaceHeatmap(heatData, mode) {
    if (heatLayer) map.removeLayer(heatLayer);
    heatLayer = L.heatLayer(heatData, {
        radius:     25,
        blur:       15,
        maxZoom:    10,
        minOpacity: 0.2,
        gradient:   GRADIENTS[mode] || GRADIENTS.default,
    }).addTo(map);
}

function cityHeatData() {
    return citiesData
        .map(c => [parseFloat(c.latitude), parseFloat(c.longitude), 0.8])
        .filter(([lat, lng]) => Number.isFinite(lat) && Number.isFinite(lng));
}

// ── Proximity helpers ────────────────────────────────────────────────────────
function clearProximityResults() {
    if (searchMarker) { map.removeLayer(searchMarker); searchMarker = null; }
    if (radiusCircle) { map.removeLayer(radiusCircle); radiusCircle = null; }
    proximityLayer?.clearLayers();
    radiusLayer?.clearLayers();
    document.getElementById('proximity-results').replaceChildren();
    replaceHeatmap(cityHeatData(), 'default');
}

function setProximityMode(mode) {
    proximityMode = (proximityMode === mode) ? null : mode;

    const radiusCtrl = document.getElementById('radius-control');
    radiusCtrl.style.display = proximityMode === 'radius' ? 'flex' : 'none';

    document.getElementById('nearest-search-btn')
        .classList.toggle('btn-active', proximityMode === 'nearest');
    document.getElementById('radius-search-btn')
        .classList.toggle('btn-active', proximityMode === 'radius');

    map.getContainer().style.cursor = proximityMode ? 'crosshair' : '';

    const status = document.getElementById('proximity-status');
    if (proximityMode) {
        status.textContent = 'Click a city marker on the map to search.';
    } else {
        status.textContent = 'Choose a search, then click a city marker.';
        clearProximityResults();
    }
}

function showProximityResults(cities, heading) {
    const panel = document.getElementById('proximity-results');
    panel.replaceChildren();

    const title = document.createElement('strong');
    title.textContent = heading;
    panel.append(title);

    const list = document.createElement('ol');
    cities.forEach(city => {
        const item = document.createElement('li');
        item.textContent = `${city.name}, ${city.country} — ${city.distance_km} km`;
        list.append(item);
    });
    panel.append(list);
}

async function runProximitySearch(city) {
    if (!proximityMode) return;

    const lat = Number(city.latitude);
    const lng = Number(city.longitude);
    const radiusKm   = Number(document.getElementById('radius-input').value);
    const isRadius   = proximityMode === 'radius';
    const statusEl   = document.getElementById('proximity-status');

    if (!Number.isFinite(lat) || !Number.isFinite(lng)) {
        statusEl.textContent = `${city.name} has invalid coordinates.`;
        return;
    }
    if (isRadius && (!Number.isFinite(radiusKm) || radiusKm <= 0 || radiusKm > 20000)) {
        statusEl.textContent = 'Enter a radius between 1 and 20000 km.';
        return;
    }

    statusEl.textContent = 'Searching…';
    clearProximityResults();

    try {
        const url  = isRadius ? '/api/cities/radius/' : '/api/cities/nearest/';
        const body = isRadius ? { lat, lng, radius_km: radiusKm } : { lat, lng };

        const response = await fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || `Search failed (${response.status})`);

        const cities  = isRadius ? data.cities : data.nearest_cities;
        const heading = isRadius
            ? `${data.total_found} cities within ${data.radius_km} km of ${city.name}`
            : `10 nearest cities to ${city.name}`;

        showProximityResults(cities, heading);

        // Origin marker
        searchMarker = L.marker([lat, lng]).addTo(map);

        // Result markers
        if (isRadius) {
            cities.forEach(c => L.circleMarker(
                [c.coordinates.lat, c.coordinates.lng],
                { radius: 6, fillColor: '#198754', color: '#145a32', weight: 2, fillOpacity: 0.8 }
            ).bindPopup(`<strong>${c.name}</strong><br>${c.country}<br>${c.distance_km} km`).addTo(radiusLayer));

            // Radius circle + fit view
            radiusCircle = L.circle([lat, lng], {
                radius: radiusKm * 1000,
                color: '#198754',
                fillOpacity: 0.08,
            }).addTo(map);

            map.fitBounds(radiusCircle.getBounds(), { padding: [30, 30], animate: false });
            map.setView([lat, lng], map.getZoom(), { animate: false });
        } else {
            cities.forEach((c, i) => {
                const icon = L.divIcon({
                    className: '',
                    html: `<div style="background:#0077b6;color:#fff;border-radius:50%;width:22px;height:22px;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:bold;border:2px solid #fff;">${i + 1}</div>`,
                    iconSize: [22, 22],
                    iconAnchor: [11, 11],
                });
                L.marker([c.coordinates.lat, c.coordinates.lng], { icon })
                    .bindPopup(`<strong>${c.name}</strong><br>${c.country}<br>${c.distance_km} km`)
                    .addTo(proximityLayer);
            });
            map.setView([lat, lng], Math.max(map.getZoom(), 6), { animate: false });
        }

        // Heatmap update
        const heatData = cities
            .map(c => [c.coordinates.lat, c.coordinates.lng, 1])
            .filter(([la, lo]) => Number.isFinite(la) && Number.isFinite(lo));
        replaceHeatmap(heatData, isRadius ? 'radius' : 'nearest');

        statusEl.textContent = 'Search complete.';
    } catch (err) {
        document.getElementById('proximity-status').textContent = err.message;
    }
}

// ── Markers ──────────────────────────────────────────────────────────────────
function createPopupContent(city) {
    return `
        <div class="city-popup">
            <h3>${city.name}</h3>
            <p><strong>Country:</strong> ${city.country}</p>
            ${city.region ? `<p><strong>Region:</strong> ${city.region}</p>` : ''}
            <p><strong>Population:</strong> ${formatNumber(city.population)}</p>
            <p><strong>Coordinates:</strong> ${Number(city.latitude).toFixed(4)}, ${Number(city.longitude).toFixed(4)}</p>
            ${city.founded_year ? `<p><strong>Founded:</strong> ${city.founded_year}</p>` : ''}
            ${city.timezone ? `<p><strong>Timezone:</strong> ${city.timezone}</p>` : ''}
        </div>
    `;
}

function addMarkersToMap(cities) {
    Object.values(markers).forEach(m => map.removeLayer(m));
    markers = {};

    cities.forEach(city => {
        const lat = parseFloat(city.latitude);
        const lng = parseFloat(city.longitude);
        if (isNaN(lat) || isNaN(lng)) return;

        const marker = L.circleMarker([lat, lng], {
            radius: 6,
            fillColor: '#007bff',
            color: '#0056b3',
            weight: 2,
            opacity: 1,
            fillOpacity: 0.8,
        }).addTo(map);

        // Don't use bindPopup — handle click manually so proximity mode can intercept
        marker.on('click', () => {
            if (proximityMode) {
                runProximitySearch(city);
            } else {
                L.popup()
                    .setLatLng([lat, lng])
                    .setContent(createPopupContent(city))
                    .openOn(map);
            }
        });

        markers[city.id] = marker;
    });
}

// ── Search ───────────────────────────────────────────────────────────────────
function setupSearchListener() {
    document.getElementById('searchInput').addEventListener('input', function (e) {
        const query = e.target.value.toLowerCase();
        const resultsDiv = document.getElementById('results');

        if (!query) {
            resultsDiv.innerHTML = '';
            addMarkersToMap(citiesData);
            return;
        }

        const filtered = citiesData.filter(c =>
            c.name.toLowerCase().includes(query) || c.country.toLowerCase().includes(query)
        );

        Object.values(markers).forEach(m => map.removeLayer(m));
        markers = {};

        if (filtered.length === 0) {
            resultsDiv.innerHTML = '<p style="color:#999;font-size:12px;">No cities found</p>';
        } else {
            addMarkersToMap(filtered);
            resultsDiv.innerHTML = filtered.map(c => `
                <div class="result-item" onclick="goToCity(${c.id})">
                    <strong>${c.name}</strong>, ${c.country}
                </div>
            `).join('');
        }
    });
}

function goToCity(cityId) {
    const city = citiesData.find(c => c.id === cityId);
    if (city) {
        map.setView([city.latitude, city.longitude], 10);
        markers[cityId]?.openPopup();
    }
}

// ── Reset ────────────────────────────────────────────────────────────────────
function setupResetListener() {
    document.getElementById('resetBtn').addEventListener('click', () => {
        // Clear text search
        document.getElementById('searchInput').value = '';
        document.getElementById('results').innerHTML = '';

        // Clear proximity state
        proximityMode = null;
        document.getElementById('nearest-search-btn').classList.remove('btn-active');
        document.getElementById('radius-search-btn').classList.remove('btn-active');
        document.getElementById('radius-control').style.display = 'none';
        document.getElementById('proximity-status').textContent =
            'Choose a search, then click a city marker.';
        map.getContainer().style.cursor = '';

        clearProximityResults();

        // Restore all markers and return to Dublin view
        addMarkersToMap(citiesData);
        map.setView(DUBLIN, INITIAL_ZOOM, { animate: false });
    });
}

// ── Proximity button wiring ──────────────────────────────────────────────────
function setupProximitySearch() {
    proximityLayer = L.layerGroup().addTo(map);
    radiusLayer    = L.layerGroup().addTo(map);

    document.getElementById('nearest-search-btn')
        .addEventListener('click', () => setProximityMode('nearest'));
    document.getElementById('radius-search-btn')
        .addEventListener('click', () => setProximityMode('radius'));
}

// ── Init ─────────────────────────────────────────────────────────────────────
async function initMap() {
    map = L.map('map').setView(DUBLIN, INITIAL_ZOOM);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors',
        maxZoom: 19,
        minZoom: 2,
    }).addTo(map);

    // Set up proximity layer groups and buttons now that map exists
    setupProximitySearch();

    showLoading(true);
    try {
        const response = await fetch(API_URL);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);

        const data = await response.json();
        citiesData = data.results || data;

        document.getElementById('cityCount').textContent = citiesData.length;

        addMarkersToMap(citiesData);
        replaceHeatmap(cityHeatData(), 'default');
    } catch (err) {
        console.error('Error loading cities:', err);
        document.getElementById('proximity-status').textContent =
            'Failed to load city data. Check the console.';
    } finally {
        showLoading(false);
    }
}

document.addEventListener('DOMContentLoaded', () => {
    initMap();
    setupSearchListener();
    setupResetListener();
});
