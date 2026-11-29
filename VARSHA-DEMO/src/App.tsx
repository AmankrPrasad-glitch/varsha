import React, { useMemo, useState } from 'react';
import { AOIId, PageId, Settlement } from './types';
import { AOI_PRESETS, SETTLEMENTS } from './data/settlements';
import { HLZ_SITES, RESCUE_ROUTES, ROAD_CORRIDORS } from './data/routes';
import { GLOFAS_STATIONS } from './data/glofas';
import { NIGHTLIGHT_RECORDS } from './data/nightlight';
import { SATELLITE_SCENES } from './data/satellites';
import { RECON_ASSETS } from './data/reconnaissance';
import { DEFAULT_WEIGHTS, filterByAOI, PriorityWeights } from './utils/scoring';
import { generateSitrepPDF } from './utils/pdfExport';
import { Navbar } from './components/Navbar';
import { Sidebar } from './components/Sidebar';
import { SettlementDrawer } from './components/SettlementDrawer';
import { OverviewPage } from './pages/OverviewPage';
import { CommandMapPage } from './pages/CommandMapPage';
import { BhoomiTerrainPage } from './pages/BhoomiTerrainPage';
import { FloodAnalysisPage } from './pages/FloodAnalysisPage';
import { IsolationPage } from './pages/IsolationPage';
import { PriorityRankingPage } from './pages/PriorityRankingPage';
import { RescueHLZPage } from './pages/RescueHLZPage';
import { GloFASPage } from './pages/GloFASPage';
import { NightlightPage } from './pages/NightlightPage';
import { SatellitePage } from './pages/SatellitePage';
import { ReconnaissancePage } from './pages/ReconnaissancePage';
import { SitrepPage } from './pages/SitrepPage';
import { CheckCircle2, X } from 'lucide-react';

export const App: React.FC = () => {
  const [currentPage, setCurrentPage] = useState<PageId>('overview');
  const [aoiId, setAoiId] = useState<AOIId>('teesta_full');
  const [selectedSettlement, setSelectedSettlement] = useState<Settlement | null>(null);
  const [weights, setWeights] = useState<PriorityWeights>(DEFAULT_WEIGHTS);
  const [toast, setToast] = useState<string | null>(null);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const activeAOI = AOI_PRESETS.find((a) => a.id === aoiId) || AOI_PRESETS[0];

  const scopedSettlements = useMemo(() => filterByAOI(SETTLEMENTS, aoiId), [aoiId]);
  const scopedRoads = useMemo(() => filterByAOI(ROAD_CORRIDORS, aoiId), [aoiId]);
  const scopedHLZs = useMemo(() => filterByAOI(HLZ_SITES, aoiId), [aoiId]);
  const scopedGloFAS = useMemo(() => filterByAOI(GLOFAS_STATIONS, aoiId), [aoiId]);
  const scopedNightlight = useMemo(() => filterByAOI(NIGHTLIGHT_RECORDS, aoiId), [aoiId]);
  const scopedRecon = useMemo(() => filterByAOI(RECON_ASSETS, aoiId), [aoiId]);

  const scopedRoutes = useMemo(() => {
    const ids = new Set(scopedSettlements.map((s) => s.id));
    return RESCUE_ROUTES.filter((r) => ids.has(r.settlementId));
  }, [scopedSettlements]);

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 5000);
  };

  const handleQuickExportPDF = () => {
    const file = generateSitrepPDF({
      aoi: activeAOI,
      settlements: scopedSettlements,
      roads: scopedRoads,
      hlzs: scopedHLZs,
      glofasStations: scopedGloFAS,
      weights,
      scenarioRiseM: 6,
      submergedSqKm: 125.3,
      recommendations: [
        'Prioritize rotorcraft air-bridge sorties to Singtam, Teesta Bazar, and Chungthang.',
        'Maintain NH-10 Sevoke–Singtam closure; use Lava–Algarah–Kalimpong Ridge bypass.',
        'Pre-position flood response units at Jalpaiguri Plains ahead of GloFAS D+3 peak.',
      ],
    });
    showToast(`Downloaded ${file} (Demo SITREP PDF)`);
  };

  return (
    <div className="flex h-screen w-screen flex-col overflow-hidden bg-[#060B16] text-slate-100">
      <Navbar
        activeAOI={activeAOI}
        aoiPresets={AOI_PRESETS}
        onChangeAOI={(id) => {
          setAoiId(id);
          setSelectedSettlement(null);
        }}
        settlements={SETTLEMENTS}
        onSelectSettlement={(s) => setSelectedSettlement(s)}
        onExportQuickPDF={handleQuickExportPDF}
        onToggleMobileMenu={() => setMobileMenuOpen((v) => !v)}
      />

      <div className="flex flex-1 overflow-hidden">
        <Sidebar
          currentPage={currentPage}
          onNavigate={setCurrentPage}
          mobileOpen={mobileMenuOpen}
          onCloseMobile={() => setMobileMenuOpen(false)}
        />

        <main className="flex-1 overflow-y-auto bg-[#060B16]">
          {currentPage === 'overview' && (
            <OverviewPage
              activeAOI={activeAOI}
              settlements={scopedSettlements}
              roads={scopedRoads}
              glofasStations={scopedGloFAS}
              onSelectSettlement={setSelectedSettlement}
              onNavigate={setCurrentPage}
            />
          )}
          {currentPage === 'command-map' && (
            <CommandMapPage
              activeAOI={activeAOI}
              settlements={scopedSettlements}
              roads={scopedRoads}
              hlzs={scopedHLZs}
              onSelectSettlement={setSelectedSettlement}
            />
          )}
          {currentPage === 'bhoomi-terrain' && (
            <BhoomiTerrainPage
              activeAOI={activeAOI}
              settlements={scopedSettlements}
              onSelectSettlement={setSelectedSettlement}
            />
          )}
          {currentPage === 'flood-analysis' && (
            <FloodAnalysisPage
              activeAOI={activeAOI}
              settlements={scopedSettlements}
              onSelectSettlement={setSelectedSettlement}
            />
          )}
          {currentPage === 'isolation' && (
            <IsolationPage
              activeAOI={activeAOI}
              settlements={scopedSettlements}
              roads={scopedRoads}
              onSelectSettlement={setSelectedSettlement}
            />
          )}
          {currentPage === 'priority' && (
            <PriorityRankingPage
              settlements={scopedSettlements}
              weights={weights}
              onChangeWeights={setWeights}
              onSelectSettlement={setSelectedSettlement}
            />
          )}
          {currentPage === 'rescue-hlz' && (
            <RescueHLZPage
              activeAOI={activeAOI}
              routes={scopedRoutes}
              hlzs={scopedHLZs}
            />
          )}
          {currentPage === 'glofas' && <GloFASPage stations={scopedGloFAS} />}
          {currentPage === 'nightlight' && (
            <NightlightPage activeAOI={activeAOI} records={scopedNightlight} />
          )}
          {currentPage === 'satellite' && (
            <SatellitePage activeAOI={activeAOI} scenes={SATELLITE_SCENES} />
          )}
          {currentPage === 'reconnaissance' && <ReconnaissancePage assets={scopedRecon} />}
          {currentPage === 'sitrep' && (
            <SitrepPage
              activeAOI={activeAOI}
              settlements={scopedSettlements}
              roads={scopedRoads}
              hlzs={scopedHLZs}
              glofasStations={scopedGloFAS}
              weights={weights}
            />
          )}
        </main>
      </div>

      <SettlementDrawer
        settlement={selectedSettlement}
        onClose={() => setSelectedSettlement(null)}
        onJumpToModule={(page) => {
          setSelectedSettlement(null);
          setCurrentPage(page);
        }}
      />

      {toast && (
        <div className="fixed bottom-4 right-4 z-50 flex items-center gap-2 rounded-lg border border-emerald-500/50 bg-[#0B1222] px-4 py-2.5 text-xs text-emerald-300 shadow-2xl">
          <CheckCircle2 className="h-4 w-4 text-emerald-400" />
          <span>{toast}</span>
          <button type="button" onClick={() => setToast(null)} className="ml-2 text-slate-400 hover:text-white">
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}
    </div>
  );
};

export default App;
