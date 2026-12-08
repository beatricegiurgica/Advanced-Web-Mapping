// EverydayRadius — Cordova app configuration
// Update API_BASE_URL after Azure deployment to point at the live backend.
const CONFIG = {
    // Change this to your Azure deployment URL once deployed:
    API_BASE_URL: 'https://everydayradius-app.azurewebsites.net',
    // Fallback for local testing (run Django on your machine, then use your LAN IP):
    // API_BASE_URL: 'http://192.168.1.X:80',
    APP_VERSION: '2.0.0',
    DEFAULT_LAT: 53.3441,
    DEFAULT_LON: -6.2675,
    DEFAULT_ZOOM: 13,
};
