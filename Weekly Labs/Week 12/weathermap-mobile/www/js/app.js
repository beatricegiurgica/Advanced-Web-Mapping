// Application Initialization
class WeatherMapApp {
    constructor() {
        this.initialized = false;
    }

    async init() {
        if (this.initialized) return;

        console.log('Initializing WeatherMap App...');

        mapManager.initialize();

        await this.loadCities();

        document.getElementById('locationBtn').addEventListener('click', () => {
            mapManager.getUserLocation();
        });

        network.updateStatus();

        this.initialized = true;
        console.log('App initialized successfully');
    }

    async loadCities() {
        showLoading();

        const url = CONFIG.API_BASE_URL + CONFIG.ENDPOINTS.CITIES;
        const cities = await network.fetchWithCache(
            url,
            CONFIG.CACHE.CITIES_KEY,
            CONFIG.CACHE.EXPIRY_MS
        );

        if (Array.isArray(cities) && cities.length > 0) {
            cities.forEach(city => {
                mapManager.addCityMarker(city);
            });
        } else if (Array.isArray(cities)) {
            alert('No cities found. Run the Week 8 populate_cities command.');
        } else {
            alert('Unable to load cities data. Check the Week 8 backend and preview proxy.');
        }

        hideLoading();
    }
}

function showLoading() {
    document.getElementById('loading').classList.remove('hidden');
}

function hideLoading() {
    document.getElementById('loading').classList.add('hidden');
}

const app = new WeatherMapApp();

document.addEventListener('deviceready', () => {
    console.log('Cordova device ready');
    app.init();
}, false);

if (!window.cordova) {
    console.log('Running in browser mode');
    window.addEventListener('load', () => {
        app.init();
    });
}
