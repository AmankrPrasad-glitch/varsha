# VARSHA — 10–15 Minute Live Demonstration Script & Presentation Outline

> **DEMONSTRATION MODE — HARDCODED DATA — NOT LIVE OPERATIONAL INTELLIGENCE**

---

## Part A: 12-Minute Guided Demonstration Script

### 0:00 – 1:00 | Opening & Module 1: Overview Dashboard
- **Open:** Launch `.\START_VARSHA.ps1` -> `http://localhost:5173/` (lands on **Overview Dashboard**).
- **Click:** Point to the amber **DEMONSTRATION MODE** banner and hover over the **Teesta Corridor Situation Map**; click **Teesta Bazar** marker to preview the `SettlementDrawer`, then close it.
- **Explain:** VARSHA unifies 30m terrain intelligence (BHOOMI) and multi-sensor disaster command (JATAYU AI) into a single dark-navy command interface. Highlight the 11 monitored settlements, 6 isolated settlements, and 2 severed corridors.
- **Capability:** Unified KPI aggregation, synchronized AOI scoping, and interactive spatial drill-down.
- **Transition:** Click **Full Command Map →** (or **Unified Command Map** in the sidebar).

### 1:00 – 2:15 | Module 2: Unified Command Map
- **Open:** **Unified Command Map**.
- **Click:** Toggle basemap between `dark` and `satellite`; toggle `Isolated Settlements Only` on and off; click an **HLZ** marker and a **Severed Road** polyline.
- **Explain:** Operators can layer flood polygons, river channels, road/bridge status, settlements, and candidate helipads on one tactical canvas.
- **Capability:** Multi-layer Leaflet GIS overlay management with automatic offline grid fallback.
- **Transition:** Click **BHOOMI Terrain Intel** in the sidebar.

### 2:15 – 4:00 | Module 3: BHOOMI Terrain Intelligence
- **Open:** **BHOOMI Terrain Intel**.
- **Click:** Drag the **Custom Water Rise** slider from `+10m` to `+18m` and `+24m`; switch the **2D Geodesic Elevation Transect** dropdown from `Sevoke Gorge` to `Jalpaiguri Braided Floodplain`; switch the **9-Sector Local Isolation** dropdown between `Singtam` and `Jalpaiguri`.
- **Explain:** Demonstrates why flat floodplains (`Jalpaiguri`, `1.4°` slope) submerge early while steep gorges (`Singtam`, `Sevoke`) suffer slope cutoffs, and why `Kalimpong Ridge` (`+1,033m`) and `Gangtok` (`+1,158m`) are `TERRAIN_SAFE` refuge hubs.
- **Capability:** 4-scenario water-rise sensitivity, geodesic cross-sections, and 9-sector local isolation sequencing.
- **Transition:** Click **Flood Analysis** in the sidebar.

### 4:00 – 5:15 | Module 4: Flood Analysis
- **Open:** **Flood Analysis**.
- **Click:** Switch tabs: `Pre-Event Baseline` → `Post-Event SAR Extent` → `Stage-Rise Scenario`, and move the stage-rise slider.
- **Explain:** Compares pre-event dry channels against `125.3 km²` of simulated Sentinel-1 C-SAR flood extent, while excluding `342.6 km²` of mountain radar shadow.
- **Capability:** Multi-criteria flood extent visualization with confidence indicators (`91%`).
- **Transition:** Click **Settlement Isolation** in the sidebar.

### 5:15 – 6:15 | Module 5: Settlement Isolation
- **Open:** **Settlement Isolation**.
- **Click:** Click the `ISOLATED` status filter button; click **Singtam** in the Access & Detour Matrix to open its drawer, then close.
- **Explain:** Shows `6` isolated settlements and severed NH-10 / North Sikkim corridors with `+42.5 km` to `+75.0 km` detour penalties.
- **Capability:** Road-network disruption and travel-time impact visualization.
- **Transition:** Click **Emergency Priority** in the sidebar.

### 6:15 – 7:30 | Module 6: Emergency Priority Ranking
- **Open:** **Emergency Priority**.
- **Click:** Adjust the **Road Isolation Weight** and **Population Exposure Weight** sliders, filter by `CRITICAL`, then click **Reset Weights (35/30/20/15)**.
- **Explain:** Demonstrates transparent, deterministic multi-criteria triage where **Teesta Bazar**, **Singtam**, **Chungthang**, and **Rangpo** lead priority response.
- **Capability:** Real-time client-side weighted scoring and explainable triage ranking.
- **Transition:** Click **Rescue Routing & HLZ** in the sidebar.

### 7:30 – 8:45 | Module 7: Rescue Routing & HLZ
- **Open:** **Rescue Routing & HLZ**.
- **Click:** Filter by `AIR_HLZ`, click the **Singtam** route card, and inspect the HLZ suitability table (`Gangtok 95/100`, `Kalimpong 94/100`).
- **Explain:** When surface highways are severed, VARSHA surfaces simulated rotorcraft air-bridges and rail-to-truck shuttles.
- **Capability:** Multi-modal rescue corridor visualization and HLZ suitability ranking.
- **Transition:** Click **GloFAS River Intel** in the sidebar.

### 8:45 – 9:45 | Module 8: GloFAS River Intelligence
- **Open:** **GloFAS River Intel**.
- **Click:** Switch the station dropdown between `Teesta Bazar`, `Singtam`, and `Jalpaiguri`.
- **Explain:** Shows 5 days of historical discharge (`D-4` to `Today`) vs. 10-day ensemble forecast (`D+1` to `D+10`) crossing the `2-Year` and `5-Year` warning thresholds (`3,420 m³/s` peak at Teesta Bazar).
- **Capability:** Hydrograph threshold visualization with ensemble uncertainty bands.
- **Transition:** Click **Night-Light Outage** in the sidebar.

### 9:45 – 10:45 | Module 9: Night-Light Outage Intelligence
- **Open:** **Night-Light Outage**.
- **Click:** Toggle between `Pre-Event Baseline` and `Post-Event Outage Anomaly`.
- **Explain:** Highlights `78%–84%` simulated VIIRS radiance drops in gorge towns, while explicitly flagging `Mangan` and `Chungthang` as `PARTIAL_CLOUD` (`28%`) to prevent false outage claims.
- **Capability:** Pre/post radiance comparison with cloud-quality transparency.
- **Transition:** Click **Historical Satellite** in the sidebar.

### 10:45 – 11:30 | Module 10: Historical Satellite Surveillance
- **Open:** **Historical Satellite**.
- **Click:** Filter by year (`2023`) or change Viewport #1's scene dropdown.
- **Explain:** Provides synchronized 4-viewport comparison across 2022–2026 optical, SAR, and VIIRS passes.
- **Capability:** Multi-temporal orbital archive comparison UI.
- **Transition:** Click **Ground Reconnaissance** in the sidebar.

### 11:30 – 12:15 | Module 11: Ground Reconnaissance
- **Open:** **Ground Reconnaissance**.
- **Click:** Filter by `BRIDGE_SEVERANCE`, click **Teesta Bazar — Severed Crossing Approach** to open the modal, then close.
- **Explain:** Displays bundled SVG demonstration schematics with elevation and hazard-distance metadata.
- **Capability:** Contextual ground-sector visual inspection.
- **Transition:** Click **SITREP Report Center** in the sidebar.

### 12:15 – 13:30 | Module 12: SITREP Report Center
- **Open:** **SITREP Report Center**.
- **Click:** Select `Severe GLOF / Extreme (+18m)` in Report Parameters, add a custom recommendation, and click **Download SITREP PDF**.
- **Explain:** Compiles the active AOI, weights, priority triage, road isolation, GloFAS peak, and HLZs into a downloadable PDF (`VARSHA_SITREP_TEESTA_FULL_DEMO.pdf`) directly in the browser.
- **Capability:** Zero-backend, instant command briefing export.

---

## Part B: Presentation Slide Outline

1. **Problem Statement:** Trans-Himalayan flash floods (such as the Teesta corridor) sever single-arterial highways (`NH-10`), isolate mountain communities, and overwhelm fragmented tools that separate terrain, hydrology, and routing.
2. **Proposed Solution (VARSHA):** A unified Visual Analytics & Response System for Hazard Assessment combining high-resolution terrain intelligence (BHOOMI) with multi-sensor disaster command (JATAYU AI).
3. **System Architecture:** React 19 + TypeScript + Vite SPA, centralized deterministic datasets (`src/data/`), Leaflet with offline grid fallback, Recharts, and client-side `jsPDF` reporting.
4. **12 Integrated Modules:** Overview, Command Map, BHOOMI Terrain, Flood Analysis, Settlement Isolation, Priority Ranking, Rescue & HLZ, GloFAS, VIIRS Night-Light, Historical Satellite, Ground Recon, and SITREP PDF Center.
5. **Technical Implementation:** Zero `Math.random()`, strict TypeScript (`tsc -b`), `oxlint`, responsive desktop/tablet/mobile layout.
6. **Demonstration Scenario:** Teesta Corridor `+6m` to `+18m` surge impacting 11 settlements, severing NH-10, and triggering Kalimpong/Gangtok HLZ air-bridges.
7. **Expected Operational Value:** Faster situational awareness, transparent multi-criteria triage, and instant PDF briefing generation.
8. **Current Limitations:** Frontend-only hardcoded demonstration datasets; no live satellite/API ingestion, database persistence, or hydrodynamic wave modeling.
9. **Future Scope (Planned, Not Yet Implemented):** Connect to hardened BHOOMI 30m raster microservice and JATAYU AI backend with authenticated REST APIs, live Planetary Computer STAC/Open-Meteo feeds, and background job queues.
