import React from 'react';
import { ReconAsset } from '../types';

export const ReconArtwork: React.FC<{ theme: ReconAsset['svgTheme']; title: string }> = ({
  theme,
  title,
}) => {
  return (
    <svg
      viewBox="0 0 400 210"
      className="h-44 w-full rounded-t-lg bg-[#060D1C]"
      role="img"
      aria-label={title}
    >
      <defs>
        <linearGradient id={`sky_${theme}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#0B1730" />
          <stop offset="100%" stopColor="#13264A" />
        </linearGradient>
      </defs>
      <rect width="400" height="210" fill={`url(#sky_${theme})`} />

      {theme === 'bridge' && (
        <>
          <polygon points="0,150 95,70 170,150" fill="#1E293B" />
          <polygon points="230,150 315,65 400,150" fill="#1E293B" />
          <rect x="0" y="150" width="400" height="60" fill="#0E7490" opacity="0.65" />
          <path d="M 0 165 Q 80 155 160 165 T 320 165 T 400 165" stroke="#38BDF8" strokeWidth="2" fill="none" />
          <line x1="65" y1="120" x2="175" y2="120" stroke="#94A3B8" strokeWidth="6" />
          <line x1="235" y1="120" x2="345" y2="120" stroke="#94A3B8" strokeWidth="6" />
          <line x1="175" y1="120" x2="205" y2="148" stroke="#EF4444" strokeWidth="4" strokeDasharray="5 4" />
          <circle cx="200" cy="128" r="18" fill="none" stroke="#EF4444" strokeWidth="2" />
          <text x="165" y="102" fill="#FCA5A5" fontSize="10" fontFamily="monospace">SPAN SEVERED (DEMO)</text>
        </>
      )}

      {theme === 'landslide' && (
        <>
          <polygon points="0,210 0,35 230,210" fill="#1E293B" />
          <polygon points="40,65 185,180 110,195 25,115" fill="#78350F" opacity="0.85" />
          <rect x="0" y="170" width="400" height="40" fill="#0E7490" opacity="0.55" />
          <line x1="115" y1="162" x2="380" y2="162" stroke="#F59E0B" strokeWidth="4" strokeDasharray="8 5" />
          <text x="150" y="148" fill="#FCD34D" fontSize="10" fontFamily="monospace">27.5° SLOPE DEBRIS CHUTE</text>
        </>
      )}

      {theme === 'floodplain' && (
        <>
          <rect x="0" y="120" width="400" height="90" fill="#0284C7" opacity="0.45" />
          <path d="M 0 135 Q 100 125 200 135 T 400 135" stroke="#38BDF8" strokeWidth="2" fill="none" />
          <rect x="75" y="105" width="44" height="32" fill="#334155" />
          <rect x="160" y="112" width="52" height="28" fill="#334155" />
          <rect x="260" y="100" width="48" height="36" fill="#334155" />
          <rect x="0" y="128" width="400" height="82" fill="#06B6D4" opacity="0.25" />
          <text x="24" y="192" fill="#7DD3FC" fontSize="10" fontFamily="monospace">PLANAR INUNDATION (+2.9m–4.8m DEMO)</text>
        </>
      )}

      {theme === 'hlz' && (
        <>
          <polygon points="0,210 90,95 310,95 400,210" fill="#1E293B" />
          <ellipse cx="200" cy="115" rx="68" ry="18" fill="#064E3B" stroke="#10B981" strokeWidth="2" />
          <text x="193" y="120" fill="#34D399" fontSize="16" fontFamily="monospace" fontWeight="bold">H</text>
          <text x="112" y="75" fill="#6EE7B7" fontSize="10" fontFamily="monospace">TERRAIN SAFE • ELEV 1,420m • SLOPE 2.4°</text>
        </>
      )}

      <rect x="8" y="8" width="166" height="18" rx="4" fill="rgba(6,11,22,0.85)" stroke="#F59E0B" strokeWidth="0.7" />
      <text x="15" y="20" fill="#FCD34D" fontSize="8.5" fontFamily="monospace">SIMULATED DEMO SCHEMATIC</text>
    </svg>
  );
};
