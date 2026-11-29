import React from 'react';
import { CircleMarker, Polygon, Polyline, Popup } from 'react-leaflet';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AOIPreset, GloFASStation, PageId, RoadCorridor, Settlement } from '../types';
import { FLOOD_ZONES } from '../data/flood';
import { RECENT_ACTIVITY, RIVER_CHANNEL_COORDS } from '../data/settlements';
import { computeWeightedPriority, DEFAULT_WEIGHTS, filterByAOI, getTierBadgeClass, getTierHex } from '../utils/scoring';
import { VarshaMap } from '../components/VarshaMap';
import {
  Activity,
  AlertOctagon,
  ArrowRight,
  Route,
  ShieldAlert,
  Users,
  Waves,
} from 'lucide-react';

interface OverviewPageProps {
  activeAOI: AOIPreset;
  settlements: Settlement[];
  roads: RoadCorridor[];
  glofasStations: GloFASStation[];
  onSelectSettlement: (s: Settlement) => void;
  onNavigate: (page: PageId) => void;
}

export const OverviewPage: React.FC<OverviewPageProps> = ({
  activeAOI,
  settlements,
  roads,
  glofasStations,
  onSelectSettlement,
  onNavigate,
}) => {
  const highRiskCount = settlements.filter((s) => s.priorityTier === 'CRITICAL' || s.priorityTier === 'HIGH').length;
  const isolatedCount = settlements.filter((s) => s.isolationStatus === 'ISOLATED').length;
  const severedRoads = roads.filter((r) => r.status === 'SEVERED').length;
  const floodZones = filterByAOI(FLOOD_ZONES, activeAOI.id);
  const totalPopAtRisk = settlements
    .filter((s) => s.priorityTier === 'CRITICAL' || s.priorityTier === 'HIGH')
    .reduce((acc, s) => acc + s.population, 0);

  const riskChartData = [
    { tier: 'CRITICAL', count: settlements.filter((s) => s.priorityTier === 'CRITICAL').length, fill: '#EF4444' },
    { tier: 'HIGH', count: settlements.filter((s) => s.priorityTier === 'HIGH').length, fill: '#F59E0B' },
    { tier: 'MODERATE', count: settlements.filter((s) => s.priorityTier === 'MODERATE').length, fill: '#06B6D4' },
    { tier: 'LOW', count: settlements.filter((s) => s.priorityTier === 'LOW').length, fill: '#10B981' },
  ];

  const primaryGauge = glofasStations[0];
  const topPriorities = [...settlements]
    .sort((a, b) => computeWeightedPriority(b, DEFAULT_WEIGHTS) - computeWeightedPriority(a, DEFAULT_WEIGHTS))
    .slice(0, 5);

  return (
    <div className="space-y-5 p-5">
      {/* KPI Strip */}
      <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 xl:grid-cols-5">
        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Monitored Settlements</span>
            <Users className="h-4 w-4 text-cyan-400" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-white">{settlements.length}</div>
          <div className="mt-1 text-[11px] text-slate-400">
            {totalPopAtRisk.toLocaleString()} residents in High/Critical zones
          </div>
        </div>

        <div className="rounded-xl border border-red-500/30 bg-[#0B1222] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>High / Critical Risk</span>
            <AlertOctagon className="h-4 w-4 text-red-400" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-red-400">{highRiskCount}</div>
          <div className="mt-1 text-[11px] text-slate-400">Immediate triage &amp; surge monitoring</div>
        </div>

        <div className="rounded-xl border border-amber-500/30 bg-[#0B1222] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Isolated Settlements</span>
            <ShieldAlert className="h-4 w-4 text-amber-400" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-amber-400">{isolatedCount}</div>
          <div className="mt-1 text-[11px] text-slate-400">Surface corridors severed or blocked</div>
        </div>

        <div className="rounded-xl border border-cyan-500/30 bg-[#0B1222] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Simulated Flood Alerts</span>
            <Waves className="h-4 w-4 text-cyan-400" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-cyan-300">{floodZones.length}</div>
          <div className="mt-1 text-[11px] text-slate-400">
            {floodZones.reduce((s, z) => s + z.areaSqKm, 0).toFixed(1)} km² demo extent
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Road Accessibility</span>
            <Route className="h-4 w-4 text-blue-400" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-white">
            {severedRoads} <span className="text-sm font-normal text-slate-400">/ {roads.length} severed</span>
          </div>
          <div className="mt-1 text-[11px] text-slate-400">NH-10 gorge corridor disrupted</div>
        </div>
      </div>

      {/* Main Grid: Map + Active Priorities */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-3">
        <div className="xl:col-span-2 rounded-xl border border-slate-800 bg-[#0B1222] overflow-hidden flex flex-col">
          <div className="flex items-center justify-between border-b border-slate-800 px-4 py-3">
            <div>
              <h2 className="text-sm font-bold text-white">Teesta Corridor Situation Map (Demo)</h2>
              <p className="text-[11px] text-slate-400">Click any settlement marker to inspect terrain, flood, and rescue telemetry</p>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('command-map')}
              className="inline-flex items-center gap-1 rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-2.5 py-1 text-xs font-semibold text-cyan-300 hover:bg-cyan-500/20"
            >
              <span>Full Command Map</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>
          <div className="h-[360px] w-full">
            <VarshaMap bounds={activeAOI.bounds} center={activeAOI.center} zoom={activeAOI.zoom}>
              <Polyline positions={RIVER_CHANNEL_COORDS} pathOptions={{ color: '#06B6D4', weight: 2.5, opacity: 0.7 }} />
              {floodZones.map((fz) => (
                <Polygon
                  key={fz.id}
                  positions={fz.coordinates}
                  pathOptions={{ color: '#38BDF8', fillColor: '#0284C7', fillOpacity: 0.35, weight: 1.5 }}
                />
              ))}
              {settlements.map((s) => (
                <CircleMarker
                  key={s.id}
                  center={[s.lat, s.lon]}
                  radius={s.priorityTier === 'CRITICAL' ? 8 : 6}
                  pathOptions={{
                    color: '#FFFFFF',
                    weight: 1.5,
                    fillColor: getTierHex(s.priorityTier),
                    fillOpacity: 0.9,
                  }}
                  eventHandlers={{ click: () => onSelectSettlement(s) }}
                >
                  <Popup>
                    <div className="text-xs">
                      <div className="font-bold">{s.name}</div>
                      <div>Tier: {s.priorityTier} • Elev: {s.elevationM}m</div>
                      <div>Status: {s.isolationStatus}</div>
                    </div>
                  </Popup>
                </CircleMarker>
              ))}
            </VarshaMap>
          </div>
        </div>

        {/* Active Response Priorities */}
        <div className="rounded-xl border border-slate-800 bg-[#0B1222] flex flex-col">
          <div className="flex items-center justify-between border-b border-slate-800 px-4 py-3">
            <h2 className="text-sm font-bold text-white">Top 5 Response Priorities</h2>
            <button
              type="button"
              onClick={() => onNavigate('priority')}
              className="text-xs font-semibold text-cyan-400 hover:text-cyan-300"
            >
              View Ranking →
            </button>
          </div>
          <div className="divide-y divide-slate-800/80 p-3 space-y-1">
            {topPriorities.map((s, idx) => {
              const score = computeWeightedPriority(s, DEFAULT_WEIGHTS);
              return (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => onSelectSettlement(s)}
                  className="flex w-full items-center justify-between rounded-lg px-2.5 py-2.5 text-left transition hover:bg-slate-800/60"
                >
                  <div className="min-w-0 pr-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-cyan-400">#{idx + 1}</span>
                      <span className="truncate text-xs font-semibold text-white">{s.name}</span>
                    </div>
                    <div className="mt-0.5 truncate text-[11px] text-slate-400">
                      {s.isolationStatus} • +{s.floodDepthM}m surge • {s.population.toLocaleString()} pop
                    </div>
                  </div>
                  <div className="flex shrink-0 flex-col items-end gap-1">
                    <span className={`rounded border px-1.5 py-0.5 text-[10px] font-mono font-bold ${getTierBadgeClass(s.priorityTier)}`}>
                      {score}/100
                    </span>
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Bottom Row: Risk Chart + River Forecast + Recent Activity */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300">
              Risk Tier Distribution
            </h3>
            <span className="text-[10px] font-mono text-amber-300">DEMO DATA</span>
          </div>
          <div className="h-48">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={riskChartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="tier" stroke="#94A3B8" fontSize={11} />
                <YAxis stroke="#94A3B8" fontSize={11} allowDecimals={false} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0B1222', borderColor: '#334155', fontSize: 12 }}
                />
                <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                  {riskChartData.map((entry) => (
                    <Cell key={entry.tier} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4">
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-1.5">
              <Activity className="h-4 w-4 text-cyan-400" />
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300">
                GloFAS Forecast ({primaryGauge?.name.split(' ')[0]})
              </h3>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('glofas')}
              className="text-[11px] font-semibold text-cyan-400 hover:underline"
            >
              Details →
            </button>
          </div>
          <div className="h-48">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={primaryGauge?.series || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="day" stroke="#94A3B8" fontSize={10} />
                <YAxis stroke="#94A3B8" fontSize={10} />
                <Tooltip contentStyle={{ backgroundColor: '#0B1222', borderColor: '#334155', fontSize: 11 }} />
                <Area
                  type="monotone"
                  dataKey="dischargeM3s"
                  stroke="#00E5FF"
                  fill="#00E5FF"
                  fillOpacity={0.2}
                  strokeWidth={2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300">
              Recent Intelligence Activity
            </h3>
            <span className="text-[10px] font-mono text-slate-400">SIMULATED LOG</span>
          </div>
          <div className="space-y-2.5">
            {RECENT_ACTIVITY.map((evt) => (
              <div key={evt.id} className="rounded-lg border border-slate-800/90 bg-[#0D1528] p-2.5 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[10px] font-semibold text-cyan-300">{evt.module}</span>
                  <span className="font-mono text-[10px] text-slate-500">{evt.timestamp}</span>
                </div>
                <p className="mt-1 text-[11px] leading-snug text-slate-300">{evt.message}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
