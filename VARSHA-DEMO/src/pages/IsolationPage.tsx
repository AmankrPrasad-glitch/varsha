import React, { useState } from 'react';
import { CircleMarker, Polyline, Popup, Tooltip } from 'react-leaflet';
import { AOIPreset, RoadCorridor, Settlement } from '../types';
import { getTierBadgeClass, getTierHex } from '../utils/scoring';
import { VarshaMap } from '../components/VarshaMap';
import { Route, ShieldAlert } from 'lucide-react';

interface IsolationPageProps {
  activeAOI: AOIPreset;
  settlements: Settlement[];
  roads: RoadCorridor[];
  onSelectSettlement: (s: Settlement) => void;
}

export const IsolationPage: React.FC<IsolationPageProps> = ({
  activeAOI,
  settlements,
  roads,
  onSelectSettlement,
}) => {
  const [statusFilter, setStatusFilter] = useState<'ALL' | 'ISOLATED' | 'RESTRICTED' | 'ACCESSIBLE'>('ALL');

  const filteredSettlements = settlements.filter(
    (s) => statusFilter === 'ALL' || s.isolationStatus === statusFilter
  );

  const isolatedCount = settlements.filter((s) => s.isolationStatus === 'ISOLATED').length;
  const restrictedCount = settlements.filter((s) => s.isolationStatus === 'RESTRICTED').length;
  const avgDetour =
    settlements.length > 0
      ? (settlements.reduce((a, b) => a + b.detourKm, 0) / settlements.length).toFixed(1)
      : '0';

  return (
    <div className="space-y-5 p-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-[#0B1222] p-4">
        <div>
          <div className="flex items-center gap-2">
            <Route className="h-5 w-5 text-amber-400" />
            <h1 className="text-base font-bold text-white">Settlement Isolation &amp; Road Connectivity (Demo)</h1>
          </div>
          <p className="mt-1 text-xs text-slate-400">
            Simulated road-network severance, detour penalties, and travel-time disruption across Teesta corridors.
          </p>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {(['ALL', 'ISOLATED', 'RESTRICTED', 'ACCESSIBLE'] as const).map((st) => (
            <button
              key={st}
              type="button"
              onClick={() => setStatusFilter(st)}
              className={`rounded-lg border px-2.5 py-1.5 text-xs font-semibold ${
                statusFilter === st
                  ? 'border-cyan-500/60 bg-cyan-500/15 text-cyan-300'
                  : 'border-slate-700 bg-[#0D1528] text-slate-300'
              }`}
            >
              {st}
            </button>
          ))}
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-3">
        <div className="rounded-xl border border-red-500/30 bg-[#0B1222] p-4">
          <div className="text-xs text-slate-400">Fully Isolated Settlements</div>
          <div className="mt-1 font-mono text-2xl font-bold text-red-400">{isolatedCount}</div>
          <div className="mt-1 text-[11px] text-slate-400">Primary highway approaches severed</div>
        </div>
        <div className="rounded-xl border border-amber-500/30 bg-[#0B1222] p-4">
          <div className="text-xs text-slate-400">Restricted / Detour Access</div>
          <div className="mt-1 font-mono text-2xl font-bold text-amber-400">{restrictedCount}</div>
          <div className="mt-1 text-[11px] text-slate-400">Convoy weight &amp; single-lane limits</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4">
          <div className="text-xs text-slate-400">Mean Simulated Detour</div>
          <div className="mt-1 font-mono text-2xl font-bold text-cyan-300">+{avgDetour} km</div>
          <div className="mt-1 text-[11px] text-slate-400">Across {roads.length} primary corridors</div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-5">
        {/* Map */}
        <div className="xl:col-span-3 rounded-xl border border-slate-800 bg-[#0B1222] overflow-hidden">
          <div className="border-b border-slate-800 px-4 py-3 text-xs font-bold text-white">
            Road Network Connectivity &amp; Severance Map
          </div>
          <div className="h-[380px] w-full">
            <VarshaMap bounds={activeAOI.bounds} center={activeAOI.center} zoom={activeAOI.zoom}>
              {roads.map((r) => (
                <Polyline
                  key={r.id}
                  positions={r.coordinates}
                  pathOptions={{
                    color: r.status === 'SEVERED' ? '#EF4444' : r.status === 'RESTRICTED' ? '#F59E0B' : '#10B981',
                    weight: 4,
                    dashArray: r.status === 'SEVERED' ? '6 6' : undefined,
                  }}
                >
                  <Popup>
                    <div className="text-xs">
                      <div className="font-bold">{r.name}</div>
                      <div>{r.status} • {r.floodedSegmentsCount} disrupted segments</div>
                      <div>{r.reason}</div>
                    </div>
                  </Popup>
                </Polyline>
              ))}
              {filteredSettlements.map((s) => (
                <CircleMarker
                  key={s.id}
                  center={[s.lat, s.lon]}
                  radius={7}
                  pathOptions={{
                    color: '#FFFFFF',
                    weight: 1.5,
                    fillColor: getTierHex(s.priorityTier),
                    fillOpacity: 0.9,
                  }}
                  eventHandlers={{ click: () => onSelectSettlement(s) }}
                >
                  <Tooltip className="varsha-tooltip">
                    {s.shortName}: {s.isolationStatus} (+{s.detourKm}km)
                  </Tooltip>
                </CircleMarker>
              ))}
            </VarshaMap>
          </div>
        </div>

        {/* Corridor List */}
        <div className="xl:col-span-2 rounded-xl border border-slate-800 bg-[#0B1222] p-4 space-y-3 overflow-y-auto max-h-[430px]">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-300">
            <ShieldAlert className="h-4 w-4 text-amber-400" />
            <span>Corridor Status ({roads.length})</span>
          </div>
          {roads.map((r) => (
            <div key={r.id} className="rounded-lg border border-slate-800 bg-[#0D1528] p-3 text-xs space-y-1">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-white">{r.name}</span>
                <span
                  className={`shrink-0 rounded border px-1.5 py-0.5 text-[10px] font-mono font-bold ${
                    r.status === 'SEVERED'
                      ? 'border-red-500/40 bg-red-500/15 text-red-400'
                      : r.status === 'RESTRICTED'
                      ? 'border-amber-500/40 bg-amber-500/15 text-amber-300'
                      : 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300'
                  }`}
                >
                  {r.status}
                </span>
              </div>
              <div className="font-mono text-[10px] text-slate-400">
                {r.highwayClass} • {r.lengthKm} km • Detour: +{r.detourRequiredKm} km
              </div>
              <p className="text-[11px] text-slate-300">{r.reason}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Settlement Isolation Table */}
      <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4 overflow-x-auto">
        <h3 className="mb-3 text-xs font-bold uppercase tracking-wider text-slate-300">
          Settlement Access &amp; Detour Matrix
        </h3>
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-800 text-[10px] font-mono uppercase text-slate-400">
              <th className="py-2 pr-3">Settlement</th>
              <th className="py-2 pr-3">Access Status</th>
              <th className="py-2 pr-3">Detour</th>
              <th className="py-2 pr-3">Travel Time</th>
              <th className="py-2 pr-3">Nearest Medical</th>
              <th className="py-2 pr-3">Priority</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70">
            {filteredSettlements.map((s) => (
              <tr
                key={s.id}
                onClick={() => onSelectSettlement(s)}
                className="cursor-pointer hover:bg-slate-800/50"
              >
                <td className="py-2.5 pr-3 font-semibold text-white">{s.name}</td>
                <td className="py-2.5 pr-3 font-mono text-slate-200">{s.isolationStatus}</td>
                <td className="py-2.5 pr-3 font-mono text-amber-300">+{s.detourKm} km</td>
                <td className="py-2.5 pr-3 font-mono text-slate-300">
                  {s.normalTravelMin}m → {s.disruptedTravelMin}m
                </td>
                <td className="py-2.5 pr-3 text-slate-300">{s.nearestHospital}</td>
                <td className="py-2.5 pr-3">
                  <span className={`rounded border px-1.5 py-0.5 text-[10px] font-mono font-bold ${getTierBadgeClass(s.priorityTier)}`}>
                    {s.priorityTier}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
