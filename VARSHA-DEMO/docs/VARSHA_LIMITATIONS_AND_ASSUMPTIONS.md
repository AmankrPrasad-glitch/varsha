# VARSHA-DEMO — Limitations & Assumptions

> **DEMONSTRATION MODE — HARDCODED DATA — NOT LIVE OPERATIONAL INTELLIGENCE**

---

## 1. Strict Scope Limitations

1. **Hardcoded Demonstration Data Only:** All settlements, flood polygons, road severance statuses, rescue routes, GloFAS hydrographs, VIIRS radiance drops, satellite scenes, and ground schematics are static TypeScript datasets in `src/data/`. They do **not** reflect live river, weather, or satellite conditions.
2. **No Backend, Database, or Authentication:** There is no FastAPI server, SQLite database, persistent user session, or role-based access control. Edits made during a session (e.g., priority weight sliders, custom SITREP recommendations) exist in React memory only and reset on page reload.
3. **Terrain Water-Rise Is Elevation-Only:** The BHOOMI water-rise sensitivity scenarios (`+0m`, `+6m`, `+18m`, `0–30m`) compare settlement thalweg margins against a uniform stage rise. They are **not** 2D hydrodynamic flood-wave simulations.
4. **Simulated Rescue Routes & HLZs:** Route distances, travel times, and HLZ suitability scores are precomputed demonstration values and must not be used for actual flight or convoy dispatch.
5. **Bundled SVG Ground Schematics:** Ground Reconnaissance cards use bundled SVG illustrations (`ReconArtwork.tsx`) rather than live field photography.

---

## 2. Technical & Environment Assumptions

1. **External Basemap Tiles:** Leaflet maps attempt to load CartoDB/ArcGIS/OpenTopoMap tiles over HTTPS; when offline or blocked, `VarshaMap.tsx` automatically switches to `OfflineGridFallbackLayer` after 4 tile errors.
2. **Browser Compatibility:** Tested in modern Chromium (headless Google Chrome) with ES2023 support and client-side Blob/PDF download enabled.
3. **Bundle Size:** Production build produces a single main JS chunk (`>500 kB`) containing `jspdf`, `recharts`, and `leaflet`; acceptable for local/LAN demonstration, though code-splitting is recommended for public web hosting.
