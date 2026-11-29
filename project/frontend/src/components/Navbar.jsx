import React from "react";
import { Trophy, Radar, Sparkles } from "lucide-react";

export default function Navbar() {
  return (
    <header
      data-testid="navbar"
      className="sticky top-0 z-50 backdrop-blur-xl bg-[#0B0914]/80 border-b border-white/5"
    >
      <div className="max-w-[1800px] mx-auto flex items-center justify-between px-4 md:px-8 py-4">
        <div className="flex items-center gap-3">
          <div className="relative w-11 h-11 rounded-xl bg-primary-y flex items-center justify-center text-black overflow-hidden">
            <Radar className="w-6 h-6 relative z-10" strokeWidth={2.8} />
            <div className="absolute inset-0 bg-gradient-to-br from-transparent to-black/20" />
          </div>
          <div className="flex flex-col leading-tight">
            <span className="font-display text-2xl tracking-wider">BRAWLYZER</span>
            <span className="text-[11px] uppercase tracking-widest text-white/50">
              AI Draft Intelligence · Brawl Stars
            </span>
          </div>
        </div>

        <div className="hidden md:flex items-center gap-3">
          <div
            className="flex items-center gap-2 px-4 py-2 rounded-full glass text-xs font-semibold uppercase tracking-wider"
            data-testid="powered-by-badge"
          >
            <Sparkles className="w-3.5 h-3.5 text-primary-y" />
            <span className="text-white/80">Powered by</span>
            <span className="text-primary-y">Brawlyzer Engine</span>
          </div>
          <div
            className="flex items-center gap-2 px-4 py-2 rounded-full bg-primary-y text-black text-xs font-bold uppercase tracking-wider hover:brightness-110 transition"
            data-testid="live-badge"
          >
            <Trophy className="w-3.5 h-3.5" />
            <span>Live Meta · Season 42</span>
          </div>
        </div>
      </div>
    </header>
  );
}
