import React from 'react';
import { PageId } from '../types';
import {
  Activity,
  Camera,
  FileText,
  Layers,
  LayoutDashboard,
  ListOrdered,
  Map,
  Moon,
  Mountain,
  Plane,
  Route,
  Satellite,
  Waves,
} from 'lucide-react';

interface SidebarProps {
  currentPage: PageId;
  onNavigate: (page: PageId) => void;
  mobileOpen?: boolean;
  onCloseMobile?: () => void;
}

const NAV_GROUPS: {
  group: string;
  items: { id: PageId; label: string; icon: React.ComponentType<{ className?: string }> }[];
}[] = [
  {
    group: 'Command & Spatial',
    items: [
      { id: 'overview', label: 'Overview Dashboard', icon: LayoutDashboard },
      { id: 'command-map', label: 'Unified Command Map', icon: Map },
    ],
  },
  {
    group: 'Terrain & Flood',
    items: [
      { id: 'bhoomi-terrain', label: 'BHOOMI Terrain Intel', icon: Mountain },
      { id: 'flood-analysis', label: 'Flood Analysis', icon: Waves },
      { id: 'glofas', label: 'GloFAS River Intel', icon: Activity },
    ],
  },
  {
    group: 'Response & Routing',
    items: [
      { id: 'isolation', label: 'Settlement Isolation', icon: Route },
      { id: 'priority', label: 'Emergency Priority', icon: ListOrdered },
      { id: 'rescue-hlz', label: 'Rescue Routing & HLZ', icon: Plane },
    ],
  },
  {
    group: 'Multi-Sensor & Recon',
    items: [
      { id: 'nightlight', label: 'Night-Light Outage', icon: Moon },
      { id: 'satellite', label: 'Historical Satellite', icon: Satellite },
      { id: 'reconnaissance', label: 'Ground Reconnaissance', icon: Camera },
    ],
  },
  {
    group: 'Reporting',
    items: [
      { id: 'sitrep', label: 'SITREP Report Center', icon: FileText },
    ],
  },
];

export const Sidebar: React.FC<SidebarProps> = ({
  currentPage,
  onNavigate,
  mobileOpen = false,
  onCloseMobile,
}) => {
  const navContent = (
    <>
      <div className="p-3 space-y-4">
        {NAV_GROUPS.map((grp) => (
          <div key={grp.group}>
            <div className="mb-1.5 px-2.5 text-[10px] font-mono font-semibold uppercase tracking-wider text-slate-500">
              {grp.group}
            </div>
            <div className="space-y-0.5">
              {grp.items.map((item) => {
                const Icon = item.icon;
                const active = currentPage === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => {
                      onNavigate(item.id);
                      onCloseMobile?.();
                    }}
                    className={`flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-left text-xs font-medium transition ${
                      active
                        ? 'border border-cyan-500/40 bg-cyan-500/12 text-cyan-300 shadow-[inset_2px_0_0_#00E5FF]'
                        : 'border border-transparent text-slate-300 hover:bg-slate-800/60 hover:text-white'
                    }`}
                  >
                    <Icon className={`h-4 w-4 shrink-0 ${active ? 'text-cyan-400' : 'text-slate-400'}`} />
                    <span className="truncate">{item.label}</span>
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </div>

      <div className="mt-auto border-t border-slate-800/80 p-3">
        <div className="rounded-lg border border-slate-800 bg-[#0B1222] p-2.5 text-[10px] text-slate-400">
          <div className="flex items-center gap-1.5 font-mono font-semibold text-cyan-300">
            <Layers className="h-3.5 w-3.5" />
            <span>UNIFIED DEMO ENGINE</span>
          </div>
          <p className="mt-1 leading-relaxed text-slate-400">
            12 hardcoded modules combining BHOOMI 30m terrain &amp; JATAYU AI command workflows.
          </p>
        </div>
      </div>
    </>
  );

  return (
    <>
      <aside className="hidden md:flex w-60 shrink-0 flex-col border-r border-slate-800/90 bg-[#080E1C] overflow-y-auto">
        {navContent}
      </aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden">
          <div className="fixed inset-0 bg-black/70" onClick={onCloseMobile} />
          <aside className="relative z-10 flex w-64 flex-col border-r border-slate-800 bg-[#080E1C] overflow-y-auto">
            {navContent}
          </aside>
        </div>
      )}
    </>
  );
};
