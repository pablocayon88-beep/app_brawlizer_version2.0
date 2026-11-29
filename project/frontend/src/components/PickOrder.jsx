import React from "react";
import { Shield, Sword, X, Ban, Undo2, RotateCcw, Lock } from "lucide-react";
import { avatarFallback } from "../lib/utils";

const BAN_SLOTS = ["1", "2", "3"];
const PICK_SLOTS = ["1", "2", "3"];

export default function PickOrder({
  allies,
  enemies,
  allyBans,
  enemyBans,
  phase,
  currentTurnSide,
  pickIndex,
  pickSequence,
  firstPick,
  setFirstPick,
  draftStarted,
  onUndo,
  onReset,
  canUndo,
  brawlersMap,
}) {
  return (
    <section data-testid="pick-order" className="glass p-5">
      <div className="flex items-center justify-between mb-3 flex-wrap gap-2">
        <h3 className="font-display text-2xl">PICK ORDER</h3>

        <div className="flex items-center gap-2">
          <div
            className={`flex bg-[#171626] rounded-lg p-1 ${draftStarted ? "opacity-50" : ""}`}
            title={draftStarted ? "Bloqueado: reinicia el draft para cambiar quién tiene first pick" : ""}
          >
            <button
              data-testid="first-pick-blue"
              onClick={() => !draftStarted && setFirstPick("blue")}
              disabled={draftStarted}
              className={`px-3 py-1.5 text-xs font-bold rounded-md transition flex items-center gap-1.5 disabled:cursor-not-allowed ${
                firstPick === "blue" ? "bg-[#007AFF] text-white glow-blue" : "text-white/60"
              }`}
            >
              <Shield className="w-3.5 h-3.5" /> AZUL 1º
            </button>
            <button
              data-testid="first-pick-red"
              onClick={() => !draftStarted && setFirstPick("red")}
              disabled={draftStarted}
              className={`px-3 py-1.5 text-xs font-bold rounded-md transition flex items-center gap-1.5 disabled:cursor-not-allowed ${
                firstPick === "red" ? "bg-[#FF3B30] text-white glow-red" : "text-white/60"
              }`}
            >
              <Sword className="w-3.5 h-3.5" /> ROJO 1º
            </button>
          </div>

          <button
            data-testid="undo-last-btn"
            onClick={onUndo}
            disabled={!canUndo}
            title="Deshacer última acción"
            className="p-2 rounded-lg bg-[#171626] hover:bg-white/10 transition disabled:opacity-30 disabled:cursor-not-allowed"
          >
            <Undo2 className="w-4 h-4 text-white/70" />
          </button>
          <button
            data-testid="reset-draft-btn"
            onClick={onReset}
            title="Reiniciar draft completo"
            className="p-2 rounded-lg bg-[#171626] hover:bg-red-500/20 transition"
          >
            <RotateCcw className="w-4 h-4 text-white/70" />
          </button>
        </div>
      </div>

      <PhaseBanner phase={phase} currentTurnSide={currentTurnSide} pickIndex={pickIndex} pickSequence={pickSequence} />

      {/* Fila de bans: 3 por equipo, simultáneos */}
      <div className="grid grid-cols-[1fr_auto_1fr] gap-4 items-center mb-4">
        <BanColumn side="ally" bans={allyBans} color="#007AFF" label="BANS ALIADO" brawlersMap={brawlersMap} />
        <div className="text-[10px] font-bold uppercase tracking-widest text-white/30">Fase 1</div>
        <BanColumn side="enemy" bans={enemyBans} color="#FF3B30" label="BANS ENEMIGO" brawlersMap={brawlersMap} />
      </div>

      {/* Fila de picks: secuencia 1-2-2-1 */}
      <div className="grid grid-cols-[1fr_auto_1fr] gap-4 items-center">
        <TeamColumn
          side="ally"
          picks={allies}
          slots={PICK_SLOTS}
          color="#007AFF"
          label="EQUIPO ALIADO"
          brawlersMap={brawlersMap}
          isCurrentTurn={currentTurnSide === "ally"}
        />
        <div className="font-display text-3xl text-white/30">VS</div>
        <TeamColumn
          side="enemy"
          picks={enemies}
          slots={PICK_SLOTS}
          color="#FF3B30"
          label="EQUIPO ENEMIGO"
          brawlersMap={brawlersMap}
          isCurrentTurn={currentTurnSide === "enemy"}
        />
      </div>
    </section>
  );
}

function PhaseBanner({ phase, currentTurnSide, pickIndex, pickSequence }) {
  if (phase === "bans") {
    return (
      <div className="flex items-center gap-2 mb-4 bg-[#2a1414] border border-red-500/30 rounded-lg px-3 py-2">
        <Ban className="w-4 h-4 text-red-400 flex-shrink-0" />
        <span className="text-xs font-bold uppercase tracking-wider text-red-300">
          Fase de bans — cada equipo banea 3 (simultáneo)
        </span>
      </div>
    );
  }
  if (phase === "picks") {
    const color = currentTurnSide === "ally" ? "#007AFF" : "#FF3B30";
    const label = currentTurnSide === "ally" ? "EQUIPO ALIADO" : "EQUIPO ENEMIGO";
    const step = pickIndex + 1;
    const total = pickSequence?.length || 6;
    return (
      <div
        className="flex items-center gap-2 mb-4 rounded-lg px-3 py-2 border"
        style={{ borderColor: `${color}66`, backgroundColor: `${color}1A` }}
      >
        <span className="relative flex h-2.5 w-2.5 flex-shrink-0">
          <span
            className="animate-ping absolute inline-flex h-full w-full rounded-full opacity-75"
            style={{ backgroundColor: color }}
          />
          <span className="relative inline-flex rounded-full h-2.5 w-2.5" style={{ backgroundColor: color }} />
        </span>
        <span className="text-xs font-bold uppercase tracking-wider" style={{ color }}>
          Turno de {label} — pick {step} de {total}
        </span>
      </div>
    );
  }
  return (
    <div className="flex items-center gap-2 mb-4 bg-[#14231a] border border-emerald-500/30 rounded-lg px-3 py-2">
      <Lock className="w-4 h-4 text-emerald-400 flex-shrink-0" />
      <span className="text-xs font-bold uppercase tracking-wider text-emerald-300">
        Draft completo — calcula tu jugada final o reinicia
      </span>
    </div>
  );
}

function BanColumn({ side, bans, color, label, brawlersMap }) {
  return (
    <div>
      <div className="text-[10px] font-bold uppercase tracking-widest mb-1.5" style={{ color }}>
        {label}
      </div>
      <div className="grid grid-cols-3 gap-1.5">
        {BAN_SLOTS.map((s, i) => {
          const name = bans[i];
          const b = name && brawlersMap ? brawlersMap[name.toLowerCase()] : null;
          return (
            <div
              key={s}
              data-testid={`ban-slot-${side}-${s}`}
              className="relative aspect-square rounded-md bg-[#171626] border border-white/5 overflow-hidden"
            >
              {name ? (
                <>
                  <img
                    src={b?.image || avatarFallback(name, { fg: "#FF3B30" })}
                    alt={name}
                    className="w-full h-full object-cover brawler-banned"
                    onError={(e) => {
                      e.currentTarget.src = avatarFallback(name, { fg: "#FF3B30" });
                    }}
                  />
                  <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
                    <Ban className="w-5 h-5 text-red-500/90" strokeWidth={3} />
                  </div>
                </>
              ) : (
                <div className="w-full h-full flex items-center justify-center text-white/20 text-sm font-display">
                  {s}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

function TeamColumn({ side, picks, slots, color, label, brawlersMap, isCurrentTurn }) {
  return (
    <div>
      <div className="flex items-center gap-1.5 mb-2">
        <div className="text-xs font-bold uppercase tracking-widest" style={{ color }}>
          {label}
        </div>
        {isCurrentTurn && (
          <span className="text-[9px] font-black uppercase px-1.5 py-0.5 rounded" style={{ backgroundColor: color, color: "#0B0A14" }}>
            Eligiendo
          </span>
        )}
      </div>
      <div className="grid grid-cols-3 gap-2">
        {slots.map((s, i) => {
          const name = picks[i];
          const b = name && brawlersMap ? brawlersMap[name.toLowerCase()] : null;
          return (
            <div
              key={s}
              data-testid={`slot-${side}-${s}`}
              className="relative aspect-square rounded-lg bg-[#171626] border border-white/5 overflow-hidden group"
              style={name ? { outline: `2px solid ${color}` } : {}}
            >
              {name ? (
                <>
                  <img
                    src={b?.image || avatarFallback(name)}
                    alt={name}
                    className="w-full h-full object-cover"
                    onError={(e) => {
                      e.currentTarget.src = avatarFallback(name);
                    }}
                  />
                  <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/90 to-transparent px-1 py-0.5">
                    <div className="text-[9px] font-bold uppercase truncate">{name}</div>
                  </div>
                </>
              ) : (
                <div className="w-full h-full flex items-center justify-center text-white/30 text-2xl font-display">
                  {s}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
