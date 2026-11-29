import React, { useState } from 'react';
import { CircleMarker, Polygon, Polyline, Popup } from 'react-leaflet';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AOIPreset, Settlement } from '../types';
import { FLOOD_SCENARIO_STATS, FLOOD_ZONES, SAR_COMPARISON_METRICS } from '../data/flood';
import { RIVER_CHANNEL_COORDS } from '../data/settlements';
import { filterByAOI, getTierHex } from '../utils/scoring';
import { VarshaMap } from '../components/VarshaMap';
import { ShieldCheck, Sliders, Waves } from 'lucide-react';

interface FloodAnalysisPageProps {
  activeAOI: AOIPreset;
  settlements: Settlement[];
  onSelectSettlement: (s: Settlement) => void;
}

export const FloodAnalysisPage: React.FC<FloodAnalysisPageProps> = ({
  activeAOI,
  settlements,
  onSelectSettlement,
}) => {
  const [viewMode, setViewMode] = useState<'post' | 'pre' | 'scenario'>('post');
  const [scenarioRise, setScenarioRise] = useState<number>(6);
  const [severityFilter, setSeverityFilter] = useState<'ALL' | 'SEVERE' | 'HIGH'>('ALL');

  const floodZones = filterByAOI(FLOOD_ZONES, activeAOI.id).filter(
    (z) => severityFilter === 'ALL' || z.severity === severityFilter
  );

  const activeScenario = FLOOD_SCENARIO_STATS.reduce((prev, curr) =>
    Math.abs(curr.riseM - scenarioRise) < Math.abs(prev.riseM - scenarioRise) ? curr : prev
  );

  return (
    <div className="space-y-5 p-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-[#0B1222] p-4">
        <div>
          <div className="flex items-center gap-2">
            <Waves className="h-5 w-5 text-cyan-400" />
            <h1 className="text-base font-bold text-white">Flood Extent &amp; SAR Comparison (Simulated Demo)</h1>
            <span className="rounded border border-amber-500/40 bg-amber-500/10 px-2 py-0.5 text-[10px] font-mono text-amber-300">
              EXAMPLE SATELLITE RESULTS — NOT LIVE SAR
            </span>
          </div>
          <p className="mt-1 text-xs text-slate-400">
            {SAR_COMPARISON_METRICS.sensor} • Pre: {SAR_COMPARISON_METRICS.preEventDate} vs. Post: {SAR_COMPARISON_METRICS.postEventDate}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {(['pre', 'post', 'scenario'] as const).map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => setViewMode(m)}
              className={`rounded-lg border px-3 py-1.5 text-xs font-semibold ${
                viewMode === m
                  ? 'border-cyan-500/60 bg-cyan-500/15 text-cyan-300'
                  : 'border-slate-700 bg-[#0D1528] text-slate-300 hover:text-white'
              }`}
            >
              {m === 'pre' ? 'Pre-Event Baseline' : m === 'post' ? 'Post-Event SAR Extent' : 'Stage-Rise Scenario'}
            </button>
          ))}
        </div>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4">
          <div className="text-xs text-slate-400">Anomalous Flood Extent</div>
          <div className="mt-1 font-mono text-2xl font-bold text-cyan-300">
            {viewMode === 'pre' ? '18.4' : viewMode === 'post' ? SAR_COMPARISON_METRICS.anomalousFloodExtentSqKm : activeScenario.submergedSqKm} km²
          </div>
          <div className="mt-1 text-[11px] text-slate-400">Permanent riverbed: {SAR_COMPARISON_METRICS.permanentRiverbedSqKm} km²</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4">
          <div className="text-xs text-slate-400">Radar Shadow Screened</div>
          <div className="mt-1 font-mono text-2xl font-bold text-white">
            {SAR_COMPARISON_METRICS.radarShadowScreenedSqKm} km²
          </div>
          <div className="mt-1 text-[11px] text-slate-400">Steep gorge terrain (&gt;25°) excluded</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4">
          <div className="text-xs text-slate-400">Backscatter / Change</div>
          <div className="mt-1 font-mono text-2xl font-bold text-amber-300">
            {SAR_COMPARISON_METRICS.backscatterThresholdDb} dB / {SAR_COMPARISON_METRICS.changeThresholdDb} dB
          </div>
          <div className="mt-1 text-[11px] text-slate-400">Simulated VV/VH threshold</div>
        </div>
        <div className="rounded-xl border border-emerald-500/30 bg-[#0B1222] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Classification Confidence</span>
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="mt-1 font-mono text-2xl font-bold text-emerald-400">
            {viewMode === 'scenario' ? activeScenario.confidencePct : SAR_COMPARISON_METRICS.overallConfidencePct}%
          </div>
          <div className="mt-1 text-[11px] text-slate-400">DEM + SAR cross-validated (demo)</div>
        </div>
      </div>

      {/* Controls & Map */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-3">
        <div className="xl:col-span-2 rounded-xl border border-slate-800 bg-[#0B1222] overflow-hidden flex flex-col">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 px-4 py-3">
            <div className="text-xs font-bold text-white">
              {viewMode === 'pre'
                ? 'Pre-Event Dry-Channel Baseline (2023-09-28)'
                : viewMode === 'post'
                ? 'Post-Event Simulated SAR Flood Polygons (2023-10-05)'
                : `Modelled Stage-Rise Scenario (+${scenarioRise}m)`}
            </div>
            <div className="flex items-center gap-2 text-xs">
              {(['ALL', 'SEVERE', 'HIGH'] as const).map((sev) => (
                <button
                  key={sev}
                  type="button"
                  onClick={() => setSeverityFilter(sev)}
                  className={`rounded border px-2 py-0.5 text-[10px] font-mono ${
                    severityFilter === sev
                      ? 'border-cyan-500/60 bg-cyan-500/15 text-cyan-300'
                      : 'border-slate-700 text-slate-400'
                  }`}
                >
                  {sev}
                </button>
              ))}
            </div>
          </div>

          {viewMode === 'scenario' && (
            <div className="flex items-center gap-3 border-b border-slate-800 bg-[#0D1528] px-4 py-2 text-xs">
              <Sliders className="h-4 w-4 text-cyan-400" />
              <span className="text-slate-300">Scenario Stage Rise:</span>
              <input
                type="range"
                min={0}
                max={30}
                step={3}
                value={scenarioRise}
                onChange={(e) => setScenarioRise(Number(e.target.value))}
                className="w-40 accent-cyan-400"
              />
              <span className="font-mono font-bold text-cyan-300">+{scenarioRise}m</span>
              <span className="ml-auto font-mono text-[11px] text-slate-400">
                Severed Roads: {activeScenario.severedRoadsKm} km
              </span>
            </div>
          )}

          <div className="h-[380px] w-full">
            <VarshaMap bounds={activeAOI.bounds} center={activeAOI.center} zoom={activeAOI.zoom}>
              <Polyline positions={RIVER_CHANNEL_COORDS} pathOptions={{ color: '#06B6D4', weight: 3 }} />
              {viewMode !== 'pre' &&
                floodZones.map((fz) => (
                  <Polygon
                    key={fz.id}
                    positions={fz.coordinates}
                    pathOptions={{
                      color: fz.severity === 'SEVERE' ? '#EF4444' : '#38BDF8',
                      fillColor: fz.severity === 'SEVERE' ? '#EF4444' : '#0284C7',
                      fillOpacity: viewMode === 'scenario' ? Math.min(0.65, 0.2 + scenarioRise / 45) : 0.4,
                      weight: 1.5,
                    }}
                  >
                    <Popup>
                      <div className="text-xs">
                        <div className="font-bold">{fz.name}</div>
                        <div>Severity: {fz.severity} • Area: {fz.areaSqKm} km²</div>
                        <div>SAR: {fz.sarBackscatterDb} dB • Depth: {fz.meanDepthM}m</div>
                      </div>
                    </Popup>
                  </Polygon>
                ))}
              {settlements.map((s) => (
                <CircleMarker
                  key={s.id}
                  center={[s.lat, s.lon]}
                  radius={6}
                  pathOptions={{
                    color: '#FFFFFF',
                    weight: 1.5,
                    fillColor: getTierHex(s.priorityTier),
                    fillOpacity: 0.9,
                  }}
                  eventHandlers={{ click: () => onSelectSettlement(s) }}
                />
              ))}
            </VarshaMap>
          </div>
        </div>

        {/* Right Panel: Flood Zone Cards & Stage Curve */}
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4">
            <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-300">
              Submerged Area vs. Stage Rise
            </h3>
            <div className="h-44">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={FLOOD_SCENARIO_STATS}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                  <XAxis dataKey="riseM" stroke="#94A3B8" fontSize={10} unit="m" />
                  <YAxis stroke="#94A3B8" fontSize={10} />
                  <Tooltip contentStyle={{ backgroundColor: '#0B1222', borderColor: '#334155', fontSize: 11 }} />
                  <Bar dataKey="submergedSqKm" fill="#06B6D4" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4 space-y-2.5">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300">
              Detected Flood Polygons ({floodZones.length})
            </h3>
            {floodZones.map((fz) => (
              <div key={fz.id} className="rounded-lg border border-slate-800 bg-[#0D1528] p-2.5 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-white">{fz.name}</span>
                  <span className={`font-mono text-[10px] font-bold ${fz.severity === 'SEVERE' ? 'text-red-400' : 'text-amber-300'}`}>
                    {fz.severity}
                  </span>
                </div>
                <div className="mt-1 font-mono text-[10px] text-slate-400">
                  {fz.areaSqKm} km² • Depth {fz.meanDepthM}m • SAR {fz.sarBackscatterDb} dB • Conf {fz.confidencePct}%
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
