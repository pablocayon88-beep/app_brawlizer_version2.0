import React from "react";
import { History, Trash2 } from "lucide-react";

export default function DraftHistory({ drafts, onLoad, onDelete }) {
  return (
    <section data-testid="draft-history" className="glass p-5">
      <div className="flex items-center justify-between mb-3">
        <h3 className="font-display text-xl">HISTORIAL</h3>
        <History className="w-5 h-5 text-primary-y" />
      </div>

      {(!drafts || drafts.length === 0) && (
        <div className="text-xs text-white/40 text-center py-4">Aún no tienes drafts guardados.</div>
      )}

      <div className="space-y-2 max-h-[240px] overflow-y-auto pr-1">
        {drafts?.map((d) => (
          <div key={d.id} data-testid={`history-item-${d.id}`} className="bg-[#171626] rounded-lg p-2.5 flex items-center gap-2 group">
            <button className="flex-1 text-left" onClick={() => onLoad(d)}>
              <div className="text-xs font-bold truncate">{d.mapa || "Sin mapa"}</div>
              <div className="text-[10px] text-white/40">
                {d.mode} · {new Date(d.created_at).toLocaleDateString()}
              </div>
              <div className="text-[10px] text-primary-y mt-0.5">
                Top: {d.result?.recomendaciones?.[0]?.nombre || "—"}
              </div>
            </button>
            <button
              onClick={() => onDelete(d.id)}
              className="p-1.5 rounded hover:bg-red-500/20 opacity-0 group-hover:opacity-100 transition"
            >
              <Trash2 className="w-3.5 h-3.5 text-red-400" />
            </button>
          </div>
        ))}
      </div>
    </section>
  );
}
