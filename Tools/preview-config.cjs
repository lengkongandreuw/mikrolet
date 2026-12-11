// Single source of truth for the MIKROLET local preview address.
// Keep this port fixed; other local projects use 3000, 3100, 4100 and 4200.
const PORT = 3300;
const HOST = '127.0.0.1';
module.exports = { PORT, HOST, URL: `http://${HOST}:${PORT}` };
