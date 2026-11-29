# VARSHA — Visual Analytics & Response System for Hazard Assessment

> **DEMONSTRATION MODE — HARDCODED DATA — NOT LIVE OPERATIONAL INTELLIGENCE**

VARSHA is a unified, frontend-only hardcoded disaster-intelligence demonstration platform built by combining the UI, workflows, and geospatial concepts of **BHOOMI** (30m SRTM terrain intelligence) and **JATAYU AI** (multi-sensor disaster command & rescue routing).

## Features (12 Interactive Modules)
1. **Overview Dashboard** — KPIs, risk distribution, GloFAS preview, intelligence feed, and interactive Teesta map.
2. **Unified Command Map** — Layer toggles, basemap switcher, offline vector-grid fallback, legend, and marker details.
3. **BHOOMI Terrain Intelligence** — 4-scenario water-rise grid (`+0m`, `+6m`, `+18m`, custom `0–30m`), 2D geodesic transect, 9-sector local isolation inspector, and 5-zone regional table.
4. **Flood Analysis** — Pre/post simulated SAR comparison, flood polygons, severity filter, and stage-rise statistics.
5. **Settlement Isolation** — Road severance map, detour penalties, and travel-time disruption matrix.
6. **Emergency Priority Ranking** — Interactive weight sliders (`35/30/20/15` default), sorting, tier filters, and detail drawer.
7. **Rescue Routing & HLZ** — Simulated road, rail-road, and air-bridge routes plus candidate HLZ suitability table.
8. **GloFAS River Intelligence** — 15-day historical vs. forecast discharge hydrographs with 2/5/20-year thresholds.
9. **Night-Light Outage Intelligence** — Simulated VIIRS VNP46A2 pre/post radiance comparison and outage severity.
10. **Historical Satellite Surveillance** — 4-grid synchronized comparison across 2022–2026 demo scenes.
11. **Ground Reconnaissance** — Bundled SVG demonstration schematics with location and hazard metadata.
12. **SITREP Report Center** — Editable operational recommendations and browser-side PDF export (`jsPDF`).

## Quick Start

### One-Command Launch (Windows PowerShell)
```powershell
.\START_VARSHA.ps1
```

### Manual Commands
```bash
npm install
npm run dev
```
Build & verify:
```bash
npx tsc -b
npm run lint
npm run build
```
