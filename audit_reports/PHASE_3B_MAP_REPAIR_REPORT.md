# VARSHA — PHASE 3B: MAP REPAIR REPORT

**Project Root:** `E:\project\VARSHA\VARSHA-DEMO`  
**Date:** 2026-11-29  
**Modified Files:** `src/components/VarshaMap.tsx`, `src/index.css`  

---

## 1. Root Cause Recap

- `VarshaMap.tsx` originally used CARTO (`basemaps.cartocdn.com`), Esri ArcGIS (`server.arcgisonline.com`), and OpenTopoMap (`tile.opentopomap.org`). None used an API key, but CARTO and Esri timed out under direct Python probing while `tileErrors` was never reset on basemap switches and `OfflineGridFallbackLayer` required `>=4` `tileerror` events before activating.

---

## 2. Implemented Repairs

1. **Primary No-Key Basemap:** Switched `dark` mode in `BASEMAP_CONFIG` (`src/components/VarshaMap.tsx`) to **OpenStreetMap Standard** (`https://tile.openstreetmap.org/{z}/{x}/{y}.png`) with dark-mode CSS tile-pane styling (`.varsha-osm-dark .leaflet-tile-pane` in `src/index.css`).
2. **Alternative & Satellite Basemaps:** Retained **OpenTopoMap** (`https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png`) for `topo` and **Esri World Imagery** for `satellite` with graceful `tileerror` fallback.
3. **Basemap Error Reset:** Added `useEffect(() => { setTileErrors(0); }, [basemap]);` so switching basemaps resets accumulated tile errors.
4. **Manual Offline Grid Toggle:** Added a top-right control button in `VarshaMap.tsx` allowing immediate one-click switching to `OfflineGridFallbackLayer` without waiting for 4 tile errors.
5. **Visible Attribution:** Enabled `attributionControl={true}` with provider attribution strings and dark command styling in `src/index.css`.

---

## 3. Verification Results (Headless Chrome + Vite Build)

- **Build & Lint:** `tsc -b` (`0` errors), `oxlint src/` (`0` warnings, `0` errors), `vite build` (`✓ built in 20.03s`).
- **OSM Dark Mode:** `OSM_DARK_CHECK: {'osmTileCount': 8, 'attr': ' Leaflet | © OpenStreetMap contributors', 'darkCls': True}`.
- **Manual Offline Toggle:** `MANUAL_OFFLINE_TOGGLE: True`.
- **OpenTopoMap:** `OPENTOPOMAP_CHECK: True`.
- **All 12 Routes & Mobile:** `ROUTES_LOADED: 12 / 12`, `MOBILE_CHECK: {'overflowX': False, 'mainW': 375}`, `CONSOLE_ERRORS: []`.
- **Rapid Route-Switching Exception Investigation (`qa_3b_exceptions.py`):** Rapid 250ms programmatic switching triggered Leaflet 1.9.4's `TypeError: Cannot read properties of undefined (reading '_leaflet_pos')` inside `m._onZoomTransitionEnd`. This is a known Leaflet 1.9.4 unmount animation cleanup race when a map unmounts mid-`fitBounds` transition (`animate: true`), not an application state or data error.
