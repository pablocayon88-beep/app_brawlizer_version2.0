import React, { useEffect, useState, useCallback } from "react";
import { toast, Toaster } from "sonner";
import Navbar from "../components/Navbar";
import PlayerProfile from "../components/PlayerProfile";
import MapPicker from "../components/MapPicker";
import BrawlerGrid from "../components/BrawlerGrid";
import PickOrder from "../components/PickOrder";
import DraftCoachPanel from "../components/DraftCoachPanel";
import DraftHistory from "../components/DraftHistory";
import Marquee from "../components/Marquee";
import AdBanner from "../components/AdBanner";
import { api } from "../lib/api";

const MAX_PER_TEAM = 3;

// El draft SIEMPRE sigue este orden, sin excepción:
//  1) Fase de bans: 3 bans por equipo, simultáneos (sin turnos entre sí).
//  2) Fase de picks, secuencia 1-2-2-1:
//       first pick elige 1 -> rival elige 2 -> first pick elige 2 -> rival elige el last pick (1)
function buildPickSequence(firstPickSide) {
  const other = firstPickSide === "ally" ? "enemy" : "ally";
  return [firstPickSide, other, other, firstPickSide, firstPickSide, other];
}

// Se muestra en la columna central mientras no haya mapa elegido: bloquea
// bans/picks porque el draft entero depende del tier list de ese mapa.
function MapGate() {
  return (
    <section data-testid="map-gate" className="glass p-10 flex flex-col items-center justify-center text-center gap-3 min-h-[420px]">
      <div className="w-14 h-14 rounded-full bg-[#FFCC00]/10 border border-[#FFCC00]/40 flex items-center justify-center">
        <span className="text-2xl">🗺️</span>
      </div>
      <h3 className="font-display text-2xl">ELIGE UN MAPA PARA EMPEZAR</h3>
      <p className="text-sm text-white/50 max-w-md">
        Todo el draft (bans, picks y probabilidad de victoria) depende del mapa y su tier list.
        Selecciona uno en el panel de la izquierda para desbloquear bans y picks.
      </p>
    </section>
  );
}

export default function DraftCoachPage() {
  const [brawlers, setBrawlers] = useState([]);
  const [maps, setMaps] = useState([]);
  const [modes, setModes] = useState({});
  const [selectedMap, setSelectedMap] = useState(null);
  const [allies, setAllies] = useState([]);
  const [enemies, setEnemies] = useState([]);
  const [allyBans, setAllyBans] = useState([]);
  const [enemyBans, setEnemyBans] = useState([]);
  const [phase, setPhase] = useState("map"); // "map" -> "bans" -> "picks" -> "done"
  const [pickIndex, setPickIndex] = useState(0); // progreso dentro de la secuencia 1-2-2-1
  const [actionLog, setActionLog] = useState([]); // pila para poder deshacer la última acción
  const [firstPick, setFirstPick] = useState("blue"); // "blue" = equipo aliado, "red" = equipo enemigo
  const [activeSlot, setActiveSlot] = useState("ally"); // a qué equipo se le asigna el ban en fase de bans
  const [playerTag, setPlayerTag] = useState("");
  const [player, setPlayer] = useState(null);
  const [ownedBrawlers, setOwnedBrawlers] = useState([]);
  const [useOwnedFilter, setUseOwnedFilter] = useState(true);
  const [result, setResult] = useState(null);
  const [matchResult, setMatchResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [drafts, setDrafts] = useState([]);

  const firstPickSide = firstPick === "blue" ? "ally" : "enemy";
  const pickSequence = React.useMemo(() => buildPickSequence(firstPickSide), [firstPickSide]);
  const currentTurnSide = phase === "picks" ? pickSequence[pickIndex] : null;
  const draftStarted = allyBans.length > 0 || enemyBans.length > 0 || allies.length > 0 || enemies.length > 0;

  useEffect(() => {
    api.brawlers().then((d) => setBrawlers(d.brawlers)).catch(() => toast.error("No pude cargar brawlers"));
    api.maps().then((d) => { setMaps(d.maps); setModes(d.modes); }).catch(() => toast.error("No pude cargar mapas"));
    refreshHistory();
  }, []);

  const refreshHistory = useCallback((tag) => {
    api.listDrafts(tag).then((d) => setDrafts(d.drafts || [])).catch(() => {});
  }, []);

  useEffect(() => {
    if (playerTag && player) refreshHistory(playerTag);
  }, [player, playerTag, refreshHistory]);

  // Elegir mapa es el primer paso obligatorio: hasta que no hay mapa, la fase
  // se queda en "map" y el resto del draft (bans/picks) permanece bloqueado.
  const handleSelectMap = (m) => {
    setSelectedMap(m);
    if (phase === "map") {
      setPhase("bans");
      toast.info(`Mapa elegido: ${m.name} — calculando bans recomendados...`);
    }
  };

  const isBanned = useCallback(
    (name) => allyBans.includes(name) || enemyBans.includes(name),
    [allyBans, enemyBans]
  );
  const isTaken = useCallback(
    (name) => allies.includes(name) || enemies.includes(name),
    [allies, enemies]
  );

  // Click sobre un brawler en la pool. El comportamiento depende de la fase actual:
  // fase "bans" -> banea para el equipo activo (activeSlot). fase "picks" -> el turno
  // manda, no el usuario: se asigna siempre al equipo a quien le toca en pickSequence.
  const handleBrawlerClick = (name) => {
    if (phase === "bans") {
      if (isBanned(name)) return toast.warning("Ese brawler ya está baneado");
      const mySide = activeSlot; // "ally" | "enemy"
      const myBans = mySide === "ally" ? allyBans : enemyBans;
      if (myBans.length >= MAX_PER_TEAM) return toast.warning(`Ya baneaste ${MAX_PER_TEAM} brawlers con este equipo`);
      const setter = mySide === "ally" ? setAllyBans : setEnemyBans;
      const nextBans = [...myBans, name];
      setter(nextBans);
      setActionLog((log) => [...log, { type: "ban", side: mySide, name }]);

      // Auto-avanza a la fase de picks en cuanto los dos equipos completan sus 3 bans
      const otherBans = mySide === "ally" ? enemyBans : allyBans;
      if (nextBans.length >= MAX_PER_TEAM && otherBans.length >= MAX_PER_TEAM) {
        setPhase("picks");
        toast.info("Bans completos — empieza la fase de picks");
      }
      return;
    }

    if (phase === "picks") {
      if (isBanned(name)) return toast.warning("Ese brawler está baneado, no se puede elegir");
      if (isTaken(name)) return; // ya elegido, no-op
      const side = currentTurnSide;
      const setter = side === "ally" ? setAllies : setEnemies;
      const current = side === "ally" ? allies : enemies;
      setter([...current, name]);
      setActionLog((log) => [...log, { type: "pick", side, name }]);
      const nextIndex = pickIndex + 1;
      setPickIndex(nextIndex);
      if (nextIndex >= pickSequence.length) {
        setPhase("done");
      }
      return;
    }
    // phase === "done": el draft ya cerró, no se aceptan más acciones desde la grid
    toast.info("El draft ya está completo. Reinicia para empezar otro.");
  };

  // Deshace la última acción (ban o pick), sea cual sea, y retrocede la fase si hace falta
  const undoLast = () => {
    if (actionLog.length === 0) return;
    const last = actionLog[actionLog.length - 1];
    setActionLog((log) => log.slice(0, -1));
    if (last.type === "ban") {
      if (last.side === "ally") setAllyBans((b) => b.filter((n) => n !== last.name));
      else setEnemyBans((b) => b.filter((n) => n !== last.name));
      if (phase === "picks") setPhase("bans"); // si ya habíamos pasado a picks, retrocedemos
    } else {
      if (last.side === "ally") setAllies((a) => a.filter((n) => n !== last.name));
      else setEnemies((e) => e.filter((n) => n !== last.name));
      setPickIndex((i) => Math.max(0, i - 1));
      if (phase === "done") {
        setPhase("picks");
        setMatchResult(null);
      }
    }
  };

  const resetDraft = () => {
    setAllies([]);
    setEnemies([]);
    setAllyBans([]);
    setEnemyBans([]);
    // El mapa ya elegido se mantiene: no hace falta forzarlo otra vez, así que
    // volvemos directo a "bans" (o a "map" si por lo que sea aún no hay mapa).
    setPhase(selectedMap ? "bans" : "map");
    setPickIndex(0);
    setActionLog([]);
    setActiveSlot("ally");
    setResult(null);
    setMatchResult(null);
    toast.info("Draft reiniciado");
  };

  // --- Auto-análisis: ya no hay botón "calcular". El coach recalcula solo
  // en cuanto cambia el mapa, un ban o un pick, mostrando siempre los
  // mejores bans / el mejor pick según el momento exacto del draft.
  useEffect(() => {
    if (!selectedMap) return; // sin mapa no hay nada que calcular
    if (phase === "map" || phase === "done") return; // "done" usa el matchup final, no esto

    let cancelled = false;
    const t = setTimeout(async () => {
      setLoading(true);
      try {
        const res = await api.recommend({
          mapa: selectedMap.name,
          aliados: allies,
          enemigos: enemies,
          bans: [...allyBans, ...enemyBans],
          first_pick: firstPick,
          owned_brawlers: useOwnedFilter && ownedBrawlers.length > 0 ? ownedBrawlers : null,
        });
        if (!cancelled) setResult(res);
      } catch (e) {
        if (!cancelled) toast.error("Error analizando el draft");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }, 200); // pequeño debounce para no disparar dos veces con clicks muy seguidos

    return () => {
      cancelled = true;
      clearTimeout(t);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedMap, phase, allies, enemies, allyBans, enemyBans, firstPick, useOwnedFilter, ownedBrawlers]);

  // --- Cuando el draft se cierra del todo (6/6 picks), ya no tiene sentido
  // seguir sugiriendo "el mejor pick": lo que se calcula es la probabilidad
  // de victoria final comparando ambos equipos completos.
  useEffect(() => {
    if (phase !== "done" || !selectedMap) return;
    let cancelled = false;
    setLoading(true);
    api
      .evaluate({ mapa: selectedMap.name, aliados: allies, enemigos: enemies })
      .then((res) => {
        if (cancelled) return;
        setMatchResult(res);
        toast.success("¡Draft completo! Probabilidad de victoria calculada.");
      })
      .catch(() => {
        if (!cancelled) toast.error("Error calculando la probabilidad final");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [phase, selectedMap, allies, enemies]);

  const saveDraft = async () => {
    if (!result) return;
    try {
      await api.saveDraft({
        player_tag: playerTag || null,
        mapa: result.map,
        mode: result.mode,
        aliados: allies,
        enemigos: enemies,
        ally_bans: allyBans,
        enemy_bans: enemyBans,
        result: matchResult ? { ...result, matchResult } : result,
      });
      toast.success("Draft guardado");
      refreshHistory(playerTag);
    } catch (e) {
      toast.error("No se pudo guardar");
    }
  };

  const loadDraft = (d) => {
    if (d.mapa && maps.length) {
      const m = maps.find((x) => x.name === d.mapa);
      if (m) setSelectedMap(m);
    }
    setAllies(d.aliados || []);
    setEnemies(d.enemigos || []);
    setAllyBans(d.ally_bans || []);
    setEnemyBans(d.enemy_bans || []);
    // Un draft guardado se considera cerrado: se puede seguir calculando pero no
    // se reanudan turnos a medias (evita estados de secuencia inconsistentes).
    setPhase("done");
    setPickIndex(pickSequence.length);
    setActionLog([]);
    const { matchResult: savedMatch, ...restResult } = d.result || {};
    setResult(Object.keys(restResult).length ? restResult : null);
    setMatchResult(savedMatch || null);
    toast.info("Draft cargado");
  };

  const deleteDraft = async (id) => {
    try {
      await api.deleteDraft(id);
      refreshHistory(playerTag);
      toast.success("Eliminado");
    } catch (e) {
      toast.error("Error");
    }
  };

  const brawlersMap = React.useMemo(() => {
    const m = {};
    brawlers.forEach((b) => (m[b.name.toLowerCase()] = b));
    return m;
  }, [brawlers]);

  return (
    <div data-testid="draft-coach-page" className="min-h-screen">
      <Toaster theme="dark" position="top-right" richColors />
      <Navbar />

      {/* Hero */}
      <section className="max-w-[1800px] mx-auto px-4 md:px-8 pt-8 pb-4">
        <h1 className="font-display text-5xl md:text-7xl leading-none">
          <span className="text-white">DRAFT LIKE</span>{" "}
          <span className="hero-red">A PRO.</span>{" "}
          <span className="hero-outline">WIN RANKED.</span>
        </h1>
        <p className="mt-3 text-white/60 max-w-2xl text-sm md:text-base">
          Picks conscientes del mapa, bans quirúrgicos, y counter-comps calibrados a tu roster — en segundos.
          Tu coach personal de IA para cada partida ranked de Brawl Stars.
        </p>
      </section>

      {/* Ad slot #1: after hero, before dashboard — high visibility, no draft interruption */}
      <AdBanner
        id="ad-top-leaderboard"
        slot={process.env.REACT_APP_AD_SLOT_TOP}
      />

      <div className="max-w-[1800px] mx-auto px-4 md:px-8 pb-8 grid grid-cols-1 xl:grid-cols-12 gap-4">
        {/* Left */}
        <aside className="xl:col-span-3 flex flex-col gap-4">
          <PlayerProfile playerTag={playerTag} setPlayerTag={setPlayerTag} player={player} setPlayer={setPlayer} onBrawlersLoaded={setOwnedBrawlers} />
          <MapPicker maps={maps} modes={modes} selectedMap={selectedMap} setSelectedMap={handleSelectMap} required={phase === "map"} />
          <DraftHistory drafts={drafts} onLoad={loadDraft} onDelete={deleteDraft} />
        </aside>

        {/* Center */}
        <main className="xl:col-span-6 flex flex-col gap-4">
          {phase === "map" ? (
            <MapGate />
          ) : (
            <>
              <PickOrder
                allies={allies}
                enemies={enemies}
                allyBans={allyBans}
                enemyBans={enemyBans}
                phase={phase}
                currentTurnSide={currentTurnSide}
                pickIndex={pickIndex}
                pickSequence={pickSequence}
                firstPick={firstPick}
                setFirstPick={setFirstPick}
                draftStarted={draftStarted}
                onUndo={undoLast}
                onReset={resetDraft}
                canUndo={actionLog.length > 0}
                brawlersMap={brawlersMap}
              />
              <BrawlerGrid
                brawlers={brawlers}
                allies={allies}
                enemies={enemies}
                allyBans={allyBans}
                enemyBans={enemyBans}
                phase={phase}
                currentTurnSide={currentTurnSide}
                pickIndex={pickIndex}
                onBrawlerClick={handleBrawlerClick}
                activeSlot={activeSlot}
                setActiveSlot={setActiveSlot}
              />
            </>
          )}
        </main>

        {/* Right */}
        <aside className="xl:col-span-3">
          <DraftCoachPanel
            phase={phase}
            result={result}
            matchResult={matchResult}
            loading={loading}
            onSave={saveDraft}
            useOwnedFilter={useOwnedFilter}
            setUseOwnedFilter={setUseOwnedFilter}
            ownedCount={ownedBrawlers.length}
          />
        </aside>
      </div>

      <Marquee brawlers={brawlers.slice(0, 40)} />

      {/* Ad slot #2: between marquee and footer — end-of-page, doesn't block flow */}
      <AdBanner
        id="ad-bottom-leaderboard"
        slot={process.env.REACT_APP_AD_SLOT_BOTTOM}
      />

      <footer className="max-w-[1800px] mx-auto px-4 md:px-8 py-6 text-center text-xs text-white/40">
        Brawlyzer · Brawl Stars Draft Intelligence · Powered by tu propia IA heurística
      </footer>
    </div>
  );
}
