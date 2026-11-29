import React, { useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AOIPreset, GloFASStation, HLZSite, RoadCorridor, Settlement } from '../types';
import { FLOOD_SCENARIO_STATS } from '../data/flood';
import { computeWeightedPriority, getTierBadgeClass, PriorityWeights } from '../utils/scoring';
import { generateSitrepPDF } from '../utils/pdfExport';
import { CheckCircle2, FileDown, FileText } from 'lucide-react';

interface SitrepPageProps {
  activeAOI: AOIPreset;
  settlements: Settlement[];
  roads: RoadCorridor[];
  hlzs: HLZSite[];
  glofasStations: GloFASStation[];
  weights: PriorityWeights;
}

const DEFAULT_RECOMMENDATIONS = [
  'Authorize immediate rotorcraft air-bridge sorties from Gangtok & Kalimpong HLZs to Singtam, Teesta Bazar, and Chungthang.',
  'Maintain NH-10 Sevoke–Singtam road closure; route light relief convoys via Lava–Algarah–Kalimpong Ridge bypass.',
  'Pre-position high-clearance pumps and medical teams at Jalpaiguri Plains as GloFAS forecast approaches 5-year threshold.',
  'Verify power grid isolation in settlements with >70% simulated VIIRS radiance drop before restoring feeders.',
];

export const SitrepPage: React.FC<SitrepPageProps> = ({
  activeAOI,
  settlements,
  roads,
  hlzs,
  glofasStations,
  weights,
}) => {
  const [scenarioRiseM, setScenarioRiseM] = useState<number>(6);
  const [recommendations, setRecommendations] = useState<string[]>(DEFAULT_RECOMMENDATIONS);
  const [newRec, setNewRec] = useState('');
  const [lastExportedFile, setLastExportedFile] = useState<string | null>(null);

  const activeScenario = FLOOD_SCENARIO_STATS.reduce((prev, curr) =>
    Math.abs(curr.riseM - scenarioRiseM) < Math.abs(prev.riseM - scenarioRiseM) ? curr : prev
  );

  const sortedSettlements = [...settlements].sort(
    (a, b) => computeWeightedPriority(b, weights) - computeWeightedPriority(a, weights)
  );

  const handleDownloadPDF = () => {
    const file = generateSitrepPDF({
      aoi: activeAOI,
      settlements: sortedSettlements,
      roads,
      hlzs,
      glofasStations,
      weights,
      scenarioRiseM,
      submergedSqKm: activeScenario.submergedSqKm,
      recommendations,
    });
    setLastExportedFile(file);
  };

  return (
    <div className="space-y-5 p-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-cyan-500/35 bg-[#0B1222] p-4">
        <div>
          <div className="flex items-center gap-2">
            <FileText className="h-5 w-5 text-cyan-400" />
            <h1 className="text-base font-bold text-white">SITREP Report Center (Browser PDF Export)</h1>
            <span className="rounded border border-amber-500/40 bg-amber-500/10 px-2 py-0.5 text-[10px] font-mono text-amber-300">
              DEMO REPORT GENERATOR
            </span>
          </div>
          <p className="mt-1 text-xs text-slate-400">
            Compiles active AOI ({activeAOI.shortName}), weighted priority rankings, road isolation, GloFAS forecast, and HLZs into a downloadable PDF.
          </p>
        </div>

        <button
          type="button"
          onClick={handleDownloadPDF}
          className="inline-flex items-center gap-2 rounded-lg border border-cyan-400/60 bg-cyan-500/20 px-4 py-2 text-xs font-bold text-cyan-200 transition hover:bg-cyan-500/30"
        >
          <FileDown className="h-4 w-4" />
          <span>Download SITREP PDF</span>
        </button>
      </div>

      {lastExportedFile && (
        <div className="flex items-center gap-2 rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-300">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>
            Exported <strong className="font-mono">{lastExportedFile}</strong> directly from browser state.
          </span>
        </div>
      )}

      {/* Scenario Selector + Summary */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4 space-y-3 text-xs">
          <div className="font-bold text-white">Report Parameters</div>
          <div>
            <label className="text-slate-400">Included Flood Scenario:</label>
            <select
              value={scenarioRiseM}
              onChange={(e) => setScenarioRiseM(Number(e.target.value))}
              className="mt-1.5 w-full rounded-lg border border-slate-700 bg-[#0D1528] px-3 py-2 text-slate-100 outline-none"
            >
              {FLOOD_SCENARIO_STATS.map((sc) => (
                <option key={sc.riseM} value={sc.riseM}>
                  {sc.label} — {sc.submergedSqKm} km²
                </option>
              ))}
            </select>
          </div>
          <div className="rounded-lg border border-slate-800 bg-[#0D1528] p-3 space-y-1">
            <div className="flex justify-between"><span className="text-slate-400">AOI:</span><span className="text-white font-semibold">{activeAOI.shortName}</span></div>
            <div className="flex justify-between"><span className="text-slate-400">Settlements:</span><span className="font-mono text-white">{sortedSettlements.length}</span></div>
            <div className="flex justify-between"><span className="text-slate-400">Isolated:</span><span className="font-mono text-red-400">{sortedSettlements.filter((s) => s.isolationStatus === 'ISOLATED').length}</span></div>
            <div className="flex justify-between"><span className="text-slate-400">Primary HLZs:</span><span className="font-mono text-emerald-400">{hlzs.filter((h) => h.status === 'PRIMARY_READY').length}</span></div>
          </div>
        </div>

        <div className="lg:col-span-2 rounded-xl border border-slate-800 bg-[#0B1222] p-4">
          <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-300">
            Top Priority Scores Included in SITREP
          </h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={sortedSettlements.slice(0, 6).map((s) => ({
                  name: s.shortName,
                  score: computeWeightedPriority(s, weights),
                }))}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="name" stroke="#94A3B8" fontSize={11} />
                <YAxis stroke="#94A3B8" fontSize={11} domain={[0, 100]} />
                <Tooltip contentStyle={{ backgroundColor: '#0B1222', borderColor: '#334155', fontSize: 11 }} />
                <Bar dataKey="score" fill="#00E5FF" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Recommendations Editor + Preview Table */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4 space-y-3 text-xs">
          <h3 className="font-bold uppercase tracking-wider text-slate-300">
            Operational Recommendations (Editable for PDF)
          </h3>
          <ul className="space-y-2">
            {recommendations.map((rec, idx) => (
              <li key={idx} className="flex items-start justify-between gap-2 rounded-lg border border-slate-800 bg-[#0D1528] p-2.5">
                <span className="text-slate-200">{idx + 1}. {rec}</span>
                <button
                  type="button"
                  onClick={() => setRecommendations(recommendations.filter((_, i) => i !== idx))}
                  className="text-[10px] font-mono text-red-400 hover:underline shrink-0"
                >
                  Remove
                </button>
              </li>
            ))}
          </ul>
          <div className="flex gap-2">
            <input
              type="text"
              value={newRec}
              onChange={(e) => setNewRec(e.target.value)}
              placeholder="Add custom recommendation..."
              className="flex-1 rounded-lg border border-slate-700 bg-[#0D1528] px-3 py-1.5 text-slate-100 outline-none"
            />
            <button
              type="button"
              onClick={() => {
                if (newRec.trim()) {
                  setRecommendations([...recommendations, newRec.trim()]);
                  setNewRec('');
                }
              }}
              className="rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-3 py-1.5 font-semibold text-cyan-300"
            >
              Add
            </button>
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4 overflow-x-auto">
          <h3 className="mb-3 text-xs font-bold uppercase tracking-wider text-slate-300">
            Priority Triage Preview
          </h3>
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-[10px] font-mono uppercase text-slate-400">
                <th className="py-2 pr-2">Settlement</th>
                <th className="py-2 pr-2">Score</th>
                <th className="py-2 pr-2">Status</th>
                <th className="py-2 pr-2">Tier</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {sortedSettlements.slice(0, 6).map((s) => (
                <tr key={s.id}>
                  <td className="py-2 pr-2 font-semibold text-white">{s.name}</td>
                  <td className="py-2 pr-2 font-mono text-cyan-300">{computeWeightedPriority(s, weights)}/100</td>
                  <td className="py-2 pr-2 font-mono text-slate-300">{s.isolationStatus}</td>
                  <td className="py-2 pr-2">
                    <span className={`rounded border px-1.5 py-0.5 text-[10px] font-mono ${getTierBadgeClass(s.priorityTier)}`}>
                      {s.priorityTier}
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
