import React, { useState } from 'react';
import { CircleMarker, Popup, Tooltip } from 'react-leaflet';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip as RechartsTooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AOIPreset, NightlightRecord } from '../types';
import { VIIRS_METADATA } from '../data/nightlight';
import { getTierBadgeClass, getTierHex } from '../utils/scoring';
import { VarshaMap } from '../components/VarshaMap';
import { Moon, ZapOff } from 'lucide-react';

interface NightlightPageProps {
  activeAOI: AOIPreset;
  records: NightlightRecord[];
}

export const NightlightPage: React.FC<NightlightPageProps> = ({ activeAOI, records }) => {
  const [viewMode, setViewMode] = useState<'post' | 'pre'>('post');

  const totalAffectedPop = records.reduce((a, b) => a + b.estimatedAffectedPop, 0);
  const criticalOutages = records.filter((r) => r.severity === 'CRITICAL').length;

  return (
    <div className="space-y-5 p-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-[#0B1222] p-4">
        <div>
          <div className="flex items-center gap-2">
            <Moon className="h-5 w-5 text-purple-400" />
            <h1 className="text-base font-bold text-white">Night-Light Outage Intelligence (Simulated VIIRS Demo)</h1>
            <span className="rounded border border-amber-500/40 bg-amber-500/10 px-2 py-0.5 text-[10px] font-mono text-amber-300">
              SIMULATED VIIRS VNP46A2 DATA
            </span>
          </div>
          <p className="mt-1 text-xs text-slate-400">
            {VIIRS_METADATA.product} • {VIIRS_METADATA.resolutionM}m Grid • {VIIRS_METADATA.lunarPhase} ({VIIRS_METADATA.lunarIlluminationPct}%)
          </p>
        </div>

        <div className="flex gap-1.5">
          <button
            type="button"
            onClick={() => setViewMode('pre')}
            className={`rounded-lg border px-3 py-1.5 text-xs font-semibold ${
              viewMode === 'pre'
                ? 'border-cyan-500/60 bg-cyan-500/15 text-cyan-300'
                : 'border-slate-700 bg-[#0D1528] text-slate-300'
            }`}
          >
            Pre-Event Baseline
          </button>
          <button
            type="button"
            onClick={() => setViewMode('post')}
            className={`rounded-lg border px-3 py-1.5 text-xs font-semibold ${
              viewMode === 'post'
                ? 'border-purple-500/60 bg-purple-500/15 text-purple-300'
                : 'border-slate-700 bg-[#0D1528] text-slate-300'
            }`}
          >
            Post-Event Outage Anomaly
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-3">
        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4">
          <div className="text-xs text-slate-400">Critical Outage Settlements (≥70% Drop)</div>
          <div className="mt-1 font-mono text-2xl font-bold text-red-400">{criticalOutages}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4">
          <div className="text-xs text-slate-400">Est. Population Impacted (Demo)</div>
          <div className="mt-1 font-mono text-2xl font-bold text-amber-300">
            {totalAffectedPop.toLocaleString()}
          </div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Pre vs. Post Pass</span>
            <ZapOff className="h-4 w-4 text-purple-400" />
          </div>
          <div className="mt-1 font-mono text-xs text-slate-200">{VIIRS_METADATA.postPass}</div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-[#0B1222] overflow-hidden">
          <div className="border-b border-slate-800 px-4 py-3 text-xs font-bold text-white">
            {viewMode === 'pre' ? 'Pre-Event Baseline Radiance (nW/cm²/sr)' : 'Post-Event Outage Drop Spatial View'}
          </div>
          <div className="h-[340px] w-full">
            <VarshaMap bounds={activeAOI.bounds} center={activeAOI.center} zoom={activeAOI.zoom}>
              {records.map((r) => (
                <CircleMarker
                  key={r.settlementId}
                  center={[r.lat, r.lon]}
                  radius={viewMode === 'pre' ? Math.max(5, Math.min(14, r.preRadianceNW / 3)) : Math.max(6, r.dropPct / 8)}
                  pathOptions={{
                    color: '#FFFFFF',
                    weight: 1,
                    fillColor: viewMode === 'pre' ? '#FACC15' : getTierHex(r.severity),
                    fillOpacity: 0.85,
                  }}
                >
                  <Tooltip className="varsha-tooltip">
                    {r.settlementName}: {viewMode === 'pre' ? `${r.preRadianceNW} nW` : `-${r.dropPct}%`}
                  </Tooltip>
                  <Popup>
                    <div className="text-xs">
                      <div className="font-bold">{r.settlementName}</div>
                      <div>Pre: {r.preRadianceNW} nW → Post: {r.postRadianceNW} nW</div>
                      <div>Drop: -{r.dropPct}% • Quality: {r.qualityFlag}</div>
                    </div>
                  </Popup>
                </CircleMarker>
              ))}
            </VarshaMap>
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4">
          <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-300">
            Pre vs. Post Night-Light Radiance (nW/cm²/sr)
          </h3>
          <div className="h-[310px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={records.slice(0, 8)}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="settlementName" stroke="#94A3B8" fontSize={10} />
                <YAxis stroke="#94A3B8" fontSize={10} />
                <RechartsTooltip contentStyle={{ backgroundColor: '#0B1222', borderColor: '#334155', fontSize: 11 }} />
                <Legend />
                <Bar dataKey="preRadianceNW" name="Pre-Event" fill="#FACC15" radius={[3, 3, 0, 0]} />
                <Bar dataKey="postRadianceNW" name="Post-Event" fill="#A855F7" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4 overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-800 text-[10px] font-mono uppercase text-slate-400">
              <th className="py-2 pr-3">Settlement</th>
              <th className="py-2 pr-3">Pre Radiance</th>
              <th className="py-2 pr-3">Post Radiance</th>
              <th className="py-2 pr-3">Drop %</th>
              <th className="py-2 pr-3">Cloud / Quality</th>
              <th className="py-2 pr-3">Severity</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70">
            {records.map((r) => (
              <tr key={r.settlementId}>
                <td className="py-2 pr-3 font-semibold text-white">{r.settlementName}</td>
                <td className="py-2 pr-3 font-mono text-amber-300">{r.preRadianceNW} nW</td>
                <td className="py-2 pr-3 font-mono text-purple-300">{r.postRadianceNW} nW</td>
                <td className="py-2 pr-3 font-mono font-bold text-red-400">-{r.dropPct}%</td>
                <td className="py-2 pr-3 font-mono text-slate-300">{r.cloudCoverPct}% ({r.qualityFlag})</td>
                <td className="py-2 pr-3">
                  <span className={`rounded border px-2 py-0.5 text-[10px] font-mono font-bold ${getTierBadgeClass(r.severity)}`}>
                    {r.severity}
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
