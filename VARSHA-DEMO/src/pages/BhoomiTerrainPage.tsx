import React, { useState } from 'react';
import { CircleMarker, Polyline, Tooltip } from 'react-leaflet';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip as RechartsTooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AOIPreset, Settlement } from '../types';
import {
  BHOOMI_CORRIDOR_STATS,
  NINE_SECTORS_BY_SETTLEMENT,
  REGIONAL_ISOLATION_ZONES,
  TRANSECT_PRESETS,
} from '../data/terrain';
import { FLOOD_SCENARIO_STATS } from '../data/flood';
import { VarshaMap } from '../components/VarshaMap';
import { Compass, Mountain, Sliders, Waves } from 'lucide-react';

interface BhoomiTerrainPageProps {
  activeAOI: AOIPreset;
  settlements: Settlement[];
  onSelectSettlement: (s: Settlement) => void;
}

export const BhoomiTerrainPage: React.FC<BhoomiTerrainPageProps> = ({
  settlements,
  onSelectSettlement,
}) => {
  const [customRiseM, setCustomRiseM] = useState<number>(10);
  const [selectedTransectId, setSelectedTransectId] = useState<string>(TRANSECT_PRESETS[0].id);
  const [selectedSectorSettlement, setSelectedSectorSettlement] = useState<string>('singtam');

  const activeTransect =
    TRANSECT_PRESETS.find((t) => t.id === selectedTransectId) || TRANSECT_PRESETS[0];

  const nineSectors =
    NINE_SECTORS_BY_SETTLEMENT[selectedSectorSettlement] || NINE_SECTORS_BY_SETTLEMENT.singtam;

  // Interpolate scenario stat for custom slider
  const customStat = FLOOD_SCENARIO_STATS.reduce((prev, curr) =>
    Math.abs(curr.riseM - customRiseM) < Math.abs(prev.riseM - customRiseM) ? curr : prev
  );

  const scenarios = [
    { title: 'Screen 1: Normal Baseline', riseM: 0, badge: 'DATUM +0m', color: '#10B981', submergedSqKm: 18.4, pct: 0.6 },
    { title: 'Screen 2: Monsoon Surge', riseM: 6, badge: 'SURGE +6m', color: '#F59E0B', submergedSqKm: 125.3, pct: 4.4 },
    { title: 'Screen 3: Severe Flooded', riseM: 18, badge: 'SEVERE +18m', color: '#EF4444', submergedSqKm: 412.5, pct: 14.4 },
    {
      title: 'Screen 4: Custom Analysis',
      riseM: customRiseM,
      badge: `CUSTOM +${customRiseM}m`,
      color: '#00E5FF',
      submergedSqKm: customStat.submergedSqKm,
      pct: customStat.submergedPct,
    },
  ];

  const transectChartData = activeTransect.points.map((p) => ({
    ...p,
    waterLevelM: activeTransect.thalwegM + customRiseM,
  }));

  return (
    <div className="space-y-5 p-5">
      {/* Header Banner */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-cyan-500/30 bg-[#0B1222] p-4">
        <div>
          <div className="flex items-center gap-2">
            <Mountain className="h-5 w-5 text-cyan-400" />
            <h1 className="text-base font-bold text-white">BHOOMI Terrain &amp; Elevation Intelligence (Demo)</h1>
            <span className="rounded border border-amber-500/40 bg-amber-500/10 px-2 py-0.5 text-[10px] font-mono text-amber-300">
              DEMO DATA — PRECOMPUTED 30m SRTM PROFILES
            </span>
          </div>
          <p className="mt-1 text-xs text-slate-400">
            Bare-earth elevation, Horn&apos;s metric slope (UTM 45N), 4-scenario water-rise sensitivity, 2D transect, and 9-sector local isolation.
          </p>
        </div>
        <div className="flex items-center gap-3 rounded-lg border border-slate-700 bg-[#0D1528] px-3 py-2 text-xs">
          <Sliders className="h-4 w-4 text-cyan-400" />
          <span className="text-slate-300">Custom Water Rise:</span>
          <input
            type="range"
            min={0}
            max={30}
            step={1}
            value={customRiseM}
            onChange={(e) => setCustomRiseM(Number(e.target.value))}
            className="w-28 accent-cyan-400"
          />
          <span className="font-mono font-bold text-cyan-300">+{customRiseM}m</span>
        </div>
      </div>

      {/* 4-Screen Water-Rise Sensitivity Grid */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {scenarios.map((sc) => {
          const inundatedInScenario = settlements.filter((s) => s.heightAboveThalwegM <= sc.riseM);
          return (
            <div key={sc.title} className="rounded-xl border border-slate-800 bg-[#0B1222] overflow-hidden">
              <div className="flex items-center justify-between border-b border-slate-800 px-3.5 py-2.5">
                <div className="flex items-center gap-2">
                  <Waves className="h-4 w-4" style={{ color: sc.color }} />
                  <span className="text-xs font-bold text-white">{sc.title}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-[10px] text-slate-300">
                    {sc.submergedSqKm} km² ({sc.pct}%)
                  </span>
                  <span
                    className="rounded border px-1.5 py-0.5 text-[10px] font-mono font-bold"
                    style={{ borderColor: sc.color, color: sc.color }}
                  >
                    {sc.badge}
                  </span>
                </div>
              </div>
              <div className="h-52 w-full">
                <VarshaMap center={[27.02, 88.53]} zoom={8}>
                  {settlements.map((s) => {
                    const exposed = s.heightAboveThalwegM <= sc.riseM;
                    return (
                      <CircleMarker
                        key={`${sc.title}_${s.id}`}
                        center={[s.lat, s.lon]}
                        radius={exposed ? 7 : 5}
                        pathOptions={{
                          color: '#FFFFFF',
                          weight: 1,
                          fillColor: exposed ? '#EF4444' : '#10B981',
                          fillOpacity: 0.9,
                        }}
                        eventHandlers={{ click: () => onSelectSettlement(s) }}
                      >
                        <Tooltip className="varsha-tooltip">
                          {s.shortName}: {exposed ? 'INUNDATION LIKELY' : 'SAFE'} (+{s.heightAboveThalwegM}m)
                        </Tooltip>
                      </CircleMarker>
                    );
                  })}
                </VarshaMap>
              </div>
              <div className="flex items-center justify-between border-t border-slate-800 bg-[#0D1528] px-3.5 py-2 text-[11px]">
                <span className="text-slate-400">
                  Exposed Settlements (Demo): <strong className="text-white">{inundatedInScenario.length}</strong>
                </span>
                <span className="font-mono text-[10px] text-slate-400">
                  {inundatedInScenario.slice(0, 3).map((x) => x.shortName).join(', ') || 'None above threshold'}
                </span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Interactive 2D Transect + 9-Sector Local Isolation */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
        {/* 2D Geodesic Elevation Transect */}
        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-bold text-white">2D Geodesic Elevation Transect (Demo)</h2>
              <p className="text-[11px] text-slate-400">
                Thalweg: {activeTransect.thalwegM}m • Relief: {activeTransect.reliefM}m • Max Slope: {activeTransect.maxSlopeDeg}°
              </p>
            </div>
            <select
              value={selectedTransectId}
              onChange={(e) => setSelectedTransectId(e.target.value)}
              className="rounded-lg border border-slate-700 bg-[#0D1528] px-2.5 py-1.5 text-xs text-slate-100 outline-none"
            >
              {TRANSECT_PRESETS.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.name}
                </option>
              ))}
            </select>
          </div>

          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={transectChartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="distanceKm" stroke="#94A3B8" fontSize={10} unit="km" />
                <YAxis stroke="#94A3B8" fontSize={10} unit="m" />
                <RechartsTooltip
                  contentStyle={{ backgroundColor: '#0B1222', borderColor: '#334155', fontSize: 11 }}
                />
                <ReferenceLine
                  y={activeTransect.thalwegM + customRiseM}
                  stroke="#00E5FF"
                  strokeDasharray="4 4"
                  label={{ value: `Water +${customRiseM}m`, fill: '#00E5FF', fontSize: 10 }}
                />
                <Area
                  type="monotone"
                  dataKey="elevationM"
                  stroke="#F59E0B"
                  fill="#F59E0B"
                  fillOpacity={0.25}
                  strokeWidth={2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          <div className="h-36 overflow-hidden rounded-lg border border-slate-800">
            <VarshaMap center={activeTransect.start} zoom={12}>
              <Polyline
                positions={[activeTransect.start, activeTransect.end]}
                pathOptions={{ color: '#00E5FF', weight: 3, dashArray: '5 4' }}
              />
            </VarshaMap>
          </div>
        </div>

        {/* 9-Sector Local Isolation Inspector */}
        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="flex items-center gap-1.5">
                <Compass className="h-4 w-4 text-cyan-400" />
                <h2 className="text-sm font-bold text-white">9-Sector Local Isolation Sequence (Demo)</h2>
              </div>
              <p className="text-[11px] text-slate-400">10km × 10km sub-sector susceptibility ranking (1st Earliest → 9th Refuge)</p>
            </div>
            <select
              value={selectedSectorSettlement}
              onChange={(e) => setSelectedSectorSettlement(e.target.value)}
              className="rounded-lg border border-slate-700 bg-[#0D1528] px-2.5 py-1.5 text-xs text-slate-100 outline-none"
            >
              <option value="singtam">Singtam (Gorge Terrace)</option>
              <option value="jalpaiguri">Jalpaiguri (Floodplain)</option>
            </select>
          </div>

          <div className="grid grid-cols-3 gap-2">
            {nineSectors.map((sec) => {
              const isolated = sec.prediction === 'ISOLATED_LIKELY';
              return (
                <div
                  key={sec.code}
                  className={`rounded-lg border p-2.5 text-xs ${
                    isolated
                      ? 'border-red-500/35 bg-red-950/20'
                      : 'border-emerald-500/35 bg-emerald-950/20'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono font-bold text-white">{sec.code}</span>
                    <span className="font-mono text-[10px] text-slate-300">Rank #{sec.rank}</span>
                  </div>
                  <div className="mt-1 truncate font-medium text-slate-200">{sec.name}</div>
                  <div className="mt-1 font-mono text-[10px] text-slate-400">
                    {sec.meanElevM}m • {sec.meanSlopeDeg}° • {sec.criticalRiseDisplay}
                  </div>
                  <div className={`mt-1 text-[10px] font-bold ${isolated ? 'text-red-400' : 'text-emerald-400'}`}>
                    {sec.prediction}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Corridor Elevation & Slope Stratification + 5-Zone Regional Table */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4">
          <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-300">
            Corridor Slope Regimes (%)
          </h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={BHOOMI_CORRIDOR_STATS.slopeDistribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="regime" stroke="#94A3B8" fontSize={10} />
                <YAxis stroke="#94A3B8" fontSize={10} unit="%" />
                <RechartsTooltip contentStyle={{ backgroundColor: '#0B1222', borderColor: '#334155', fontSize: 11 }} />
                <Bar dataKey="pct" radius={[4, 4, 0, 0]}>
                  {BHOOMI_CORRIDOR_STATS.slopeDistribution.map((entry) => (
                    <Cell key={entry.regime} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-2 rounded-xl border border-slate-800 bg-[#0B1222] p-4 overflow-x-auto">
          <h3 className="mb-3 text-xs font-bold uppercase tracking-wider text-slate-300">
            Regional 5-Zone Topographic Isolation Ranking
          </h3>
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-[10px] font-mono uppercase text-slate-400">
                <th className="py-2 pr-3">Stage</th>
                <th className="py-2 pr-3">Geographic Zone</th>
                <th className="py-2 pr-3">Mean Elev / Slope</th>
                <th className="py-2 pr-3">Prediction</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {REGIONAL_ISOLATION_ZONES.map((z) => (
                <tr key={z.id}>
                  <td className="py-2.5 pr-3 font-mono text-cyan-300">{z.stage}</td>
                  <td className="py-2.5 pr-3">
                    <div className="font-semibold text-white">{z.name}</div>
                    <div className="text-[11px] text-slate-400">{z.mechanism}</div>
                  </td>
                  <td className="py-2.5 pr-3 font-mono text-slate-200">
                    {z.meanElevM}m / {z.meanSlopeDeg}°
                  </td>
                  <td className="py-2.5 pr-3">
                    <span
                      className={`rounded border px-2 py-0.5 text-[10px] font-mono font-bold ${
                        z.prediction === 'TERRAIN_SAFE'
                          ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300'
                          : 'border-red-500/40 bg-red-500/15 text-red-300'
                      }`}
                    >
                      {z.prediction}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
