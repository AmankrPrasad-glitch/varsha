# VARSHA — Frontend Technical Architecture

> **DEMONSTRATION MODE — HARDCODED DATA — NOT LIVE OPERATIONAL INTELLIGENCE**

---

## 1. Architectural Overview

**VARSHA-DEMO** is a **100% client-side, static-data React 19 + TypeScript single-page application** (`E:\project\VARSHA\VARSHA-DEMO`). It synthesizes the visual design and domain workflows of **BHOOMI** (terrain intelligence) and **JATAYU AI** (disaster command & multi-modal rescue) without any Python backend, REST API server, database, or live sensor ingestion.

```
┌──────────────────────────────────────────────────────────────────────┐
│                   Centralized Hardcoded Data Layer                   │
│  src/data/{settlements,terrain,flood,routes,glofas,nightlight,       │
│            satellites,reconnaissance}.ts                             │
└───────────────────────────────┬──────────────────────────────────────┘
                                │ (Deterministic filtering & scoring)
                                ▼
┌──────────────────────────────────────────────────────────────────────┐
│                   React 19 Application State (App.tsx)               │
│  - Active AOI (teesta_full | upper | middle | lower)                 │
│  - Priority Weights (35 / 30 / 20 / 15)                              │
│  - Selected Settlement (SettlementDrawer)                            │
└──────┬─────────────────────────┬──────────────────────────┬──────────┘
       │                         │                          │
       ▼                         ▼                          ▼
┌──────────────┐        ┌─────────────────┐       ┌────────────────────┐
│ 12 Modules   │        │ VarshaMap.tsx   │       │ pdfExport.ts       │
│ (src/pages/) │        │ Leaflet +       │       │ jsPDF + autoTable  │
│ + Recharts   │        │ OfflineGrid     │       │ Browser PDF Export │
└──────────────┘        └─────────────────┘       └────────────────────┘
```

---

## 2. Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| **UI Framework** | React `^19.1.0`, TypeScript `~5.8.3` | Component state, strict typing (`tsc -b`) |
| **Build & Lint** | Vite `^6.3.5`, `@tailwindcss/vite ^4.1.0`, `oxlint ^0.16.0` | Fast bundling and static analysis |
| **Geospatial Maps** | `leaflet ^1.9.4`, `react-leaflet ^5.0.0` | Interactive corridor maps, polygons, polylines, markers |
| **Charts** | `recharts ^2.15.3` | Hydrographs, transects, risk/slope/nightlight bar charts |
| **Icons** | `lucide-react ^0.511.0` | Command-center iconography |
| **PDF Generation** | `jspdf ^2.5.2`, `jspdf-autotable ^3.8.4` | Client-side multi-section SITREP PDF download |

---

## 3. Key Design Patterns

1. **Single Source of Truth (`src/data/`):** All 12 modules import from the same 8 TypeScript modules. Settlement IDs (`singtam`, `rangpo`, `teesta_bazar`, `jalpaiguri`, etc.), coordinates, elevations, and scores are shared across Overview, Command Map, BHOOMI, Priority Ranking, Rescue/HLZ, Night-Light, and SITREP PDF.
2. **Deterministic Scoring (`src/utils/scoring.ts`):** `computeWeightedPriority()` combines `isolationScore`, `floodRiskScore`, `nightlightDropPct`, and log-scaled population using operator-controlled weights. Zero `Math.random()` calls exist.
3. **Offline Map Resilience (`src/components/VarshaMap.tsx`):** External CartoDB/ArcGIS/OpenTopoMap basemaps are wrapped with `tileerror` tracking; if `>= 4` tile errors occur (e.g., offline demo), `OfflineGridFallbackLayer` renders an HTML5 Canvas coordinate grid automatically.
4. **Responsive Command Layout:** Desktop (`≥768px`) renders a persistent `w-60` sidebar (`Sidebar.tsx`); mobile (`<768px`) collapses navigation into a slide-over drawer triggered from `Navbar.tsx`.
