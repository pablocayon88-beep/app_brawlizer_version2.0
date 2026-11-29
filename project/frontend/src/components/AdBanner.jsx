import React, { useEffect, useRef } from "react";

/**
 * Reusable CPM ad banner slot.
 *
 * Para activar los anuncios, añade esto al `.env` del frontend y reinicia:
 *   REACT_APP_ADSENSE_CLIENT     = "ca-pub-XXXXXXXXXXXXXXXX"   (Google AdSense publisher ID)
 *   REACT_APP_AD_SLOT_TOP        = "1234567890"                (numeric slot for top banner)
 *   REACT_APP_AD_SLOT_BOTTOM     = "0987654321"                (numeric slot for bottom banner)
 *
 * Loads adsbygoogle.js on demand. Returns null if not configured (no empty boxes).
 * For non-AdSense networks (Adsterra, PropellerAds, Ezoic, Adsense alternatives),
 * replace the <ins> block with the HTML snippet the network gives you.
 */
let scriptLoaded = false;

function loadAdSenseScript(client) {
  if (scriptLoaded || typeof document === "undefined") return;
  scriptLoaded = true;
  const s = document.createElement("script");
  s.async = true;
  s.crossOrigin = "anonymous";
  s.src = `https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=${client}`;
  document.head.appendChild(s);
}

export default function AdBanner({ slot, id, className = "", label = "Publicidad" }) {
  const client = process.env.REACT_APP_ADSENSE_CLIENT;
  const insRef = useRef(null);

  useEffect(() => {
    if (!client || !slot) return;
    loadAdSenseScript(client);
    const t = setTimeout(() => {
      try {
        // eslint-disable-next-line no-undef
        (window.adsbygoogle = window.adsbygoogle || []).push({});
      } catch (e) {
        /* ignore duplicate push on hot reload */
      }
    }, 300);
    return () => clearTimeout(t);
  }, [client, slot]);

  if (!client || !slot) return null;

  return (
    <div
      data-testid={id || `ad-slot-${slot}`}
      className={`w-full max-w-[1800px] mx-auto px-4 md:px-8 my-4 ${className}`}
    >
      <div className="text-[10px] uppercase tracking-widest text-white/30 mb-1 text-center">
        {label}
      </div>
      <div className="glass overflow-hidden flex items-center justify-center min-h-[90px]">
        <ins
          ref={insRef}
          className="adsbygoogle"
          style={{ display: "block", width: "100%", minHeight: 90 }}
          data-ad-client={client}
          data-ad-slot={slot}
          data-ad-format="auto"
          data-full-width-responsive="true"
        />
      </div>
    </div>
  );
}
