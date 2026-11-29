import React, { useState } from 'react';
import {
  Area,
  ComposedChart,
  CartesianGrid,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { GloFASStation } from '../types';
import { getTierBadgeClass } from '../utils/scoring';
import { Activity, AlertTriangle } from 'lucide-react';

interface GloFASPageProps {
  stations: GloFASStation[];
}

export const GloFASPage: React.FC<GloFASPageProps> = ({ stations }) => {
  const [selectedId, setSelectedId] = useState<string>(stations[0]?.id || '');
  const station = stations.find((s) => s.id === selectedId) || stations[0];

  if (!station) return null;

  return (
    <div className="space-y-5 p-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-[#0B1222] p-4">
        <div>
          <div className="flex items-center gap-2">
            <Activity className="h-5 w-5 text-cyan-400" />
            <h1 className="text-base font-bold text-white">GloFAS River Discharge Intelligence (Simulated Demo)</h1>
            <span className="rounded border border-amber-500/40 bg-amber-500/10 px-2 py-0.5 text-[10px] font-mono text-amber-300">
              DEMO HYDROGRAPH — NOT LIVE TELEMETRY
            </span>
          </div>
          <p className="mt-1 text-xs text-slate-400">
            15-day hydrological window comparing historical baseline (D-4 to Today) vs. 10-day ensemble forecast (D+1 to D+10).
          </p>
        </div>

        <select
          value={station.id}
          onChange={(e) => setSelectedId(e.target.value)}
          className="rounded-lg border border-slate-700 bg-[#0D1528] px-3 py-1.5 text-xs text-slate-100 outline-none"
        >
          {stations.map((st) => (
            <option key={st.id} value={st.id}>
              {st.name}
            </option>
          ))}
        </select>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4">
          <div className="text-xs text-slate-400">Current Discharge (Today)</div>
          <div className="mt-1 font-mono text-2xl font-bold text-white">
            {station.currentDischargeM3s.toLocaleString()} <span className="text-xs text-slate-400">m³/s</span>
          </div>
        </div>
        <div className="rounded-xl border border-red-500/30 bg-[#0B1222] p-4">
          <div className="text-xs text-slate-400">Peak 10-Day Forecast</div>
          <div className="mt-1 font-mono text-2xl font-bold text-red-400">
            {station.peakForecastM3s.toLocaleString()} <span className="text-xs text-slate-400">m³/s</span>
          </div>
        </div>
        <div className="rounded-xl border border-amber-500/30 bg-[#0B1222] p-4">
          <div className="text-xs text-slate-400">5-Year Return Threshold</div>
          <div className="mt-1 font-mono text-2xl font-bold text-amber-300">
            {station.threshold5Yr.toLocaleString()} <span className="text-xs text-slate-400">m³/s</span>
          </div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Alert Category</span>
            <AlertTriangle className="h-4 w-4 text-red-400" />
          </div>
          <div className="mt-2">
            <span className={`rounded border px-2.5 py-1 text-xs font-mono font-bold ${getTierBadgeClass(station.alertLevel)}`}>
              {station.alertLevel} WARNING
            </span>
          </div>
        </div>
      </div>

      {/* Hydrograph */}
      <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-bold text-white">{station.name} — Discharge Hydrograph (m³/s)</h2>
          <div className="flex items-center gap-4 text-[11px] font-mono text-slate-400">
            <span>2-Yr: {station.threshold2Yr}</span>
            <span className="text-amber-300">5-Yr: {station.threshold5Yr}</span>
            <span className="text-red-400">20-Yr: {station.threshold20Yr}</span>
          </div>
        </div>

        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={station.series}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
              <XAxis dataKey="day" stroke="#94A3B8" fontSize={11} />
              <YAxis stroke="#94A3B8" fontSize={11} unit=" m³/s" />
              <Tooltip
                contentStyle={{ backgroundColor: '#0B1222', borderColor: '#334155', fontSize: 12 }}
              />
              <ReferenceLine x="Today" stroke="#94A3B8" strokeDasharray="4 4" label={{ value: 'Forecast Start', fill: '#CBD5E1', fontSize: 10 }} />
              <ReferenceLine y={station.threshold2Yr} stroke="#06B6D4" strokeDasharray="3 3" />
              <ReferenceLine y={station.threshold5Yr} stroke="#F59E0B" strokeDasharray="4 4" />
              <ReferenceLine y={station.threshold20Yr} stroke="#EF4444" strokeDasharray="4 4" />
              <Area
                type="monotone"
                dataKey="ensembleMaxM3s"
                stroke="none"
                fill="#00E5FF"
                fillOpacity={0.12}
                name="Ensemble Upper"
              />
              <Line
                type="monotone"
                dataKey="dischargeM3s"
                stroke="#00E5FF"
                strokeWidth={2.5}
                dot={{ r: 3 }}
                name="Median Discharge (m³/s)"
              />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
};
