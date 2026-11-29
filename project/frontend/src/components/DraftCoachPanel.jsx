import React from "react";
import { Radar, Ban, TrendingUp, MessageSquareQuote, Save, Loader2, Sparkles, Trophy, ShieldCheck } from "lucide-react";
import { avatarFallback } from "../lib/utils";

export default function DraftCoachPanel({
  phase,
  result,
  matchResult,
  loading,
  onSave,
  useOwnedFilter,
  setUseOwnedFilter,
  ownedCount,
}) {
  const showFinal = phase === "done";
  const canSave = showFinal ? !!matchResult : !!result;

  return (
    <section data-testid="draft-coach" className="glass p-5 space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="w-10 h-10 rounded-full bg-primary-y text-black flex items-center justify-center pulse-glow">
            <Radar className="w-5 h-5" strokeWidth={2.8} />
          </div>
          <div>
            <div className="font-display text-xl leading-tight">DRAFT COACH</div>
            <div className="text-[10px] uppercase tracking-widest text-white/40 flex items-center gap-1">
              {loading ? (
                <>
                  <Loader2 className="w-3 h-3 animate-spin" /> Analizando...
                </>
              ) : (
                <>Brawlyzer Engine · v2.0 · auto</>
              )}
            </div>
          </div>
        </div>
        {canSave && (
          <button
            data-testid="save-draft-btn"
            onClick={onSave}
            className="p-2 rounded-lg bg-[#171626] hover:bg-white/10 transition"
            title="Guardar draft"
          >
            <Save className="w-4 h-4 text-primary-y" />
          </button>
        )}
      </div>

      {ownedCount > 0 && !showFinal && (
        <label
          data-testid="owned-filter-toggle"
          className={`flex items-center justify-between gap-2 rounded-lg px-3 py-2 cursor-pointer transition ${
            useOwnedFilter ? "bg-[#FFCC00]/10 border border-[#FFCC00]/40" : "bg-[#171626] border border-white/5"
          }`}
        >
          <div className="text-xs">
            <div className="font-bold text-white">Solo mis brawlers</div>
            <div className="text-[10px] text-white/50">{ownedCount} desbloqueados · nivel 11+</div>
          </div>
          <input
            type="checkbox"
            className="sr-only"
            checked={useOwnedFilter}
            onChange={(e) => setUseOwnedFilter(e.target.checked)}
          />
          <div className={`w-9 h-5 rounded-full relative transition ${useOwnedFilter ? "bg-[#FFCC00]" : "bg-white/20"}`}>
            <div
              className={`absolute top-0.5 w-4 h-4 rounded-full bg-white transition-all ${
                useOwnedFilter ? "left-4" : "left-0.5"
              }`}
            />
          </div>
        </label>
      )}

      {phase === "map" && (
        <div className="text-center py-6 text-white/50 text-sm">
          <Radar className="w-10 h-10 mx-auto mb-2 opacity-40" />
          <p>Elige un mapa para que el coach empiece a analizar automáticamente.</p>
        </div>
      )}

      {phase !== "map" && !showFinal && !result && !loading && (
        <div className="text-center py-6 text-white/50 text-sm">
          <Radar className="w-10 h-10 mx-auto mb-2 opacity-40" />
          <p>Calculando los mejores bans para este mapa...</p>
        </div>
      )}

      {phase !== "map" && !showFinal && result && (
        <div className="space-y-4 fade-up">
          <div className="flex items-center justify-between bg-[#171626] rounded-xl p-3">
            <div>
              <div className="text-[10px] uppercase tracking-widest text-white/50">
                {phase === "bans" ? "Win rate proyectado" : "Win rate estimado"}
              </div>
              <div className="font-display text-3xl text-primary-y">{result.win_rate}%</div>
            </div>
            <div className="text-right">
              <div className="text-[10px] uppercase tracking-widest text-white/50">Modo</div>
              <div className="font-bold text-sm">{result.mode}</div>
            </div>
          </div>

          {result.owned_filter_applied && (
            <div className="text-[10px] uppercase tracking-widest text-primary-y flex items-center gap-1.5">
              <Sparkles className="w-3 h-3" />
              <span>Filtrado a tus {result.candidate_pool_size} brawlers desbloqueados</span>
            </div>
          )}

          <div className="bg-gradient-to-br from-[#1B1930] to-[#171626] rounded-xl p-4 border-l-4 border-[#FFCC00]">
            <div className="flex items-start gap-2">
              <MessageSquareQuote className="w-4 h-4 text-primary-y flex-shrink-0 mt-0.5" />
              <p className="text-sm text-white/80 leading-relaxed">{result.coach_note}</p>
            </div>
          </div>

          {phase === "bans" && result.bans?.length > 0 && (
            <div>
              <div className="flex items-center gap-2 mb-2">
                <Ban className="w-4 h-4 text-[#FF3B30]" />
                <h4 className="font-bold text-sm uppercase tracking-wider">Mejores bans</h4>
              </div>
              <div className="grid grid-cols-3 gap-2">
                {result.bans.map((b) => (
                  <div
                    key={b.id}
                    data-testid={`ban-${b.id}`}
                    className="relative rounded-lg overflow-hidden bg-[#171626] border border-red-500/30"
                  >
                    <img src={b.image} alt={b.nombre} className="w-full aspect-square object-cover brawler-banned" />
                    <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
                      <Ban className="w-8 h-8 text-red-500/80" strokeWidth={3} />
                    </div>
                    <div className="absolute inset-x-0 bottom-0 bg-black/80 px-1 py-0.5">
                      <div className="text-[9px] font-bold truncate">{b.nombre}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div>
            <div className="flex items-center gap-2 mb-2">
              <Sparkles className="w-4 h-4 text-primary-y" />
              <h4 className="font-bold text-sm uppercase tracking-wider">
                {phase === "picks" ? "Mejor pick ahora" : "Mejores picks si empieza esta fase"}
              </h4>
            </div>
            <div className="space-y-2">
              {result.recomendaciones.map((r, i) => (
                <RecItem key={r.id} rec={r} rank={i + 1} />
              ))}
            </div>
          </div>

          {phase === "picks" && result.bans?.length > 0 && (
            <div>
              <div className="flex items-center gap-2 mb-2">
                <Ban className="w-4 h-4 text-[#FF3B30]" />
                <h4 className="font-bold text-sm uppercase tracking-wider">Sigue vigilando estos bans</h4>
              </div>
              <div className="grid grid-cols-3 gap-2">
                {result.bans.map((b) => (
                  <div
                    key={b.id}
                    data-testid={`ban-${b.id}`}
                    className="relative rounded-lg overflow-hidden bg-[#171626] border border-red-500/30"
                  >
                    <img src={b.image} alt={b.nombre} className="w-full aspect-square object-cover brawler-banned" />
                    <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
                      <Ban className="w-8 h-8 text-red-500/80" strokeWidth={3} />
                    </div>
                    <div className="absolute inset-x-0 bottom-0 bg-black/80 px-1 py-0.5">
                      <div className="text-[9px] font-bold truncate">{b.nombre}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {result.team_composition?.missing_roles?.length > 0 && (
            <div className="bg-[#171626] rounded-lg p-3 text-xs">
              <div className="text-white/50 uppercase tracking-widest text-[10px] mb-1">Roles faltantes</div>
              <div className="flex gap-1.5 flex-wrap">
                {result.team_composition.missing_roles.map((r) => (
                  <span key={r} className="px-2 py-0.5 bg-[#FFCC00]/10 text-primary-y rounded-md font-semibold">
                    {r}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {showFinal && !matchResult && (
        <div className="text-center py-6 text-white/50 text-sm">
          <Loader2 className="w-8 h-8 mx-auto mb-2 animate-spin text-primary-y" />
          <p>Calculando la probabilidad de victoria del draft completo...</p>
        </div>
      )}

      {showFinal && matchResult && <FinalMatchup mr={matchResult} />}
    </section>
  );
}

function FinalMatchup({ mr }) {
  const allyFavored = mr.favored === "ally";
  return (
    <div className="space-y-4 fade-up">
      <div className="flex items-center gap-2">
        <Trophy className="w-4 h-4 text-primary-y" />
        <h4 className="font-bold text-sm uppercase tracking-wider">Probabilidad de victoria</h4>
      </div>

      <div className="bg-[#171626] rounded-xl p-4">
        <div className="flex items-center justify-between mb-2 text-xs font-bold">
          <span className="text-[#5aa9ff]">ALIADO {allyFavored && "★"}</span>
          <span className="text-[#ff8178]">{!allyFavored && "★"} ENEMIGO</span>
        </div>
        <div className="h-4 rounded-full overflow-hidden flex bg-black/40">
          <div
            className="h-full bg-gradient-to-r from-[#007AFF] to-[#5aa9ff] flex items-center justify-start pl-2 text-[10px] font-black text-white transition-all"
            style={{ width: `${mr.ally_win_rate}%` }}
          >
            {mr.ally_win_rate >= 15 ? `${mr.ally_win_rate}%` : ""}
          </div>
          <div
            className="h-full bg-gradient-to-r from-[#ff8178] to-[#FF3B30] flex items-center justify-end pr-2 text-[10px] font-black text-white transition-all"
            style={{ width: `${mr.enemy_win_rate}%` }}
          >
            {mr.enemy_win_rate >= 15 ? `${mr.enemy_win_rate}%` : ""}
          </div>
        </div>
      </div>

      <div className="bg-gradient-to-br from-[#1B1930] to-[#171626] rounded-xl p-4 border-l-4 border-[#FFCC00]">
        <div className="flex items-start gap-2">
          <MessageSquareQuote className="w-4 h-4 text-primary-y flex-shrink-0 mt-0.5" />
          <p className="text-sm text-white/80 leading-relaxed">{mr.coach_note}</p>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2">
        <TeamBreakdown label="ALIADO" color="#5aa9ff" data={mr.breakdown.ally} />
        <TeamBreakdown label="ENEMIGO" color="#ff8178" data={mr.breakdown.enemy} />
      </div>
    </div>
  );
}

function TeamBreakdown({ label, color, data }) {
  return (
    <div className="bg-[#171626] rounded-lg p-3 text-xs space-y-1.5">
      <div className="font-bold uppercase tracking-widest text-[10px]" style={{ color }}>
        {label}
      </div>
      <Row icon={<TrendingUp className="w-3 h-3" />} label="Mapa" value={data.map} />
      <Row icon={<ShieldCheck className="w-3 h-3" />} label="Counters" value={data.counter} />
      <Row icon={<Sparkles className="w-3 h-3" />} label="Sinergia" value={data.synergy} />
      {data.missing_roles?.length > 0 && (
        <div className="pt-1 text-[10px] text-white/50">
          Falta: {data.missing_roles.join(", ")}
        </div>
      )}
    </div>
  );
}

function Row({ icon, label, value }) {
  return (
    <div className="flex items-center justify-between text-white/70">
      <span className="flex items-center gap-1">
        {icon} {label}
      </span>
      <span className="font-bold text-white">{value}</span>
    </div>
  );
}

function RecItem({ rec, rank }) {
  return (
    <div data-testid={`rec-${rec.id}`} className="bg-[#171626] rounded-lg p-2.5 flex items-center gap-3">
      <div className="relative flex-shrink-0">
        <img
          src={rec.image}
          alt={rec.nombre}
          className="w-12 h-12 rounded-lg object-cover bg-black/30"
          onError={(e) => {
            e.currentTarget.src = avatarFallback(rec.nombre);
          }}
        />
        <div className="absolute -top-1 -left-1 w-5 h-5 rounded-full bg-primary-y text-black text-[10px] font-black flex items-center justify-center">
          {rank}
        </div>
      </div>

      <div className="flex-1 min-w-0">
        <div className="flex items-center justify-between">
          <div className="font-display text-base leading-none truncate">{rec.nombre}</div>
          <div className="font-black text-sm text-primary-y">{rec.match_pct}%</div>
        </div>
        <div className="text-[10px] text-white/40 uppercase tracking-wider mb-1">{rec.role}</div>
        <div className="relative h-1.5 bg-black/40 rounded-full overflow-hidden">
          <div
            className="h-full bg-gradient-to-r from-[#FFCC00] to-[#34D399] progress-bar-fill"
            style={{ width: `${rec.match_pct}%` }}
          />
        </div>
        {rec.reasons?.[0] && (
          <div className="text-[10px] text-white/60 mt-1 truncate">{rec.reasons[0]}</div>
        )}
      </div>
    </div>
  );
}
