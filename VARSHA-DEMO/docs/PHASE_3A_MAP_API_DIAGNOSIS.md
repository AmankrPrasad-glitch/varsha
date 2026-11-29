# VARSHA — PHASE 3A: MAP API-KEY & TILE PROVIDER DIAGNOSIS

**Project Root:** `E:\project\VARSHA\VARSHA-DEMO`  
**Inspected Component:** `src/components/VarshaMap.tsx` (and callers `CommandMapPage.tsx`, `SatellitePage.tsx`)  
**Task Type:** Read-Only Diagnosis (No Code Modified)  

---

## 1. Exact Tile Providers Configured

In `src/components/VarshaMap.tsx:86-90`, `BASEMAP_URLS` defines three external Leaflet tile providers:

1. **`dark` (Default):** `https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png` (**CARTO**)
2. **`satellite`:** `https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}` (**Esri ArcGIS World Imagery**)
3. **`topo`:** `https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png` (**OpenTopoMap**)

No Mapbox, MapTiler, Stadia Maps, or Google Maps URLs exist anywhere in `VARSHA-DEMO`, and no `.env*` files or API keys exist in the project.

---

## 2. Diagnostic Answers (Evidence-Based)

1. **Which provider is configured?** CARTO (`basemaps.cartocdn.com`), Esri ArcGIS (`server.arcgisonline.com`), and OpenTopoMap (`tile.opentopomap.org`) — **not** Mapbox, MapTiler, or Google Maps.
2. **Does the current implementation actually require an API key?** **No.** None of the three configured URLs require an API key.
3. **Is an API key missing, invalid, or restricted?** **No API key is used.** However, live probing showed:
   - In headless Chrome (`diag_tiles.py`), `basemaps.cartocdn.com` returned `HTTP 200 image/png` (`OFFLINE_BADGE_VISIBLE: False`, with 8 normal `net::ERR_ABORTED` cancellations during initial `fitBounds`).
   - In Python `urllib` (`task-436`), `basemaps.cartocdn.com` and `server.arcgisonline.com` **timed out**, whereas `tile.opentopomap.org` and `tile.openstreetmap.org` returned **`HTTP 200 image/png`** immediately (`52,804` and `31,352` bytes).
   - **Root Cause of User-Observed Map Errors:** On networks/ISPs/proxies that rate-limit, block, or return an error/placeholder tile for CARTO (`basemaps.cartocdn.com`) or Esri (`arcgisonline.com`), or if a provider serves an HTTP `200` placeholder image instead of a 4xx/5xx error, Leaflet's `tileerror` event either fails inconsistently or does not trigger `OfflineGridFallbackLayer` (which requires `tileErrors >= 4`). Additionally, `VarshaMap.tsx` does not reset `tileErrors` when switching `basemap`.
4. **Is the offline fallback broken or simply not activated?** `OfflineGridFallbackLayer` is **implemented and functional**, but **not activated** (`OFFLINE_BADGE_VISIBLE: False`) unless `tileErrors >= 4` is reached via `tileerror` events. If tiles return HTTP `200` (even a provider notice/watermark image) or `<4` tiles fail, the fallback remains inactive.
5. **Can we use a no-key basemap provider without sacrificing offline fallback?** **Yes.** OpenStreetMap (`https://tile.openstreetmap.org/{z}/{x}/{y}.png`) and OpenTopoMap (`https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png`) both returned `HTTP 200 image/png` with zero API key.

---

## 3. Recommended Map Solution (For Phase 3B)

1. **Primary No-Key Dark Basemap:** Use **OpenStreetMap Standard** (`https://tile.openstreetmap.org/{z}/{x}/{y}.png`) with a dark-mode CSS filter on the tile pane (or keep CARTO with automatic fallback to OSM on error) so zero API key is ever required and ISP/CARTO timeouts are eliminated.
2. **Reset `tileErrors` on `basemap` Change** in `VarshaMap.tsx` and add a manual **"Offline Grid" toggle** alongside `dark` / `satellite` / `topo` so presenters can force `OfflineGridFallbackLayer` in one click during air-gapped demos.
3. **Optional Self-Hosted / Local MBTiles:** In Phase 3B+, serve cached Teesta Corridor tiles from the FastAPI backend (`/api/v1/tiles/{z}/{x}/{y}.png`) for guaranteed offline operation.
