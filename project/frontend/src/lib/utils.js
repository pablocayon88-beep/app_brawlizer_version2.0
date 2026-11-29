import { clsx } from "clsx";
import { twMerge } from "tailwind-merge"

export function cn(...inputs) {
  return twMerge(clsx(inputs));
}

/**
 * Avatar de reserva generado en local (SVG en data-URI) con las iniciales del
 * nombre. Sustituye a ui-avatars.com: funciona sin internet y nunca falla.
 */
export function avatarFallback(name = "?", { bg = "#212036", fg = "#FFCC00" } = {}) {
  const letters =
    String(name)
      .replace(/[^\p{L}\p{N}\s]/gu, "")
      .trim()
      .split(/\s+/)
      .map((w) => w[0] || "")
      .join("")
      .slice(0, 2)
      .toUpperCase() || "?";
  const svg =
    `<svg xmlns='http://www.w3.org/2000/svg' width='100' height='100' viewBox='0 0 100 100'>` +
    `<rect width='100' height='100' fill='${bg}'/>` +
    `<text x='50' y='50' dy='.35em' text-anchor='middle' font-family='Arial,sans-serif' ` +
    `font-weight='700' font-size='40' fill='${fg}'>${letters}</text></svg>`;
  return `data:image/svg+xml;utf8,${encodeURIComponent(svg)}`;
}
