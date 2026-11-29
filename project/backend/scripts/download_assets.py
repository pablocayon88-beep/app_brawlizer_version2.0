"""
Descarga a disco local TODO lo que la app saca de internet, para que despues
funcione sin conexion y sin errores aunque esas paginas caigan:

  * Imagenes de brawlers (borders / borderless / emoji) y de mapas
      -> backend/static/...        (las sirve server.py en /static/...)
  * Fuentes de Google Fonts (Anton, Poppins, Bebas Neue)
      -> frontend/public/fonts/... (+ fonts.css que las enlaza)

Uso (se ejecuta solo en iniciar_proyecto.bat y al arrancar el servidor, pero
tambien puedes lanzarlo a mano):

    cd backend
    python scripts/download_assets.py

Es seguro repetirlo: lo que ya existe y es valido se salta (sin tocar la red);
solo reintenta lo que falte o este corrupto. Si no hay internet y ya esta todo
descargado, no hace nada y no da ningun error.
"""
from __future__ import annotations

import os
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

import requests

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = BACKEND_DIR.parent
STATIC_DIR = BACKEND_DIR / "static"
FONTS_DIR = PROJECT_DIR / "frontend" / "public" / "fonts"
sys.path.insert(0, str(BACKEND_DIR))

TIMEOUT = 15
MAX_RETRIES = 3
# Algunos CDN rechazan el User-Agent por defecto de "requests".
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    )
}
# Base remota (se puede cambiar por variable de entorno, util para pruebas).
BRAWLIFY_CDN = os.getenv("BRAWLIFY_CDN", "https://cdn.brawlify.com").rstrip("/")

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
FONT_FAMILIES = [
    "Anton",
    "Poppins:wght@300;400;500;600;700;800;900",
    "Bebas+Neue",
]
# Solo los subsets que necesita una app en espanol/ingles.
FONT_SUBSETS = {"latin", "latin-ext"}


# ----------------------------------------------------------------------
# Utilidades
# ----------------------------------------------------------------------
def _valid_png(path: Path) -> bool:
    try:
        if path.stat().st_size < 64:
            return False
        with open(path, "rb") as f:
            return f.read(8) == PNG_MAGIC
    except OSError:
        return False


def _get(url: str, **kw) -> requests.Response:
    last: Exception | None = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = requests.get(url, timeout=TIMEOUT, headers=_HEADERS, **kw)
            resp.raise_for_status()
            return resp
        except Exception as exc:  # noqa: BLE001
            last = exc
            if attempt < MAX_RETRIES:
                time.sleep(1.5 * attempt)
    raise last  # type: ignore[misc]


def _write_atomic(dest: Path, data: bytes) -> None:
    """Escribe en un .part y renombra: nunca queda un archivo a medias."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    tmp.write_bytes(data)
    tmp.replace(dest)


def _download_png(url: str, dest: Path) -> str:
    """Devuelve 'ok', 'skip' o 'error'."""
    if _valid_png(dest):
        return "skip"
    try:
        data = _get(url).content
        if not data.startswith(PNG_MAGIC):
            raise ValueError("la respuesta no es un PNG valido")
        _write_atomic(dest, data)
        return "ok"
    except Exception as exc:  # noqa: BLE001
        print(f"  x Fallo con {url}: {exc}")
        return "error"


def _online() -> bool:
    """True si hay conexion con el CDN (cualquier respuesta HTTP cuenta)."""
    try:
        requests.head(BRAWLIFY_CDN, timeout=5, headers=_HEADERS, allow_redirects=True)
        return True
    except requests.RequestException:
        return False


# ----------------------------------------------------------------------
# Imagenes de brawlers y mapas
# ----------------------------------------------------------------------
def _image_jobs() -> List[Tuple[str, Path]]:
    from data.brawlers import BRAWLERS_ENRICHED  # noqa: E402
    from data.maps import MAPS  # noqa: E402

    jobs: List[Tuple[str, Path]] = []
    for b in BRAWLERS_ENRICHED:
        bid = b["sc_id"] if "sc_id" in b else b["id"]
        for kind in ("borders", "borderless", "emoji"):
            jobs.append((
                f"{BRAWLIFY_CDN}/brawlers/{kind}/{bid}.png",
                STATIC_DIR / "brawlers" / kind / f"{bid}.png",
            ))
    for m in MAPS:
        jobs.append((
            f"{BRAWLIFY_CDN}/maps/regular/{m['id']}.png",
            STATIC_DIR / "maps" / "regular" / f"{m['id']}.png",
        ))
    return jobs


def missing_images() -> List[Tuple[str, Path]]:
    """Imagenes que faltan o estan corruptas (solo mira el disco)."""
    return [(u, d) for u, d in _image_jobs() if not _valid_png(d)]


# ----------------------------------------------------------------------
# Fuentes (Google Fonts -> disco local)
# ----------------------------------------------------------------------
_FACE_RE = re.compile(r"/\*\s*([\w-]+)\s*\*/\s*(@font-face\s*\{[^}]*\})", re.S)
_URL_RE = re.compile(r"url\((https://[^)]+?\.woff2)\)")


def fonts_ready() -> bool:
    css = FONTS_DIR / "fonts.css"
    if not css.exists():
        return False
    text = css.read_text(encoding="utf-8")
    files = re.findall(r"url\(([^)]+\.woff2)\)", text)
    return bool(files) and all((FONTS_DIR / f).exists() for f in files)


def download_fonts() -> str:
    """Descarga las fuentes y genera fonts/fonts.css. 'ok', 'skip' o 'error'."""
    if fonts_ready():
        return "skip"
    try:
        blocks: List[str] = []
        for fam in FONT_FAMILIES:
            css = _get(f"https://fonts.googleapis.com/css2?family={fam}&display=swap").text
            for subset, face in _FACE_RE.findall(css):
                if subset not in FONT_SUBSETS:
                    continue
                m = _URL_RE.search(face)
                if not m:
                    continue
                remote = m.group(1)
                # nombre local estable y unico: familia-peso-subset-hash.woff2
                fam_name = re.search(r"font-family:\s*'([^']+)'", face).group(1).replace(" ", "")
                weight = re.search(r"font-weight:\s*(\d+)", face)
                local = f"{fam_name}-{weight.group(1) if weight else '400'}-{subset}.woff2"
                dest = FONTS_DIR / local
                if not dest.exists() or dest.stat().st_size < 256:
                    _write_atomic(dest, _get(remote).content)
                blocks.append(face.replace(remote, local))
        if not blocks:
            raise ValueError("Google Fonts no devolvio ninguna fuente utilizable")
        _write_atomic(FONTS_DIR / "fonts.css", ("\n".join(blocks) + "\n").encode("utf-8"))
        return "ok"
    except Exception as exc:  # noqa: BLE001
        print(f"  x No se pudieron descargar las fuentes: {exc}")
        return "error"


# ----------------------------------------------------------------------
# Punto de entrada
# ----------------------------------------------------------------------
def run(verbose: bool = True) -> Dict[str, int]:
    stats = {"ok": 0, "skip": 0, "error": 0}

    jobs = _image_jobs()
    pending = [(u, d) for u, d in jobs if not _valid_png(d)]
    stats["skip"] += len(jobs) - len(pending)
    need_fonts = not fonts_ready()

    if (pending or need_fonts) and not _online():
        if verbose:
            print("Sin conexion a internet: se reintentara en el proximo arranque "
                  f"({len(pending)} imagenes pendientes).")
        stats["error"] += len(pending) + (1 if need_fonts else 0)
        return stats

    if pending and verbose:
        print(f"Descargando {len(pending)} imagenes que faltan (de {len(jobs)})...")
    consecutive_errors = 0
    for i, (url, dest) in enumerate(pending):
        result = _download_png(url, dest)
        stats[result] += 1
        consecutive_errors = consecutive_errors + 1 if result == "error" else 0
        if consecutive_errors >= 5:  # se cayo la conexion: no seguir golpeando
            rest = len(pending) - i - 1
            stats["error"] += rest
            if verbose:
                print(f"  Demasiados fallos seguidos; se aborta ({rest} pendientes para el proximo arranque).")
            break

    if need_fonts and verbose:
        print("Descargando fuentes...")
    stats[download_fonts()] += 1

    if verbose:
        print(f"\nListo. Nuevas: {stats['ok']} | Ya existian: {stats['skip']} | Fallos: {stats['error']}")
        if stats["error"]:
            print("Revisa tu conexion y vuelve a ejecutar: solo reintenta lo que fallo.")
    return stats


def needs_download() -> bool:
    try:
        return bool(missing_images()) or not fonts_ready()
    except Exception:  # noqa: BLE001
        return False


if __name__ == "__main__":
    run()
    sys.exit(0)  # nunca rompe el arranque del proyecto aunque no haya internet
