"""
Descarga el modelo de IA (ia_brawl_stars.pkl, ~975 MB) UNA sola vez desde una
URL directa y lo deja en backend/ml_model/. A partir de ahi se carga siempre
desde disco, sin internet.

Configuracion (en backend/.env):

    IA_MODEL_URL=https://.../ia_brawl_stars.pkl      # enlace DIRECTO al archivo
    IA_MODEL_SHA256=                                  # opcional: verifica integridad

Caracteristicas:
  * Reanuda si se corta la conexion (archivo .part + cabecera Range).
  * Comprueba el tamano final (y el SHA-256 si lo defines) antes de dar el
    archivo por bueno; nunca deja un .pkl a medias con el nombre final.
  * No funciona con enlaces "de pagina" (Google Drive / Dropbox con vista
    previa): hace falta un enlace que descargue el fichero directamente.

Uso manual:  python scripts/download_model.py
"""
from __future__ import annotations

import hashlib
import os
import sys
import time
from pathlib import Path

import requests

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DIR = BACKEND_DIR / "ml_model"
MODEL_NAME = "ia_brawl_stars.pkl"
CHUNK = 1 << 20  # 1 MiB
MAX_RETRIES = 6


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def ensure_model(url: str, dest: Path, sha256: str = "") -> Path:
    """Garantiza que `dest` existe y esta completo. Lanza excepcion si no puede."""
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    if not url:
        raise FileNotFoundError(f"{dest} no existe y no hay IA_MODEL_URL definida")

    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    last: Exception | None = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            have = part.stat().st_size if part.exists() else 0
            headers = {"Range": f"bytes={have}-"} if have else {}
            with requests.get(url, stream=True, timeout=30, headers=headers) as r:
                if r.status_code == 416:  # el .part ya esta completo
                    break
                r.raise_for_status()
                if have and r.status_code != 206:  # el servidor no admite reanudar
                    have = 0
                length = int(r.headers.get("Content-Length", 0))
                expected = have + length if length else 0
                print(f"[IA] Descargando modelo (intento {attempt}/{MAX_RETRIES})"
                      f"{f' - {expected / 1048576:.0f} MB' if expected else ''}...")
                done = have
                with open(part, "ab" if have else "wb") as f:
                    for chunk in r.iter_content(CHUNK):
                        if chunk:
                            f.write(chunk)
                            done += len(chunk)
                if expected and done != expected:
                    raise IOError(f"descarga incompleta ({done} de {expected} bytes)")
            break
        except Exception as exc:  # noqa: BLE001
            last = exc
            print(f"[IA] Fallo en la descarga: {exc}")
            if attempt == MAX_RETRIES:
                raise RuntimeError(
                    f"No se pudo descargar el modelo tras {MAX_RETRIES} intentos: {exc}. "
                    f"Lo descargado se conserva y se reanudara en el proximo arranque."
                ) from exc
            time.sleep(2 * attempt)

    if sha256 and _sha256(part).lower() != sha256.lower():
        part.unlink(missing_ok=True)
        raise RuntimeError("El SHA-256 del modelo descargado no coincide con IA_MODEL_SHA256; se ha descartado.")
    part.replace(dest)
    print(f"[IA] Modelo guardado en {dest}")
    return dest


if __name__ == "__main__":
    try:
        from dotenv import load_dotenv
        load_dotenv(BACKEND_DIR / ".env")
    except Exception:  # noqa: BLE001
        pass
    target = Path(os.environ.get("IA_MODEL_DIR", str(DEFAULT_DIR))) / MODEL_NAME
    try:
        ensure_model(os.environ.get("IA_MODEL_URL", "").strip(), target, os.environ.get("IA_MODEL_SHA256", "").strip())
    except Exception as exc:  # noqa: BLE001
        print(f"[IA] {exc}")
        sys.exit(1)
