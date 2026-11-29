import React, { useMemo, useState } from 'react';
import { RiskTier, Settlement } from '../types';
import {
  computeWeightedPriority,
  DEFAULT_WEIGHTS,
  getTierBadgeClass,
  getTierFromScore,
  PriorityWeights,
} from '../utils/scoring';
import { ArrowUpDown, Info, ListOrdered, RotateCcw } from 'lucide-react';

interface PriorityRankingPageProps {
  settlements: Settlement[];
  weights: PriorityWeights;
  onChangeWeights: (w: PriorityWeights) => void;
  onSelectSettlement: (s: Settlement) => void;
}

export const PriorityRankingPage: React.FC<PriorityRankingPageProps> = ({
  settlements,
  weights,
  onChangeWeights,
  onSelectSettlement,
}) => {
  const [tierFilter, setTierFilter] = useState<'ALL' | RiskTier>('ALL');
  const [sortBy, setSortBy] = useState<'score' | 'population' | 'flood' | 'isolation'>('score');
  const [sortAsc, setSortAsc] = useState(false);

  const ranked = useMemo(() => {
    const withScores = settlements.map((s) => {
      const score = computeWeightedPriority(s, weights);
      const dynamicTier = getTierFromScore(score);
      return { settlement: s, score, dynamicTier };
    });

    const filtered = withScores.filter(
      (item) => tierFilter === 'ALL' || item.dynamicTier === tierFilter
    );

    filtered.sort((a, b) => {
      const valA =
        sortBy === 'score'
          ? a.score
          : sortBy === 'population'
          ? a.settlement.population
          : sortBy === 'flood'
          ? a.settlement.floodRiskScore
          : a.settlement.isolationScore;
      const valB =
        sortBy === 'score'
          ? b.score
          : sortBy === 'population'
          ? b.settlement.population
          : sortBy === 'flood'
          ? b.settlement.floodRiskScore
          : b.settlement.isolationScore;
      return sortAsc ? valA - valB : valB - valA;
    });

    return filtered;
  }, [settlements, weights, tierFilter, sortBy, sortAsc]);

  const totalW = weights.isolation + weights.flood + weights.nightlight + weights.population || 1;

  return (
    <div className="space-y-5 p-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-[#0B1222] p-4">
        <div>
          <div className="flex items-center gap-2">
            <ListOrdered className="h-5 w-5 text-cyan-400" />
            <h1 className="text-base font-bold text-white">Emergency Priority Ranking (Demo Weighted Model)</h1>
          </div>
          <p className="mt-1 text-xs text-slate-400">
            Adjust multi-criteria weights below to dynamically re-rank settlements. Click any row to open the full detail drawer.
          </p>
        </div>
        <button
          type="button"
          onClick={() => onChangeWeights(DEFAULT_WEIGHTS)}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-[#0D1528] px-3 py-1.5 text-xs font-semibold text-slate-300 hover:text-white"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          Reset Weights (35/30/20/15)
        </button>
      </div>

      {/* Weight Sliders + Methodology */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2 grid grid-cols-1 gap-3 sm:grid-cols-2 rounded-xl border border-slate-800 bg-[#0B1222] p-4">
          {[
            { key: 'isolation' as const, label: 'Road Isolation Weight', color: 'accent-amber-400' },
            { key: 'flood' as const, label: 'Flood Risk Weight', color: 'accent-cyan-400' },
            { key: 'nightlight' as const, label: 'VIIRS Outage Weight', color: 'accent-purple-400' },
            { key: 'population' as const, label: 'Population Exposure Weight', color: 'accent-emerald-400' },
          ].map((item) => {
            const pct = Math.round((weights[item.key] / totalW) * 100);
            return (
              <div key={item.key} className="rounded-lg border border-slate-800 bg-[#0D1528] p-3 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-medium text-slate-200">{item.label}</span>
                  <span className="font-mono font-bold text-cyan-300">{pct}%</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={60}
                  step={5}
                  value={weights[item.key]}
                  onChange={(e) =>
                    onChangeWeights({ ...weights, [item.key]: Number(e.target.value) })
                  }
                  className={`mt-2 w-full ${item.color}`}
                />
              </div>
            );
          })}
        </div>

        <div className="rounded-xl border border-cyan-500/25 bg-[#0B1222] p-4 text-xs space-y-2">
          <div className="flex items-center gap-1.5 font-bold text-cyan-300">
            <Info className="h-4 w-4" />
            <span>Demo Scoring Methodology</span>
          </div>
          <p className="leading-relaxed text-slate-300">
            Scores combine normalized 0–100 indicators for road isolation, simulated SAR/terrain flood risk, VIIRS radiance drop, and log-scaled population exposure. Confidence scores reflect data completeness independently of risk.
          </p>
        </div>
      </div>

      {/* Filter & Table */}
      <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4 space-y-3 overflow-x-auto">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex gap-1.5">
            {(['ALL', 'CRITICAL', 'HIGH', 'MODERATE', 'LOW'] as const).map((t) => (
              <button
                key={t}
                type="button"
                onClick={() => setTierFilter(t)}
                className={`rounded-lg border px-2.5 py-1 text-xs font-semibold ${
                  tierFilter === t
                    ? 'border-cyan-500/60 bg-cyan-500/15 text-cyan-300'
                    : 'border-slate-700 bg-[#0D1528] text-slate-400'
                }`}
              >
                {t}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-2 text-xs">
            <span className="text-slate-400">Sort by:</span>
            {(['score', 'population', 'flood', 'isolation'] as const).map((col) => (
              <button
                key={col}
                type="button"
                onClick={() => {
                  if (sortBy === col) setSortAsc(!sortAsc);
                  else {
                    setSortBy(col);
                    setSortAsc(false);
                  }
                }}
                className={`inline-flex items-center gap-1 rounded border px-2 py-1 text-[11px] capitalize ${
                  sortBy === col
                    ? 'border-cyan-500/50 bg-cyan-500/10 text-cyan-300'
                    : 'border-slate-700 text-slate-400'
                }`}
              >
                <span>{col}</span>
                <ArrowUpDown className="h-3 w-3" />
              </button>
            ))}
          </div>
        </div>

        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-800 text-[10px] font-mono uppercase text-slate-400">
              <th className="py-2 pr-3">Rank</th>
              <th className="py-2 pr-3">Settlement</th>
              <th className="py-2 pr-3">Population</th>
              <th className="py-2 pr-3">Isolation</th>
              <th className="py-2 pr-3">Flood Risk</th>
              <th className="py-2 pr-3">VIIRS Drop</th>
              <th className="py-2 pr-3">Confidence</th>
              <th className="py-2 pr-3">Score</th>
              <th className="py-2 pr-3">Tier</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70">
            {ranked.map(({ settlement: s, score, dynamicTier }, idx) => (
              <tr
                key={s.id}
                onClick={() => onSelectSettlement(s)}
                className="cursor-pointer hover:bg-slate-800/50"
              >
                <td className="py-2.5 pr-3 font-mono font-bold text-cyan-400">#{idx + 1}</td>
                <td className="py-2.5 pr-3">
                  <div className="font-semibold text-white">{s.name}</div>
                  <div className="text-[10px] text-slate-400">{s.district}</div>
                </td>
                <td className="py-2.5 pr-3 font-mono text-slate-200">{s.population.toLocaleString()}</td>
                <td className="py-2.5 pr-3 font-mono text-amber-300">{s.isolationScore}/100</td>
                <td className="py-2.5 pr-3 font-mono text-cyan-300">{s.floodRiskScore}/100</td>
                <td className="py-2.5 pr-3 font-mono text-purple-300">-{s.nightlightDropPct}%</td>
                <td className="py-2.5 pr-3 font-mono text-emerald-400">{s.confidenceScore}%</td>
                <td className="py-2.5 pr-3 font-mono font-bold text-white">{score}</td>
                <td className="py-2.5 pr-3">
                  <span className={`rounded border px-2 py-0.5 text-[10px] font-mono font-bold ${getTierBadgeClass(dynamicTier)}`}>
                    {dynamicTier}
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
