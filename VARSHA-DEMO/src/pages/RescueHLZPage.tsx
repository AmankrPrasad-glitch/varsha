import React, { useState } from 'react';
import { CircleMarker, Polyline, Popup, Tooltip } from 'react-leaflet';
import { AOIPreset, HLZSite, RescueRoute } from '../types';
import { VarshaMap } from '../components/VarshaMap';
import { Plane, Route, Train, Truck } from 'lucide-react';

interface RescueHLZPageProps {
  activeAOI: AOIPreset;
  routes: RescueRoute[];
  hlzs: HLZSite[];
}

export const RescueHLZPage: React.FC<RescueHLZPageProps> = ({ activeAOI, routes, hlzs }) => {
  const [modeFilter, setModeFilter] = useState<'ALL' | 'AIR_HLZ' | 'ROAD' | 'RAIL_ROAD'>('ALL');
  const [selectedRouteId, setSelectedRouteId] = useState<string>(routes[0]?.id || '');

  const visibleRoutes = routes.filter((r) => modeFilter === 'ALL' || r.mode === modeFilter);
  const activeRoute = routes.find((r) => r.id === selectedRouteId) || visibleRoutes[0];

  return (
    <div className="space-y-5 p-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-[#0B1222] p-4">
        <div>
          <div className="flex items-center gap-2">
            <Plane className="h-5 w-5 text-emerald-400" />
            <h1 className="text-base font-bold text-white">Multi-Modal Rescue Routing &amp; HLZ Staging (Simulated)</h1>
            <span className="rounded border border-amber-500/40 bg-amber-500/10 px-2 py-0.5 text-[10px] font-mono text-amber-300">
              SIMULATED RECOMMENDATIONS
            </span>
          </div>
          <p className="mt-1 text-xs text-slate-400">
            Road bypasses, rail-to-truck shuttles, and candidate helicopter landing zones (HLZ) with terrain suitability scores.
          </p>
        </div>

        <div className="flex gap-1.5">
          {(['ALL', 'AIR_HLZ', 'ROAD', 'RAIL_ROAD'] as const).map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => setModeFilter(m)}
              className={`rounded-lg border px-2.5 py-1.5 text-xs font-semibold ${
                modeFilter === m
                  ? 'border-cyan-500/60 bg-cyan-500/15 text-cyan-300'
                  : 'border-slate-700 bg-[#0D1528] text-slate-300'
              }`}
            >
              {m.replace('_', ' ')}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-3">
        {/* Map */}
        <div className="xl:col-span-2 rounded-xl border border-slate-800 bg-[#0B1222] overflow-hidden">
          <div className="border-b border-slate-800 px-4 py-3 text-xs font-bold text-white">
            Simulated Rescue Corridors &amp; HLZ Pads
          </div>
          <div className="h-[400px] w-full">
            <VarshaMap bounds={activeAOI.bounds} center={activeAOI.center} zoom={activeAOI.zoom}>
              {visibleRoutes.map((r) => {
                const isSelected = activeRoute?.id === r.id;
                const color =
                  r.mode === 'AIR_HLZ' ? '#10B981' : r.mode === 'RAIL_ROAD' ? '#3B82F6' : '#F59E0B';
                return (
                  <Polyline
                    key={r.id}
                    positions={r.coordinates}
                    pathOptions={{
                      color,
                      weight: isSelected ? 5 : 3,
                      opacity: isSelected ? 1 : 0.65,
                      dashArray: r.mode === 'AIR_HLZ' ? '6 5' : undefined,
                    }}
                    eventHandlers={{ click: () => setSelectedRouteId(r.id) }}
                  >
                    <Popup>
                      <div className="text-xs">
                        <div className="font-bold">{r.settlementName} ({r.mode})</div>
                        <div>{r.originName} → {r.destinationName}</div>
                        <div>{r.distanceKm} km • ~{r.estimatedMin} min</div>
                      </div>
                    </Popup>
                  </Polyline>
                );
              })}

              {hlzs.map((h) => (
                <CircleMarker
                  key={h.id}
                  center={[h.lat, h.lon]}
                  radius={7}
                  pathOptions={{
                    color: '#FFFFFF',
                    weight: 1.5,
                    fillColor: h.status === 'PRIMARY_READY' ? '#10B981' : '#06B6D4',
                    fillOpacity: 0.95,
                  }}
                >
                  <Tooltip className="varsha-tooltip">
                    HLZ: {h.name} ({h.suitabilityScore}/100)
                  </Tooltip>
                  <Popup>
                    <div className="text-xs space-y-1">
                      <div className="font-bold text-emerald-300">{h.name}</div>
                      <div>Suitability: {h.suitabilityScore}/100 • Pad: {h.padDiameterM}m</div>
                      <div>Elev: {h.elevationM}m • Slope: {h.slopeDeg}°</div>
                    </div>
                  </Popup>
                </CircleMarker>
              ))}
            </VarshaMap>
          </div>
        </div>

        {/* Route Details */}
        <div className="space-y-3">
          <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4 space-y-2.5 max-h-[455px] overflow-y-auto">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-300">
              <Route className="h-4 w-4 text-cyan-400" />
              <span>Recommended Routes ({visibleRoutes.length})</span>
            </div>
            {visibleRoutes.map((r) => {
              const Icon = r.mode === 'AIR_HLZ' ? Plane : r.mode === 'RAIL_ROAD' ? Train : Truck;
              const selected = activeRoute?.id === r.id;
              return (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => setSelectedRouteId(r.id)}
                  className={`w-full rounded-lg border p-3 text-left text-xs transition ${
                    selected
                      ? 'border-cyan-500/60 bg-cyan-500/10'
                      : 'border-slate-800 bg-[#0D1528] hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="flex items-center gap-1.5 font-bold text-white">
                      <Icon className="h-3.5 w-3.5 text-cyan-400" />
                      {r.settlementName}
                    </span>
                    <span className="font-mono text-[10px] text-emerald-400">{r.status}</span>
                  </div>
                  <div className="mt-1 text-[11px] text-slate-300">
                    {r.originName} → {r.destinationName}
                  </div>
                  <div className="mt-1 font-mono text-[10px] text-cyan-300">
                    {r.distanceKm} km • ~{r.estimatedMin} min (Simulated)
                  </div>
                  <p className="mt-1 text-[11px] text-slate-400">{r.notes}</p>
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Candidate HLZ Table */}
      <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4 overflow-x-auto">
        <h3 className="mb-3 text-xs font-bold uppercase tracking-wider text-slate-300">
          Candidate Helicopter Landing Zones (HLZ) — Terrain Suitability
        </h3>
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-800 text-[10px] font-mono uppercase text-slate-400">
              <th className="py-2 pr-3">HLZ Site</th>
              <th className="py-2 pr-3">Elevation / Slope</th>
              <th className="py-2 pr-3">Pad Diameter</th>
              <th className="py-2 pr-3">Surface</th>
              <th className="py-2 pr-3">Suitability</th>
              <th className="py-2 pr-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70">
            {hlzs.map((h) => (
              <tr key={h.id}>
                <td className="py-2.5 pr-3 font-semibold text-white">{h.name}</td>
                <td className="py-2.5 pr-3 font-mono text-slate-300">
                  {h.elevationM}m / {h.slopeDeg}°
                </td>
                <td className="py-2.5 pr-3 font-mono text-slate-300">{h.padDiameterM}m</td>
                <td className="py-2.5 pr-3 text-slate-300">{h.surfaceType}</td>
                <td className="py-2.5 pr-3 font-mono font-bold text-emerald-400">{h.suitabilityScore}/100</td>
                <td className="py-2.5 pr-3 font-mono text-cyan-300">{h.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
