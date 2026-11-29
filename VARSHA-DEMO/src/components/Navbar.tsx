import React, { useState } from 'react';
import { AOIId, AOIPreset, Settlement } from '../types';
import { DemoBanner } from './DemoBanner';
import {
  FileDown,
  MapPin,
  Menu,
  Search,
  Shield,
  X,
} from 'lucide-react';

interface NavbarProps {
  activeAOI: AOIPreset;
  aoiPresets: AOIPreset[];
  onChangeAOI: (aoiId: AOIId) => void;
  settlements: Settlement[];
  onSelectSettlement: (settlement: Settlement) => void;
  onExportQuickPDF: () => void;
  onToggleMobileMenu?: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  activeAOI,
  aoiPresets,
  onChangeAOI,
  settlements,
  onSelectSettlement,
  onExportQuickPDF,
  onToggleMobileMenu,
}) => {
  const [search, setSearch] = useState('');
  const [searchOpen, setSearchOpen] = useState(false);

  const matches = search.trim()
    ? settlements.filter(
        (s) =>
          s.name.toLowerCase().includes(search.toLowerCase()) ||
          s.district.toLowerCase().includes(search.toLowerCase())
      )
    : [];

  return (
    <header className="z-30 flex flex-col border-b border-slate-800/90 bg-[#080E1C]">
      <DemoBanner />
      <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-2.5">
        {/* Brand */}
        <div className="flex items-center gap-3">
          {onToggleMobileMenu && (
            <button
              type="button"
              aria-label="Open Navigation Menu"
              onClick={onToggleMobileMenu}
              className="flex h-9 w-9 items-center justify-center rounded-lg border border-slate-700 bg-[#0D1528] text-slate-200 md:hidden"
            >
              <Menu className="h-4 w-4" />
            </button>
          )}
          <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-cyan-500/40 bg-gradient-to-br from-cyan-500/20 to-blue-600/20 shadow-[0_0_16px_rgba(0,229,255,0.2)]">
            <Shield className="h-5 w-5 text-cyan-400" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm font-extrabold tracking-wider text-white">VARSHA</span>
              <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-[10px] font-mono font-semibold text-cyan-300 border border-cyan-500/30">
                COMMAND v1.0
              </span>
            </div>
            <p className="text-[11px] text-slate-400">
              Visual Analytics &amp; Response System for Hazard Assessment
            </p>
          </div>
        </div>

        {/* Center/Right Controls */}
        <div className="flex flex-wrap items-center gap-2.5">
          {/* Global Settlement Search */}
          <div className="relative">
            <div className="flex items-center rounded-lg border border-slate-700/80 bg-[#0D1528] px-2.5 py-1.5 text-xs focus-within:border-cyan-500/60">
              <Search className="mr-2 h-3.5 w-3.5 text-slate-400" />
              <input
                type="text"
                value={search}
                onFocus={() => setSearchOpen(true)}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setSearchOpen(true);
                }}
                placeholder="Search settlement..."
                className="w-40 bg-transparent text-slate-100 placeholder-slate-500 outline-none sm:w-48"
              />
              {search && (
                <button
                  type="button"
                  onClick={() => {
                    setSearch('');
                    setSearchOpen(false);
                  }}
                  className="text-slate-400 hover:text-white"
                >
                  <X className="h-3.5 w-3.5" />
                </button>
              )}
            </div>
            {searchOpen && matches.length > 0 && (
              <div className="absolute right-0 top-10 z-50 w-72 rounded-lg border border-slate-700 bg-[#0B1222] p-1.5 shadow-2xl">
                {matches.map((s) => (
                  <button
                    key={s.id}
                    type="button"
                    onClick={() => {
                      onSelectSettlement(s);
                      setSearch('');
                      setSearchOpen(false);
                    }}
                    className="flex w-full items-center justify-between rounded-md px-2.5 py-2 text-left text-xs hover:bg-slate-800/80"
                  >
                    <div>
                      <div className="font-semibold text-white">{s.name}</div>
                      <div className="text-[10px] text-slate-400">{s.district} • {s.elevationM}m</div>
                    </div>
                    <span className="font-mono text-[10px] text-cyan-300">{s.priorityTier}</span>
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* AOI Selector */}
          <div className="flex items-center gap-1.5 rounded-lg border border-slate-700/80 bg-[#0D1528] px-2.5 py-1.5 text-xs">
            <MapPin className="h-3.5 w-3.5 text-cyan-400" />
            <select
              aria-label="Select Area of Interest"
              value={activeAOI.id}
              onChange={(e) => onChangeAOI(e.target.value as AOIId)}
              className="bg-transparent font-medium text-slate-100 outline-none"
            >
              {aoiPresets.map((aoi) => (
                <option key={aoi.id} value={aoi.id} className="bg-[#0B1222] text-slate-100">
                  {aoi.shortName}
                </option>
              ))}
            </select>
          </div>

          {/* Quick SITREP PDF */}
          <button
            type="button"
            onClick={onExportQuickPDF}
            className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-3 py-1.5 text-xs font-semibold text-cyan-300 transition hover:bg-cyan-500/25"
          >
            <FileDown className="h-3.5 w-3.5" />
            <span>Export SITREP PDF</span>
          </button>
        </div>
      </div>
    </header>
  );
};
