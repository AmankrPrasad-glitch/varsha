import React from 'react';
import { AlertTriangle, ShieldAlert } from 'lucide-react';

export const DemoBanner: React.FC<{ compact?: boolean }> = ({ compact = false }) => {
  if (compact) {
    return (
      <div className="inline-flex items-center gap-1.5 rounded-full border border-amber-500/40 bg-amber-500/10 px-2.5 py-0.5 text-[10px] font-mono font-semibold tracking-wider text-amber-300">
        <AlertTriangle className="h-3 w-3 text-amber-400" />
        DEMO DATA — HARDCODED
      </div>
    );
  }

  return (
    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-amber-500/30 bg-amber-950/35 px-4 py-1.5 text-[11px] font-mono text-amber-200">
      <div className="flex items-center gap-2">
        <ShieldAlert className="h-3.5 w-3.5 shrink-0 text-amber-400" />
        <span className="font-semibold tracking-wide text-amber-300">
          DEMONSTRATION MODE — HARDCODED DATA — NOT LIVE OPERATIONAL INTELLIGENCE
        </span>
      </div>
      <span className="text-[10px] text-amber-300/80">
        Frontend-only simulation referencing BHOOMI &amp; JATAYU AI concepts
      </span>
    </div>
  );
};
