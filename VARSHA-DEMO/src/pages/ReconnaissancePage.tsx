import React, { useState } from 'react';
import { ReconAsset } from '../types';
import { ReconArtwork } from '../components/ReconArtwork';
import { Camera, MapPin, X } from 'lucide-react';

interface ReconnaissancePageProps {
  assets: ReconAsset[];
}

export const ReconnaissancePage: React.FC<ReconnaissancePageProps> = ({ assets }) => {
  const [categoryFilter, setCategoryFilter] = useState<string>('ALL');
  const [selectedAsset, setSelectedAsset] = useState<ReconAsset | null>(null);

  const visible = assets.filter(
    (a) => categoryFilter === 'ALL' || a.category === categoryFilter
  );

  return (
    <div className="space-y-5 p-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-[#0B1222] p-4">
        <div>
          <div className="flex items-center gap-2">
            <Camera className="h-5 w-5 text-cyan-400" />
            <h1 className="text-base font-bold text-white">Ground Reconnaissance Archive (Simulated Assets)</h1>
            <span className="rounded border border-amber-500/40 bg-amber-500/10 px-2 py-0.5 text-[10px] font-mono text-amber-300">
              BUNDLED DEMO SCHEMATICS — NOT LIVE FIELD PHOTOS
            </span>
          </div>
          <p className="mt-1 text-xs text-slate-400">
            Sector reconnaissance gallery with elevation, hazard proximity, and AOI metadata.
          </p>
        </div>

        <select
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="rounded-lg border border-slate-700 bg-[#0D1528] px-3 py-1.5 text-xs text-slate-100 outline-none"
        >
          <option value="ALL">All Categories</option>
          <option value="BRIDGE_SEVERANCE">Bridge Severance</option>
          <option value="GORGE_LANDSLIDE">Gorge Landslide</option>
          <option value="FLOODPLAIN_INUNDATION">Floodplain Inundation</option>
          <option value="HLZ_PLATFORM">HLZ Platform</option>
        </select>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
        {visible.map((asset) => (
          <div
            key={asset.id}
            onClick={() => setSelectedAsset(asset)}
            className="cursor-pointer rounded-xl border border-slate-800 bg-[#0B1222] transition hover:border-cyan-500/50 overflow-hidden"
          >
            <ReconArtwork theme={asset.svgTheme} title={asset.title} />
            <div className="p-4 text-xs space-y-2">
              <div className="flex items-center justify-between gap-2">
                <span className="font-bold text-white">{asset.title}</span>
                <span className="font-mono text-[10px] text-cyan-300">{asset.capturedDate}</span>
              </div>
              <div className="flex items-center gap-1.5 text-[11px] text-slate-400">
                <MapPin className="h-3.5 w-3.5 text-cyan-400" />
                <span>{asset.settlementName} • Elev {asset.elevationM}m • Hazard {asset.distanceToHazardKm} km</span>
              </div>
              <p className="text-[11px] leading-relaxed text-slate-300">{asset.summary}</p>
              <div className="rounded border border-amber-500/30 bg-amber-500/10 px-2 py-1 font-mono text-[9.5px] text-amber-300">
                {asset.sourceLabel}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Modal Gallery View */}
      {selectedAsset && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4">
          <div className="w-full max-w-2xl rounded-xl border border-slate-700 bg-[#0B1222] overflow-hidden shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-800 px-5 py-3">
              <h2 className="text-sm font-bold text-white">{selectedAsset.title}</h2>
              <button
                type="button"
                onClick={() => setSelectedAsset(null)}
                className="rounded border border-slate-700 p-1 text-slate-400 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <ReconArtwork theme={selectedAsset.svgTheme} title={selectedAsset.title} />
            <div className="p-5 text-xs space-y-2">
              <div className="font-mono text-cyan-300">
                AOI: {selectedAsset.aoi} • {selectedAsset.lat.toFixed(4)}°N, {selectedAsset.lon.toFixed(4)}°E • {selectedAsset.capturedDate}
              </div>
              <p className="text-slate-200 leading-relaxed">{selectedAsset.summary}</p>
              <div className="text-[10px] font-mono text-amber-300">{selectedAsset.sourceLabel}</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
