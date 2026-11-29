import { AOIId, RiskTier, Settlement } from '../types';

export interface PriorityWeights {
  isolation: number;
  flood: number;
  nightlight: number;
  population: number;
}

export const DEFAULT_WEIGHTS: PriorityWeights = {
  isolation: 35,
  flood: 30,
  nightlight: 20,
  population: 15,
};

export function filterByAOI<T extends { aoi: string }>(items: T[], aoi: AOIId): T[] {
  if (aoi === 'teesta_full') return items;
  return items.filter((item) => item.aoi === aoi || item.aoi === 'teesta_full');
}

export function computeWeightedPriority(s: Settlement, weights: PriorityWeights): number {
  const total = weights.isolation + weights.flood + weights.nightlight + weights.population;
  const safeTotal = total > 0 ? total : 100;
  const popNorm = Math.min(100, Math.round((Math.log10(Math.max(1000, s.population)) - 3) * 38));
  const score =
    (s.isolationScore * weights.isolation +
      s.floodRiskScore * weights.flood +
      s.nightlightDropPct * weights.nightlight +
      popNorm * weights.population) /
    safeTotal;
  return Math.round(score);
}

export function getTierFromScore(score: number): RiskTier {
  if (score >= 78) return 'CRITICAL';
  if (score >= 60) return 'HIGH';
  if (score >= 38) return 'MODERATE';
  return 'LOW';
}

export function getTierBadgeClass(tier: RiskTier): string {
  switch (tier) {
    case 'CRITICAL':
      return 'bg-red-500/15 text-red-400 border-red-500/40';
    case 'HIGH':
      return 'bg-amber-500/15 text-amber-400 border-amber-500/40';
    case 'MODERATE':
      return 'bg-cyan-500/15 text-cyan-300 border-cyan-500/40';
    case 'LOW':
      return 'bg-emerald-500/15 text-emerald-400 border-emerald-500/40';
  }
}

export function getTierHex(tier: RiskTier): string {
  switch (tier) {
    case 'CRITICAL':
      return '#EF4444';
    case 'HIGH':
      return '#F59E0B';
    case 'MODERATE':
      return '#06B6D4';
    case 'LOW':
      return '#10B981';
  }
}
