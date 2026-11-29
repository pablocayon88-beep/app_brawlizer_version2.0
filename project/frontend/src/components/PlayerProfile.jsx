import React, { useState } from "react";
import { UserCircle2, Trophy, Users2, Search, AlertCircle, Loader2 } from "lucide-react";
import { api } from "../lib/api";

export default function PlayerProfile({ playerTag, setPlayerTag, player, setPlayer, onBrawlersLoaded }) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const fetchPlayer = async () => {
    if (!playerTag.trim()) return;
    setLoading(true);
    setError("");
    try {
      const p = await api.player(playerTag);
      setPlayer(p);
      // Extract owned brawlers at power >= 11
      const owned = (p.brawlers || [])
        .filter((b) => (b.power ?? 0) >= 11)
        .map((b) => b.name);
      if (onBrawlersLoaded) onBrawlersLoaded(owned);
    } catch (e) {
      setPlayer(null);
      if (onBrawlersLoaded) onBrawlersLoaded([]);
      const msg = e?.response?.data?.detail || "No se pudo cargar el jugador";
      setError(String(msg));
    } finally {
      setLoading(false);
    }
  };

  return (
    <section data-testid="player-profile" className="glass p-5">
      <div className="flex items-center justify-between mb-3">
        <h3 className="font-display text-xl">JUGADOR</h3>
        <UserCircle2 className="w-5 h-5 text-primary-y" />
      </div>

      <div className="flex gap-2">
        <div className="flex-1 relative">
          <input
            data-testid="player-tag-input"
            className="w-full bg-[#171626] border border-white/10 rounded-lg pl-9 pr-3 py-2.5 text-sm outline-none focus:border-primary-y transition"
            placeholder="#289VPUV0U"
            value={playerTag}
            onChange={(e) => setPlayerTag(e.target.value.toUpperCase())}
            onKeyDown={(e) => e.key === "Enter" && fetchPlayer()}
          />
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-white/40" />
        </div>
        <button
          data-testid="player-lookup-btn"
          onClick={fetchPlayer}
          disabled={loading}
          className="px-4 rounded-lg bg-primary-y text-black text-sm font-bold hover:brightness-110 transition disabled:opacity-60"
        >
          {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : "Cargar"}
        </button>
      </div>

      {error && (
        <div className="mt-3 flex items-start gap-2 text-xs text-red-400">
          <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {player && (
        <div data-testid="player-card" className="mt-4 space-y-3 fade-up">
          <div className="flex items-center gap-3">
            {player.icon?.id && (
              <img
                src={`https://cdn-old.brawlify.com/profile-icons/regular/${player.icon.id}.png`}
                alt="icon"
                className="w-14 h-14 rounded-xl bg-black/30"
                onError={(e) => (e.currentTarget.style.display = "none")}
              />
            )}
            <div className="flex-1 min-w-0">
              <div className="font-bold truncate">{player.name}</div>
              <div className="text-xs text-white/50">{player.tag}</div>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-2 text-xs">
            <Metric icon={<Trophy className="w-3.5 h-3.5" />} label="Trophies" value={player.trophies} />
            <Metric icon={<Trophy className="w-3.5 h-3.5" />} label="Highest" value={player.highestTrophies} />
            {player.club?.name && (
              <div className="col-span-2 flex items-center gap-2 bg-[#171626] rounded-lg px-3 py-2">
                <Users2 className="w-4 h-4 text-primary-y" />
                <span className="truncate">{player.club.name}</span>
              </div>
            )}
          </div>
        </div>
      )}
    </section>
  );
}

function Metric({ icon, label, value }) {
  return (
    <div className="bg-[#171626] rounded-lg px-3 py-2">
      <div className="flex items-center gap-1.5 text-white/50">{icon}<span>{label}</span></div>
      <div className="font-bold text-primary-y text-base mt-0.5">{value ?? "—"}</div>
    </div>
  );
}
