import React, { useState } from 'react';
import { CircleMarker, Polygon, Polyline, Popup, Tooltip } from 'react-leaflet';
import { AOIPreset, HLZSite, RoadCorridor, Settlement } from '../types';
import { FLOOD_ZONES } from '../data/flood';
import { RIVER_CHANNEL_COORDS } from '../data/settlements';
import { filterByAOI, getTierBadgeClass, getTierHex } from '../utils/scoring';
import { VarshaMap } from '../components/VarshaMap';
import { Layers, Plane, Route, ShieldAlert, Waves } from 'lucide-react';

interface CommandMapPageProps {
  activeAOI: AOIPreset;
  settlements: Settlement[];
  roads: RoadCorridor[];
  hlzs: HLZSite[];
  onSelectSettlement: (s: Settlement) => void;
}

export const CommandMapPage: React.FC<CommandMapPageProps> = ({
  activeAOI,
  settlements,
  roads,
  hlzs,
  onSelectSettlement,
}) => {
  const [basemap, setBasemap] = useState<'dark' | 'satellite' | 'topo'>('dark');
  const [showSettlements, setShowSettlements] = useState(true);
  const [showFlood, setShowFlood] = useState(true);
  const [showRiver, setShowRiver] = useState(true);
  const [showRoads, setShowRoads] = useState(true);
  const [showHLZ, setShowHLZ] = useState(true);
  const [onlyIsolated, setOnlyIsolated] = useState(false);

  const floodZones = filterByAOI(FLOOD_ZONES, activeAOI.id);
  const visibleSettlements = onlyIsolated
    ? settlements.filter((s) => s.isolationStatus === 'ISOLATED')
    : settlements;

  return (
    <div className="flex h-[calc(100vh-92px)] flex-col lg:flex-row">
      {/* Left Control Panel */}
      <div className="w-full shrink-0 border-b border-slate-800 bg-[#0B1222] p-4 lg:w-72 lg:border-b-0 lg:border-r overflow-y-auto space-y-5">
        <div>
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-cyan-300">
            <Layers className="h-4 w-4" />
            <span>Tactical Layer Controls</span>
          </div>
          <p className="mt-1 text-[11px] text-slate-400">
            AOI: <span className="text-slate-200">{activeAOI.shortName}</span>
          </p>
        </div>

        <div className="space-y-2">
          <div className="text-[10px] font-mono uppercase text-slate-500">Basemap Mode</div>
          <div className="grid grid-cols-3 gap-1.5">
            {(['dark', 'satellite', 'topo'] as const).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setBasemap(m)}
                className={`rounded-md border px-2 py-1.5 text-[11px] font-semibold capitalize ${
                  basemap === m
                    ? 'border-cyan-500/60 bg-cyan-500/15 text-cyan-300'
                    : 'border-slate-700 bg-[#0D1528] text-slate-400 hover:text-white'
                }`}
              >
                {m}
              </button>
            ))}
          </div>
        </div>

        <div className="space-y-2 text-xs">
          <div className="text-[10px] font-mono uppercase text-slate-500">Operational Overlays</div>
          {[
            { label: 'Settlements & Triage', checked: showSettlements, toggle: () => setShowSettlements(!showSettlements), icon: ShieldAlert },
            { label: 'Simulated Flood Zones', checked: showFlood, toggle: () => setShowFlood(!showFlood), icon: Waves },
            { label: 'Teesta River Network', checked: showRiver, toggle: () => setShowRiver(!showRiver), icon: Waves },
            { label: 'Road & Bridge Corridors', checked: showRoads, toggle: () => setShowRoads(!showRoads), icon: Route },
            { label: 'Candidate HLZ Sites', checked: showHLZ, toggle: () => setShowHLZ(!showHLZ), icon: Plane },
          ].map((layer) => (
            <label
              key={layer.label}
              className="flex cursor-pointer items-center justify-between rounded-lg border border-slate-800 bg-[#0D1528] px-3 py-2 hover:border-slate-700"
            >
              <span className="text-slate-200">{layer.label}</span>
              <input
                type="checkbox"
                checked={layer.checked}
                onChange={layer.toggle}
                className="accent-cyan-400"
              />
            </label>
          ))}
        </div>

        <label className="flex cursor-pointer items-center justify-between rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-xs">
          <span className="font-medium text-amber-200">Isolated Settlements Only</span>
          <input
            type="checkbox"
            checked={onlyIsolated}
            onChange={() => setOnlyIsolated(!onlyIsolated)}
            className="accent-amber-400"
          />
        </label>

        {/* Legend */}
        <div className="rounded-lg border border-slate-800 bg-[#0D1528] p-3 text-[11px] space-y-2">
          <div className="font-mono text-[10px] font-semibold uppercase text-slate-400">Map Legend (Demo)</div>
          <div className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-red-500" /> Critical Priority Settlement</div>
          <div className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-amber-500" /> High Priority Settlement</div>
          <div className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-cyan-400" /> Moderate Priority</div>
          <div className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-emerald-500" /> Safe Ridge / Refuge</div>
          <div className="flex items-center gap-2"><span className="h-0.5 w-4 bg-red-500" /> Severed Road Corridor</div>
          <div className="flex items-center gap-2"><span className="h-0.5 w-4 bg-amber-400" /> Restricted / Detour</div>
          <div className="flex items-center gap-2"><span className="h-2.5 w-2.5 rotate-45 bg-emerald-400" /> Candidate HLZ Pad</div>
        </div>
      </div>

      {/* Map Canvas */}
      <div className="relative flex-1">
        <VarshaMap
          basemap={basemap}
          bounds={activeAOI.bounds}
          center={activeAOI.center}
          zoom={activeAOI.zoom}
        >
          {showRiver && (
            <Polyline
              positions={RIVER_CHANNEL_COORDS}
              pathOptions={{ color: '#06B6D4', weight: 3, opacity: 0.8 }}
            />
          )}

          {showFlood &&
            floodZones.map((fz) => (
              <Polygon
                key={fz.id}
                positions={fz.coordinates}
                pathOptions={{
                  color: fz.severity === 'SEVERE' ? '#EF4444' : '#38BDF8',
                  fillColor: fz.severity === 'SEVERE' ? '#DC2626' : '#0284C7',
                  fillOpacity: 0.32,
                  weight: 1.5,
                }}
              >
                <Popup>
                  <div className="text-xs space-y-1">
                    <div className="font-bold">{fz.name}</div>
                    <div>Severity: {fz.severity} • Area: {fz.areaSqKm} km²</div>
                    <div>Mean Depth: {fz.meanDepthM}m • Conf: {fz.confidencePct}%</div>
                  </div>
                </Popup>
              </Polygon>
            ))}

          {showRoads &&
            roads.map((r) => (
              <Polyline
                key={r.id}
                positions={r.coordinates}
                pathOptions={{
                  color: r.status === 'SEVERED' ? '#EF4444' : r.status === 'RESTRICTED' ? '#F59E0B' : '#10B981',
                  weight: r.status === 'SEVERED' ? 4 : 3,
                  dashArray: r.status === 'SEVERED' ? '6 6' : undefined,
                }}
              >
                <Popup>
                  <div className="text-xs space-y-1">
                    <div className="font-bold">{r.name}</div>
                    <div>Status: {r.status} • Detour: +{r.detourRequiredKm} km</div>
                    <div className="text-slate-300">{r.reason}</div>
                  </div>
                </Popup>
              </Polyline>
            ))}

          {showHLZ &&
            hlzs.map((h) => (
              <CircleMarker
                key={h.id}
                center={[h.lat, h.lon]}
                radius={6}
                pathOptions={{
                  color: '#10B981',
                  fillColor: '#059669',
                  fillOpacity: 0.9,
                  weight: 2,
                }}
              >
                <Tooltip className="varsha-tooltip">HLZ: {h.name} ({h.suitabilityScore}/100)</Tooltip>
                <Popup>
                  <div className="text-xs space-y-1">
                    <div className="font-bold text-emerald-300">HLZ: {h.name}</div>
                    <div>Elev: {h.elevationM}m • Slope: {h.slopeDeg}°</div>
                    <div>Suitability: {h.suitabilityScore}/100 • {h.status}</div>
                  </div>
                </Popup>
              </CircleMarker>
            ))}

          {showSettlements &&
            visibleSettlements.map((s) => (
              <CircleMarker
                key={s.id}
                center={[s.lat, s.lon]}
                radius={s.priorityTier === 'CRITICAL' ? 9 : 7}
                pathOptions={{
                  color: '#FFFFFF',
                  weight: 1.5,
                  fillColor: getTierHex(s.priorityTier),
                  fillOpacity: 0.95,
                }}
                eventHandlers={{ click: () => onSelectSettlement(s) }}
              >
                <Tooltip className="varsha-tooltip">
                  {s.shortName} ({s.elevationM}m)
                </Tooltip>
                <Popup>
                  <div className="text-xs space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-bold">{s.name}</span>
                      <span className={`rounded border px-1 text-[10px] ${getTierBadgeClass(s.priorityTier)}`}>
                        {s.priorityTier}
                      </span>
                    </div>
                    <div>Elev: {s.elevationM}m • Slope: {s.slopeDeg}°</div>
                    <div>Isolation: {s.isolationStatus}</div>
                  </div>
                </Popup>
              </CircleMarker>
            ))}
        </VarshaMap>
      </div>
    </div>
  );
};
