import React from 'react';
import { Settlement } from '../types';
import { computeWeightedPriority, DEFAULT_WEIGHTS, getTierBadgeClass } from '../utils/scoring';
import {
  AlertTriangle,
  Hospital,
  MapPin,
  Mountain,
  Plane,
  Route,
  Users,
  Waves,
  X,
  ZapOff,
} from 'lucide-react';

interface SettlementDrawerProps {
  settlement: Settlement | null;
  onClose: () => void;
  onJumpToModule?: (page: 'bhoomi-terrain' | 'rescue-hlz' | 'isolation') => void;
}

export const SettlementDrawer: React.FC<SettlementDrawerProps> = ({
  settlement,
  onClose,
  onJumpToModule,
}) => {
  if (!settlement) return null;
  const score = computeWeightedPriority(settlement, DEFAULT_WEIGHTS);

  return (
    <div className="fixed inset-y-0 right-0 z-50 flex w-full max-w-md flex-col border-l border-slate-700/80 bg-[#080E1C] shadow-2xl">
      <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-base font-bold text-white">{settlement.name}</h2>
            <span className={`rounded border px-2 py-0.5 text-[10px] font-mono font-bold ${getTierBadgeClass(settlement.priorityTier)}`}>
              {settlement.priorityTier}
            </span>
          </div>
          <p className="text-xs text-slate-400">{settlement.district} — {settlement.role}</p>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="rounded-lg border border-slate-700 p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto p-5 text-xs">
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-[10px] font-mono text-amber-300">
          DEMO DATA — Consistent hardcoded profile across all VARSHA modules
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div className="rounded-lg border border-slate-800 bg-[#0D1528] p-3">
            <div className="flex items-center gap-1.5 text-slate-400">
              <Users className="h-3.5 w-3.5 text-cyan-400" /> Population
            </div>
            <div className="mt-1 font-mono text-base font-bold text-white">
              {settlement.population.toLocaleString()}
            </div>
          </div>
          <div className="rounded-lg border border-slate-800 bg-[#0D1528] p-3">
            <div className="flex items-center gap-1.5 text-slate-400">
              <AlertTriangle className="h-3.5 w-3.5 text-red-400" /> Priority Score
            </div>
            <div className="mt-1 font-mono text-base font-bold text-white">
              {score} <span className="text-xs text-slate-400">/ 100</span>
            </div>
          </div>
          <div className="rounded-lg border border-slate-800 bg-[#0D1528] p-3">
            <div className="flex items-center gap-1.5 text-slate-400">
              <Mountain className="h-3.5 w-3.5 text-blue-400" /> Elevation / Slope
            </div>
            <div className="mt-1 font-mono text-sm font-bold text-white">
              {settlement.elevationM}m • {settlement.slopeDeg}°
            </div>
            <div className="text-[10px] text-slate-400">+{settlement.heightAboveThalwegM}m vs thalweg</div>
          </div>
          <div className="rounded-lg border border-slate-800 bg-[#0D1528] p-3">
            <div className="flex items-center gap-1.5 text-slate-400">
              <Waves className="h-3.5 w-3.5 text-cyan-400" /> Sim. Flood Depth
            </div>
            <div className="mt-1 font-mono text-sm font-bold text-white">
              {settlement.floodDepthM}m ({settlement.inundatedPct}%)
            </div>
            <div className="text-[10px] text-slate-400">Conf: {settlement.confidenceScore}%</div>
          </div>
        </div>

        <div className="space-y-2 rounded-lg border border-slate-800 bg-[#0D1528] p-3.5">
          <div className="font-semibold text-white">Assessment Rationale</div>
          <p className="leading-relaxed text-slate-300">{settlement.rationale}</p>
        </div>

        <div className="space-y-2.5 rounded-lg border border-slate-800 bg-[#0D1528] p-3.5">
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-1.5 text-slate-400">
              <Route className="h-3.5 w-3.5 text-amber-400" /> Road Access
            </span>
            <span className="font-mono font-semibold text-white">{settlement.isolationStatus}</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-slate-400">Detour / Travel Time</span>
            <span className="font-mono text-slate-200">
              +{settlement.detourKm} km ({settlement.normalTravelMin}m → {settlement.disruptedTravelMin}m)
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-1.5 text-slate-400">
              <ZapOff className="h-3.5 w-3.5 text-purple-400" /> VIIRS Night-Light Drop
            </span>
            <span className="font-mono text-amber-300">-{settlement.nightlightDropPct}%</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-1.5 text-slate-400">
              <Hospital className="h-3.5 w-3.5 text-emerald-400" /> Nearest Medical
            </span>
            <span className="text-right text-slate-200">{settlement.nearestHospital} ({settlement.nearestHospitalKm} km)</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-1.5 text-slate-400">
              <Plane className="h-3.5 w-3.5 text-cyan-400" /> Nearest HLZ
            </span>
            <span className="font-mono text-cyan-300">{settlement.nearestHLZId.replace('hlz_', '').toUpperCase()}</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-1.5 text-slate-400">
              <MapPin className="h-3.5 w-3.5 text-slate-400" /> Coordinates
            </span>
            <span className="font-mono text-slate-300">{settlement.lat.toFixed(4)}°N, {settlement.lon.toFixed(4)}°E</span>
          </div>
        </div>

        {onJumpToModule && (
          <div className="grid grid-cols-3 gap-2 pt-1">
            <button
              type="button"
              onClick={() => onJumpToModule('bhoomi-terrain')}
              className="rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-2 py-2 text-[11px] font-semibold text-cyan-300 hover:bg-cyan-500/20"
            >
              Terrain Intel
            </button>
            <button
              type="button"
              onClick={() => onJumpToModule('isolation')}
              className="rounded-lg border border-amber-500/40 bg-amber-500/10 px-2 py-2 text-[11px] font-semibold text-amber-300 hover:bg-amber-500/20"
            >
              Road Isolation
            </button>
            <button
              type="button"
              onClick={() => onJumpToModule('rescue-hlz')}
              className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-2 py-2 text-[11px] font-semibold text-emerald-300 hover:bg-emerald-500/20"
            >
              Rescue / HLZ
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
