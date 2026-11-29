import { NightlightRecord } from '../types';
import { SETTLEMENTS } from './settlements';

export const NIGHTLIGHT_RECORDS: NightlightRecord[] = SETTLEMENTS.map((s) => {
  const baseRadiance =
    s.id === 'siliguri' ? 42.8
    : s.id === 'gangtok' ? 31.4
    : s.id === 'jalpaiguri' ? 26.5
    : s.id === 'kalimpong' ? 18.2
    : s.id === 'singtam' ? 14.6
    : s.id === 'rangpo' ? 16.1
    : s.id === 'bagrakote' ? 9.8
    : s.id === 'mangan' ? 8.4
    : s.id === 'teesta_bazar' ? 7.2
    : s.id === 'chungthang' ? 6.5
    : 5.8;

  const postRadiance = Number((baseRadiance * (1 - s.nightlightDropPct / 100)).toFixed(2));
  const severity =
    s.nightlightDropPct >= 70 ? 'CRITICAL'
    : s.nightlightDropPct >= 45 ? 'HIGH'
    : s.nightlightDropPct >= 20 ? 'MODERATE'
    : 'LOW';

  const qualityFlag =
    s.id === 'mangan' || s.id === 'chungthang' ? 'PARTIAL_CLOUD' : 'HIGH_QUALITY';

  return {
    settlementId: s.id,
    settlementName: s.name,
    aoi: s.aoi,
    lat: s.lat,
    lon: s.lon,
    preRadianceNW: baseRadiance,
    postRadianceNW: postRadiance,
    dropPct: s.nightlightDropPct,
    cloudCoverPct: qualityFlag === 'PARTIAL_CLOUD' ? 28 : 6,
    qualityFlag,
    severity,
    estimatedAffectedPop: Math.round(s.population * (s.nightlightDropPct / 100)),
  };
});

export const VIIRS_METADATA = {
  product: 'NASA Black Marble VNP46A2 (Simulated Demo Composite)',
  resolutionM: 500,
  preWindow: '2023-09-15 to 2023-09-29 (14-day cloud-free baseline)',
  postPass: '2023-10-06 01:42 UTC (Suomi-NPP DNB)',
  lunarIlluminationPct: 18.4,
  lunarPhase: 'Waning Crescent (Optimal Low-Glare Window)',
};
