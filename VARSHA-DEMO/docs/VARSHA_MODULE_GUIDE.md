# VARSHA — 12-Module Functional & Operator Guide

> **DEMONSTRATION MODE — HARDCODED DATA — NOT LIVE OPERATIONAL INTELLIGENCE**

---

## Global Chrome & Navigation
- **Top Command Header (`Navbar.tsx`):** Displays the VARSHA brand, the persistent **DEMONSTRATION MODE** banner, global settlement search (opens `SettlementDrawer`), AOI preset selector (`Full Teesta Corridor`, `Upper Teesta`, `Middle Gorge`, `Lower Plains`), and a quick **Export SITREP PDF** button.
- **Left Sidebar (`Sidebar.tsx`):** Organizes all 12 modules into 5 operational groups. Collapses into a slide-over drawer on mobile (`< 768px`).
- **Settlement Detail Drawer (`SettlementDrawer.tsx`):** Opens from any settlement marker, search match, or priority row; shows elevation, slope, flood depth, detour penalty, VIIRS drop, nearest medical facility, nearest HLZ, and quick-jump buttons.

---

## Module Reference

| # | Module (`PageId`) | Purpose | Key Interactive Controls | Data Source (`src/data/`) |
|---|---|---|---|---|
| 1 | **Overview Dashboard** (`overview`) | Executive situational awareness | KPI cards, interactive Teesta map, Top-5 priority list, Risk Tier bar chart, GloFAS preview, activity log | `settlements.ts`, `flood.ts`, `routes.ts`, `glofas.ts` |
| 2 | **Unified Command Map** (`command-map`) | Multi-layer geospatial situational picture | Basemap switcher (`dark`/`satellite`/`topo`), 5 layer toggles, `Isolated Settlements Only` filter, legend, marker popups | `settlements.ts`, `flood.ts`, `routes.ts` |
| 3 | **BHOOMI Terrain Intel** (`bhoomi-terrain`) | 30m bare-earth terrain & surge sensitivity | 4-screen grid (`+0m`, `+6m`, `+18m`, custom `0–30m` slider), 2D geodesic transect selector, 9-sector inspector (`Singtam`/`Jalpaiguri`), 5-zone table | `terrain.ts`, `flood.ts`, `settlements.ts` |
| 4 | **Flood Analysis** (`flood-analysis`) | Simulated SAR & stage-rise flood extent | `Pre-Event` / `Post-Event` / `Stage-Rise Scenario` tabs, severity filter (`ALL`/`SEVERE`/`HIGH`), `0–30m` scenario slider, area bar chart | `flood.ts`, `settlements.ts` |
| 5 | **Settlement Isolation** (`isolation`) | Road severance & detour disruption | Status filter (`ALL`/`ISOLATED`/`RESTRICTED`/`ACCESSIBLE`), corridor cards, clickable access matrix | `routes.ts`, `settlements.ts` |
| 6 | **Emergency Priority** (`priority`) | Multi-criteria settlement triage | 4 weight sliders (default `35/30/20/15`), `Reset Weights`, tier filter, column sorting, row click -> drawer | `settlements.ts`, `scoring.ts` |
| 7 | **Rescue Routing & HLZ** (`rescue-hlz`) | Simulated multi-modal routes & air pads | Mode filter (`ALL`/`AIR_HLZ`/`ROAD`/`RAIL_ROAD`), clickable route cards & map polylines, HLZ suitability table | `routes.ts` |
| 8 | **GloFAS River Intel** (`glofas`) | 15-day hydrological discharge forecast | Station selector (`Teesta Bazar`, `Singtam`, `Jalpaiguri`), `D-4..Today` vs `D+1..D+10` chart with 2/5/20-year threshold lines | `glofas.ts` |
| 9 | **Night-Light Outage** (`nightlight`) | Simulated VIIRS DNB radiance drop | `Pre-Event Baseline` vs `Post-Event Outage Anomaly` map toggle, Pre/Post bar chart, quality-flag table | `nightlight.ts` |
| 10 | **Historical Satellite** (`satellite`) | 4-grid multi-temporal scene comparison | Year filter (`2022–2026`), 4 independent viewport scene selectors, footprint polygons, scene catalog cards | `satellites.ts` |
| 11 | **Ground Reconnaissance** (`reconnaissance`) | Sector schematic gallery | Category filter (`BRIDGE_SEVERANCE`, `GORGE_LANDSLIDE`, `FLOODPLAIN_INUNDATION`, `HLZ_PLATFORM`), modal lightbox | `reconnaissance.ts`, `ReconArtwork.tsx` |
| 12 | **SITREP Report Center** (`sitrep`) | Browser-side PDF situation report | Scenario selector, priority preview chart, editable operational recommendations list, **Download SITREP PDF** | All datasets + `pdfExport.ts` |
