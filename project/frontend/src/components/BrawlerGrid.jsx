import React, { useState, useMemo } from "react";
import { Search, Ban } from "lucide-react";
import { avatarFallback } from "../lib/utils";

const ROLES = ["All", "Damage Dealer", "Tank", "Marksman", "Artillery", "Controller", "Support", "Assassin"];

export default function BrawlerGrid({
  brawlers,
  allies,
  enemies,
  allyBans,
  enemyBans,
  phase,
  currentTurnSide,
  onBrawlerClick,
  activeSlot,
  setActiveSlot,
}) {
  const [query, setQuery] = useState("");
  const [role, setRole] = useState("All");

  const filtered = useMemo(() => {
    return (brawlers || []).filter((b) => {
      if (role !== "All" && b.role !== role) return false;
      if (query && !b.name.toLowerCase().includes(query.toLowerCase())) return false;
      return true;
    });
  }, [brawlers, query, role]);

  const isAlly = (name) => allies.includes(name);
  const isEnemy = (name) => enemies.includes(name);
  const isPicked = (name) => isAlly(name) || isEnemy(name);
  const isBanned = (name) => allyBans.includes(name) || enemyBans.includes(name);
  const bannedBy = (name) => (allyBans.includes(name) ? "ally" : enemyBans.includes(name) ? "enemy" : null);

  return (
    <section data-testid="brawler-grid" className="glass p-5">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div className="flex items-center gap-2">
          <h3 className="font-display text-2xl">BRAWLER POOL</h3>
          <span className="text-xs text-white/50">{filtered.length} de {brawlers.length}</span>
        </div>

        {/* Fase de bans: el usuario elige a qué equipo asigna cada ban.
            Fase de picks: el turno manda, no hay nada que tocar aquí. */}
        {phase === "bans" ? (
          <div className="flex gap-2 items-center">
            <div className="flex bg-[#171626] rounded-lg p-1">
              <button
                data-testid="active-slot-ally"
                onClick={() => setActiveSlot("ally")}
                className={`px-3 py-1.5 text-xs font-bold rounded-md transition flex items-center gap-1.5 ${
                  activeSlot === "ally" ? "bg-[#007AFF] text-white" : "text-white/60"
                }`}
              >
                <Ban className="w-3 h-3" /> BANEAR ALIADO
              </button>
              <button
                data-testid="active-slot-enemy"
                onClick={() => setActiveSlot("enemy")}
                className={`px-3 py-1.5 text-xs font-bold rounded-md transition flex items-center gap-1.5 ${
                  activeSlot === "enemy" ? "bg-[#FF3B30] text-white" : "text-white/60"
                }`}
              >
                <Ban className="w-3 h-3" /> BANEAR ENEMIGO
              </button>
            </div>
          </div>
        ) : phase === "picks" ? (
          <div
            className="px-3 py-1.5 rounded-lg text-xs font-black uppercase tracking-wider"
            style={{
              backgroundColor: currentTurnSide === "ally" ? "#007AFF" : "#FF3B30",
              color: "#fff",
            }}
          >
            Elige el equipo {currentTurnSide === "ally" ? "aliado" : "enemigo"}
          </div>
        ) : (
          <div className="px-3 py-1.5 rounded-lg text-xs font-black uppercase tracking-wider bg-emerald-500/20 text-emerald-300">
            Draft cerrado
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-[1fr_auto] gap-3 mb-4">
        <div className="relative">
          <input
            data-testid="brawler-search"
            className="w-full bg-[#171626] border border-white/10 rounded-lg pl-9 pr-3 py-2 text-sm outline-none focus:border-primary-y"
            placeholder="Buscar brawler..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-white/40" />
        </div>

        <div className="flex gap-1 overflow-x-auto">
          {ROLES.map((r) => (
            <button
              key={r}
              data-testid={`role-filter-${r.replace(/\s/g, "-").toLowerCase()}`}
              onClick={() => setRole(r)}
              className={`px-2.5 py-1.5 text-[11px] font-bold uppercase tracking-wider rounded-md whitespace-nowrap transition ${
                role === r ? "bg-primary-y text-black" : "bg-[#171626] text-white/70 hover:bg-white/5"
              }`}
            >
              {r === "All" ? "TODOS" : r}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-4 sm:grid-cols-6 md:grid-cols-8 lg:grid-cols-9 xl:grid-cols-10 gap-2 max-h-[600px] overflow-y-auto pr-1">
        {filtered.map((b) => {
          const banned = isBanned(b.name);
          const picked = isPicked(b.name);
          const disabled = banned || picked || phase === "done";
          const banSide = bannedBy(b.name);
          return (
            <button
              key={b.id}
              data-testid={`brawler-${b.id}`}
              onClick={() => !disabled && onBrawlerClick(b.name)}
              disabled={disabled}
              title={banned ? `${b.name} · BANEADO` : `${b.name} · ${b.role}`}
              className={`relative aspect-square rounded-lg overflow-hidden bg-[#171626] transition ${
                disabled ? "cursor-not-allowed" : "hover:scale-105"
              } ${isAlly(b.name) ? "brawler-selected-ally" : ""} ${isEnemy(b.name) ? "brawler-selected-enemy" : ""}`}
            >
              <img
                src={b.image}
                alt={b.name}
                className={`w-full h-full object-cover ${banned ? "brawler-banned" : ""}`}
                onError={(e) => {
                  e.currentTarget.src = avatarFallback(b.name);
                }}
              />
              {banned && (
                <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
                  <Ban
                    className={`w-6 h-6 ${banSide === "ally" ? "text-[#5aa9ff]" : "text-[#ff8178]"}`}
                    strokeWidth={3}
                  />
                </div>
              )}
              <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/95 to-transparent px-1 py-0.5">
                <div className="text-[9px] font-bold uppercase truncate leading-tight">{b.name}</div>
              </div>
              {isPicked(b.name) && (
                <div className={`absolute top-1 right-1 rounded-full w-4 h-4 text-[9px] font-bold flex items-center justify-center ${
                  isAlly(b.name) ? "bg-[#007AFF]" : "bg-[#FF3B30]"
                }`}>
                  {isAlly(b.name) ? "A" : "E"}
                </div>
              )}
            </button>
          );
        })}
      </div>
    </section>
  );
}
