"""Brawl Stars maps by game mode. Ranked mode pool, Season 54 (Royal Academy) as of September 20, 2026.
Ranked ahora corre 6 modos de juego con 3 mapas cada uno (18 mapas totales): Gem Grab,
Brawl Ball, Hot Zone, Bounty, Knockout y Heist. Hot Zone se incorporó a Ranked en esta
temporada (antes no estaba). Wipeout y Duel siguen sin estar en la rotación de Ranked.
"""

MODES = {
    "Gem Grab": {
        "color": "#9333EA",
        "icon": "gem",
        "description": "Recolecta 10 gemas y aguanta el conteo. Necesitas control de mapa.",
    },
    "Brawl Ball": {
        "color": "#3B82F6",
        "icon": "football",
        "description": "Marca 2 goles. Necesitas kickers y tanques.",
    },
    "Knockout": {
        "color": "#EAB308",
        "icon": "skull",
        "description": "Elimina al equipo enemigo. Sin respawn. Rondas cortas.",
    },
    "Bounty": {
        "color": "#F59E0B",
        "icon": "star",
        "description": "Acumula estrellas eliminando enemigos. Sin morir.",
    },
    "Heist": {
        "color": "#EF4444",
        "icon": "safe",
        "description": "Destruye la caja fuerte enemiga. Alta prioridad de daño.",
    },
    "Hot Zone": {
        "color": "#22C55E",
        "icon": "target",
        "description": "Controla la(s) zona(s) hasta acumular 100s. Necesitas control de área constante.",
    },
}

import os

# Misma idea que en data/brawlers.py: el frontend carga las imágenes desde
# tu propio backend (backend/static/), no desde internet. El id es la
# fuente de verdad; backend/scripts/download_assets.py usa ese mismo id
# para saber qué descargar de cdn.brawlify.com la primera vez.
ASSETS_BASE_URL = os.getenv("ASSETS_BASE_URL", "http://localhost:8000/static")

_MAP_DEFS = [
    # (nombre, modo, id numérico de brawlify)
    ("Double Swoosh", "Gem Grab", "15000115"),
    ("Gem Fort", "Gem Grab", "15000010"),
    ("Hard Rock Mine", "Gem Grab", "15000007"),
    ("Center Stage", "Brawl Ball", "15000132"),
    ("Pinball Dreams", "Brawl Ball", "15000118"),
    ("Sneaky Fields", "Brawl Ball", "15000050"),
    ("Dueling Beetles", "Hot Zone", "15000306"),
    ("Quick Travel", "Hot Zone", "15000350"),
    ("Ring of Fire", "Hot Zone", "15000300"),
    ("Hideout", "Bounty", "15000022"),
    ("Layer Cake", "Bounty", "15000082"),
    ("Shooting Star", "Bounty", "15000005"),
    ("Belle's Rock", "Knockout", "15000368"),
    ("Flaring Phoenix", "Knockout", "15000440"),
    ("New Horizons", "Knockout", "15000703"),
    ("Bridge Too Far", "Heist", "15000072"),
    ("Hot Potato", "Heist", "15000053"),
    ("Safe Zone", "Heist", "15000019"),
]

MAPS = [
    {
        "id": map_id,
        "name": name,
        "mode": mode,
        "image": f"{ASSETS_BASE_URL}/maps/regular/{map_id}.png",
    }
    for name, mode, map_id in _MAP_DEFS
]

# Si algún mapa usa un modo que no está en MODES (por ejemplo, tras renombrar
# una key de MODES sin actualizar _MAP_DEFS), es mejor fallar aquí, alto y
# claro, que dejarlo pasar y que ese mapa aparezca sin color/icono/descripción
# más adelante sin que se sepa por qué.
_modos_usados = {m["mode"] for m in MAPS}
_modos_faltantes = _modos_usados - set(MODES.keys())
if _modos_faltantes:
    raise ValueError(
        f"data/maps.py: estos modos se usan en _MAP_DEFS pero no existen en "
        f"MODES: {_modos_faltantes}. Revisa que los nombres coincidan exactamente."
    )


def find_map(name: str):
    if not name:
        return None
    n = name.strip().lower()
    for m in MAPS:
        if m["name"].lower() == n:
            return m
    return None


def find_mode_for_map(map_name: str) -> str:
    m = find_map(map_name)
    return m["mode"] if m else "Gem Grab"
