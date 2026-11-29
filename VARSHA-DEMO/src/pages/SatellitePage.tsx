import React, { useState } from 'react';
import { Polygon, Polyline } from 'react-leaflet';
import { AOIPreset, SatelliteScene } from '../types';
import { RIVER_CHANNEL_COORDS } from '../data/settlements';
import { VarshaMap } from '../components/VarshaMap';
import { Calendar, Satellite } from 'lucide-react';

interface SatellitePageProps {
  activeAOI: AOIPreset;
  scenes: SatelliteScene[];
}

export const SatellitePage: React.FC<SatellitePageProps> = ({ activeAOI, scenes }) => {
  const [selectedYear, setSelectedYear] = useState<number | 'ALL'>('ALL');
  const [slotIds, setSlotIds] = useState<[string, string, string, string]>([
    scenes[0]?.id || '',
    scenes[1]?.id || '',
    scenes[2]?.id || '',
    scenes[3]?.id || '',
  ]);

  const filteredScenes =
    selectedYear === 'ALL' ? scenes : scenes.filter((s) => s.year === selectedYear);

  const years = Array.from(new Set(scenes.map((s) => s.year))).sort();

  return (
    <div className="space-y-5 p-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-[#0B1222] p-4">
        <div>
          <div className="flex items-center gap-2">
            <Satellite className="h-5 w-5 text-cyan-400" />
            <h1 className="text-base font-bold text-white">4-Grid Historical Satellite Surveillance (Demo)</h1>
            <span className="rounded border border-amber-500/40 bg-amber-500/10 px-2 py-0.5 text-[10px] font-mono text-amber-300">
              DEMO SCENE ARCHIVE — NOT LIVE STAC
            </span>
          </div>
          <p className="mt-1 text-xs text-slate-400">
            Synchronized multi-temporal comparison across Sentinel-2 optical, Sentinel-1 C-SAR, and VIIRS DNB passes.
          </p>
        </div>

        <div className="flex items-center gap-2 text-xs">
          <Calendar className="h-4 w-4 text-cyan-400" />
          <select
            value={selectedYear}
            onChange={(e) => setSelectedYear(e.target.value === 'ALL' ? 'ALL' : Number(e.target.value))}
            className="rounded-lg border border-slate-700 bg-[#0D1528] px-3 py-1.5 text-slate-100 outline-none"
          >
            <option value="ALL">All Years (2022–2026)</option>
            {years.map((y) => (
              <option key={y} value={y}>
                Year {y}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* 4-Grid Comparison */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {slotIds.map((sceneId, idx) => {
          const scene = scenes.find((s) => s.id === sceneId) || scenes[0];
          if (!scene) return null;
          return (
            <div key={idx} className="rounded-xl border border-slate-800 bg-[#0B1222] overflow-hidden">
              <div className="flex items-center justify-between border-b border-slate-800 px-3.5 py-2.5 gap-2">
                <span className="font-mono text-xs font-bold text-cyan-300">Viewport #{idx + 1}</span>
                <select
                  value={scene.id}
                  onChange={(e) => {
                    const next = [...slotIds] as [string, string, string, string];
                    next[idx] = e.target.value;
                    setSlotIds(next);
                  }}
                  className="rounded border border-slate-700 bg-[#0D1528] px-2 py-1 text-[11px] text-slate-100 outline-none"
                >
                  {scenes.map((sc) => (
                    <option key={sc.id} value={sc.id}>
                      {sc.passDate} • {sc.sensor}
                    </option>
                  ))}
                </select>
              </div>

              <div className="h-48 w-full">
                <VarshaMap
                  basemap={scene.sensor === 'Sentinel-2 L2A' ? 'satellite' : 'dark'}
                  bounds={activeAOI.bounds}
                  center={activeAOI.center}
                  zoom={activeAOI.zoom}
                >
                  <Polyline positions={RIVER_CHANNEL_COORDS} pathOptions={{ color: '#06B6D4', weight: 2.5 }} />
                  <Polygon
                    positions={scene.footprint}
                    pathOptions={{ color: scene.accentColor, fillColor: scene.accentColor, fillOpacity: 0.14, weight: 2 }}
                  />
                </VarshaMap>
              </div>

              <div className="border-t border-slate-800 bg-[#0D1528] p-3 text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-mono font-bold text-white">{scene.id}</span>
                  <span className="font-mono text-[10px] text-amber-300">
                    Cloud: {scene.cloudCoverPct}% • {scene.resolutionM}m
                  </span>
                </div>
                <div className="text-[11px] text-slate-300">{scene.changeSummary}</div>
                <div className="font-mono text-[10px] text-cyan-300">
                  {scene.bandMode} • Water Gain: +{scene.waterGainPct}%
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Scene Cards */}
      <div className="rounded-xl border border-slate-800 bg-[#0B1222] p-4 space-y-3">
        <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300">
          Cataloged Demo Scenes ({filteredScenes.length})
        </h3>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
          {filteredScenes.map((sc) => (
            <div key={sc.id} className="rounded-lg border border-slate-800 bg-[#0D1528] p-3 text-xs space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="font-bold text-white">{sc.sensor}</span>
                <span className="font-mono text-[10px] text-cyan-300">{sc.passDate}</span>
              </div>
              <div className="font-mono text-[10px] text-slate-400">{sc.id}</div>
              <p className="text-[11px] text-slate-300">{sc.changeSummary}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
