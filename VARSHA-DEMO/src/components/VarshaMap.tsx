import React, { useEffect, useState } from 'react';
import { MapContainer, TileLayer, useMap, ScaleControl } from 'react-leaflet';
import L from 'leaflet';

interface MapViewportControllerProps {
  center: [number, number];
  zoom: number;
  bounds?: [[number, number], [number, number]];
}

const MapViewportController: React.FC<MapViewportControllerProps> = ({ center, zoom, bounds }) => {
  const map = useMap();

  useEffect(() => {
    map.invalidateSize();
    const t = setTimeout(() => map.invalidateSize(), 200);
    return () => clearTimeout(t);
  }, [map]);

  useEffect(() => {
    if (bounds) {
      map.fitBounds(bounds, { padding: [24, 24], maxZoom: 13, animate: true });
    } else {
      map.setView(center, zoom, { animate: true });
    }
  }, [center, zoom, bounds, map]);

  return null;
};

interface OfflineGridFallbackLayerProps {
  active: boolean;
}

const OfflineGridFallbackLayer: React.FC<OfflineGridFallbackLayerProps> = ({ active }) => {
  const map = useMap();

  useEffect(() => {
    if (!active) return;
    const GridLayer = L.GridLayer.extend({
      createTile(coords: L.Coords) {
        const tile = document.createElement('canvas');
        const size = this.getTileSize();
        tile.width = size.x;
        tile.height = size.y;
        const ctx = tile.getContext('2d');
        if (ctx) {
          ctx.fillStyle = '#070E1D';
          ctx.fillRect(0, 0, size.x, size.y);
          ctx.strokeStyle = 'rgba(56, 189, 248, 0.16)';
          ctx.lineWidth = 1;
          ctx.strokeRect(0, 0, size.x, size.y);
          ctx.beginPath();
          ctx.moveTo(size.x / 2, 0);
          ctx.lineTo(size.x / 2, size.y);
          ctx.moveTo(0, size.y / 2);
          ctx.lineTo(size.x, size.y / 2);
          ctx.strokeStyle = 'rgba(56, 189, 248, 0.06)';
          ctx.stroke();
          ctx.fillStyle = 'rgba(148, 163, 184, 0.42)';
          ctx.font = '10px monospace';
          ctx.fillText(`OFFLINE GRID ${coords.z}/${coords.x}/${coords.y}`, 8, 16);
        }
        return tile;
      },
    });
    const instance = new (GridLayer as unknown as new () => L.GridLayer)();
    instance.addTo(map);
    return () => {
      map.removeLayer(instance);
    };
  }, [active, map]);

  return null;
};

export interface VarshaMapProps {
  center?: [number, number];
  zoom?: number;
  bounds?: [[number, number], [number, number]];
  className?: string;
  basemap?: 'dark' | 'satellite' | 'topo';
  children?: React.ReactNode;
}

const BASEMAP_CONFIG: Record<
  'dark' | 'satellite' | 'topo',
  { url: string; attribution: string; label: string }
> = {
  dark: {
    url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
    attribution: '&copy; OpenStreetMap contributors',
    label: 'OSM Dark',
  },
  topo: {
    url: 'https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',
    attribution: '&copy; OpenTopoMap (CC-BY-SA) | &copy; OpenStreetMap',
    label: 'OpenTopoMap',
  },
  satellite: {
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    attribution: 'Tiles &copy; Esri World Imagery',
    label: 'Esri Satellite',
  },
};

export const VarshaMap: React.FC<VarshaMapProps> = ({
  center = [27.02, 88.53],
  zoom = 9,
  bounds,
  className = 'h-full w-full',
  basemap = 'dark',
  children,
}) => {
  const [tileErrors, setTileErrors] = useState(0);
  const [manualOffline, setManualOffline] = useState(false);

  useEffect(() => {
    setTileErrors(0);
  }, [basemap]);

  const autoFallback = tileErrors >= 4;
  const useOfflineGrid = manualOffline || autoFallback;
  const cfg = BASEMAP_CONFIG[basemap];

  return (
    <div
      className={`relative overflow-hidden bg-[#070D19] ${
        !useOfflineGrid && basemap === 'dark' ? 'varsha-osm-dark' : ''
      } ${className}`}
    >
      <MapContainer
        center={center}
        zoom={zoom}
        className="h-full w-full"
        zoomControl={true}
        attributionControl={true}
      >
        <MapViewportController center={center} zoom={zoom} bounds={bounds} />
        {!useOfflineGrid ? (
          <TileLayer
            key={basemap}
            url={cfg.url}
            attribution={cfg.attribution}
            eventHandlers={{
              tileerror: () => setTileErrors((c) => c + 1),
            }}
          />
        ) : (
          <OfflineGridFallbackLayer active={true} />
        )}
        <ScaleControl position="bottomleft" imperial={false} />
        {children}
      </MapContainer>

      <div className="absolute top-2 right-2 z-[500] flex items-center gap-1.5">
        {autoFallback && !manualOffline && (
          <span className="rounded border border-amber-500/40 bg-[#060B16]/90 px-2 py-1 text-[10px] font-mono text-amber-300">
            TILE UNAVAILABLE — OFFLINE GRID
          </span>
        )}
        <button
          type="button"
          onClick={() => {
            if (useOfflineGrid) {
              setManualOffline(false);
              setTileErrors(0);
            } else {
              setManualOffline(true);
            }
          }}
          className={`rounded border px-2 py-1 text-[10px] font-mono font-semibold transition ${
            useOfflineGrid
              ? 'border-cyan-400/60 bg-cyan-500/20 text-cyan-200 hover:bg-cyan-500/30'
              : 'border-slate-700 bg-[#060B16]/90 text-slate-300 hover:border-cyan-500/50 hover:text-white'
          }`}
        >
          {useOfflineGrid ? 'Offline Grid: ON' : `${cfg.label} • Offline Grid`}
        </button>
      </div>
    </div>
  );
};
