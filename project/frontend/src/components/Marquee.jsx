import React from "react";
import { avatarFallback } from "../lib/utils";

export default function Marquee({ brawlers }) {
  if (!brawlers?.length) return null;
  const doubled = [...brawlers, ...brawlers];
  return (
    <div data-testid="marquee" className="w-full overflow-hidden py-4 border-t border-b border-white/5 bg-[#0B0914]/60 backdrop-blur-md">
      <div className="marquee-track gap-4">
        {doubled.map((b, i) => (
          <div key={i} className="flex-shrink-0 w-16 h-16 rounded-xl overflow-hidden bg-[#171626] border border-white/5">
            <img
              src={b.image}
              alt={b.name}
              className="w-full h-full object-cover"
              onError={(e) => {
                e.currentTarget.src = avatarFallback(b.name);
              }}
            />
          </div>
        ))}
      </div>
    </div>
  );
}
