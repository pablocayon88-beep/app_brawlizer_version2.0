import React, { useState, useMemo } from "react";
import { Map as MapIcon, ChevronDown } from "lucide-react";

export default function MapPicker({ maps, modes, selectedMap, setSelectedMap, required }) {
  const [openMode, setOpenMode] = useState(Object.keys(modes || {})[0] || "");

  const grouped = useMemo(() => {
    const g = {};
    (maps || []).forEach((m) => {
      if (!g[m.mode]) g[m.mode] = [];
      g[m.mode].push(m);
    });
    return g;
  }, [maps]);

  const modeKeys = Object.keys(grouped);

  return (
    <section
      data-testid="map-picker"
      className={`glass p-5 ${required ? "ring-2 ring-[#FFCC00] pulse-glow" : ""}`}
    >
      <div className="flex items-center justify-between mb-3">
        <h3 className="font-display text-xl">MAPA</h3>
        <MapIcon className="w-5 h-5 text-primary-y" />
      </div>

      {required && (
        <div
          data-testid="map-required-hint"
          className="mb-3 rounded-lg bg-[#FFCC00]/10 border border-[#FFCC00]/40 px-3 py-2 text-xs font-bold text-primary-y"
        >
          Paso 1: elige un mapa para desbloquear bans y picks
        </div>
      )}

      {selectedMap && (
        <div className="mb-3 rounded-xl overflow-hidden bg-black/40 relative fade-up">
          <img
            src={selectedMap.image}
            alt={selectedMap.name}
            className="w-full h-32 object-cover"
            onError={(e) => (e.currentTarget.style.opacity = 0)}
          />
          <div className="absolute inset-0 bg-gradient-to-t from-black/80 to-transparent" />
          <div className="absolute bottom-0 left-0 right-0 p-3">
            <div className="font-display text-lg leading-tight">{selectedMap.name}</div>
            <div className="text-xs" style={{ color: modes[selectedMap.mode]?.color || "#FFCC00" }}>
              {selectedMap.mode}
            </div>
          </div>
        </div>
      )}

      <div className="space-y-2 max-h-[240px] overflow-y-auto pr-1">
        {modeKeys.map((mode) => (
          <div key={mode} className="rounded-lg bg-[#171626] overflow-hidden">
            <button
              data-testid={`mode-${mode.replace(/\s/g, "-").toLowerCase()}`}
              onClick={() => setOpenMode(openMode === mode ? "" : mode)}
              className="w-full flex items-center justify-between px-3 py-2 text-sm font-semibold hover:bg-white/5"
            >
              <span style={{ color: modes[mode]?.color || "#FFCC00" }}>{mode}</span>
              <ChevronDown className={`w-4 h-4 transition ${openMode === mode ? "rotate-180" : ""}`} />
            </button>
            {openMode === mode && (
              <div className="grid grid-cols-2 gap-1.5 p-2">
                {grouped[mode].map((m) => (
                  <button
                    key={m.name + m.image}
                    data-testid={`map-${m.name.replace(/[^a-zA-Z0-9]+/g, "-").toLowerCase()}`}
                    onClick={() => setSelectedMap(m)}
                    className={`rounded-md overflow-hidden relative aspect-[4/3] group ${
                      selectedMap?.name === m.name ? "ring-2 ring-[#FFCC00]" : "ring-1 ring-white/5"
                    }`}
                  >
                    <img src={m.image} alt={m.name} className="w-full h-full object-cover group-hover:scale-105 transition" />
                    <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/90 to-transparent px-1.5 py-1">
                      <div className="text-[10px] leading-tight font-semibold truncate">{m.name}</div>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
