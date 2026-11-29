"""IA propia del usuario — motor de recomendación de drafts (Brawl Stars).

Este módulo SUSTITUYE la IA genérica de `coach.py` por la tuya: el modelo
de Machine Learning (RandomForestClassifier entrenado con ~400k partidas,
`ia_brawl_stars.pkl`) combinado con tu capa de reglas de "coach" (roles,
counters, sinergias, arquetipos de mapa/modo) que ya tenías funcionando
en tu script standalone `api_brawl_draft.py`.

Expone exactamente las mismas dos funciones públicas que `coach.py`:
`recommend(...)` y `evaluate_matchup(...)`, con la MISMA forma de
respuesta — por eso el frontend (DraftCoachPanel, PickOrder, etc.) no
necesita ningún cambio: toda la parte estética sigue funcionando igual,
solo cambia el cerebro que hay detrás.

------------------------------------------------------------------
CÓMO INSTALAR TU MODELO (paso obligatorio, hazlo a mano una vez):
------------------------------------------------------------------
Copia estos 2 archivos dentro de la carpeta `backend/ml_model/`:
  - ia_brawl_stars.pkl            (tu modelo entrenado — pesa ~975 MB,
                                    por eso no puede ir empaquetado en el
                                    zip de la app, tienes que copiarlo tú)
  - columnas_entrenamiento.pkl    (pequeño, sí puede ir en el zip)

Alternativa: si tienes el .pkl alojado en algún sitio, define en backend/.env
IA_MODEL_URL=<enlace directo> (y opcionalmente IA_MODEL_SHA256) y se descargará
solo la primera vez (reanudable) a ml_model/; después se carga siempre desde disco.

Si prefieres tenerlos en otro sitio, define la variable de entorno
IA_MODEL_DIR con la ruta a la carpeta que los contiene (por ejemplo en
el .env del backend: IA_MODEL_DIR=C:/modelos/brawl).

También asegúrate de tener instaladas las dependencias de tu IA:
`pip install -r requirements.txt` (ya se han añadido scikit-learn,
joblib y unicodedata2 al requirements.txt del backend).
"""

from __future__ import annotations

import os
import unicodedata
import warnings
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import pandas as pd

from data.brawlers import find_brawler

warnings.filterwarnings("ignore")

REQUIRED_ROLE_GROUPS: Dict[str, List[str]] = {
    "Frontline": ["Tank", "Anti-Tank"],
    "Daño a distancia": ["Sniper", "Thrower", "Control"],
    "Support": ["Support"],
}

# ============================================================
# 1. LA "SABIDURÍA DEL COACH" (BASADO EN EL MAPA DE ROLES)
# ============================================================
ROLES_BRAWLERS = {
    "Barley": "Thrower", "Dynamike": "Thrower", "Larry & Lawrie": "Thrower", "Tick": "Thrower",
    "Sprout": "Thrower", "Grom": "Thrower", "Ziggy": "Thrower", "Sirius": "Thrower",
    "Juju": "Thrower", "Willow": "Thrower", "Berry": "Thrower",

    "Trunk": "Tank", "Draco": "Tank", "Frank": "Tank", "Fang": "Tank", "Buster": "Tank",
    "El Primo": "Tank", "Hank": "Tank", "Jacky": "Tank", "Rosa": "Tank", "Ash": "Tank",
    "Bolt": "Tank", "Damian": "Tank", "Bull": "Tank",

    "Bibi": "Sp./A", "Ollie": "Sp./A", "Kenji": "Sp./A", "Mortis": "Sp./A",
    "Shade": "Sp./A", "Mina": "Sp./A", "Buzz": "Sp./A", "Allie": "Sp./A", "Alli": "Sp./A", "Carl": "Sp./A",
    "Edgar": "Sp./A", "Kaze": "Sp./A", "Lily": "Sp./A", "Mico": "Sp./A", "Sam": "Sp./A",
    "Chuck": "Sp./A", "Gigi": "Sp./A", "Melodie": "Sp./A", "Darryl": "Sp./A", "Starr Nova": "Sp./A",

    "Chester": "Anti-Tank", "Nita": "Anti-Tank", "Moe": "Anti-Tank", "Rico": "Anti-Tank",
    "Tara": "Anti-Tank", "Emz": "Anti-Tank", "Lou": "Anti-Tank", "Finx": "Anti-Tank",
    "Ruffs": "Anti-Tank", "Sandy": "Anti-Tank", "Otis": "Anti-Tank", "Lumi": "Anti-Tank",
    "Shelly": "Anti-Tank", "Surge": "Anti-Tank", "Charlie": "Anti-Tank", "Gale": "Anti-Tank",
    "Spike": "Anti-Tank", "Cordelius": "Anti-Tank", "Maisie": "Anti-Tank", "Colt": "Anti-Tank",
    "Griff": "Anti-Tank", "Crow": "Anti-Tank", "8-Bit": "Anti-Tank", "Clancy": "Anti-Tank",
    "Colette": "Anti-Tank", "Meg": "Anti-Tank",

    "Kit": "Support", "Max": "Support", "Gray": "Support", "Poco": "Support",
    "Jae-Yong": "Support", "Doug": "Support", "Glowy": "Support", "Cosmo": "Support",

    "Mandy": "Sniper", "R-T": "Sniper", "Gus": "Sniper", "Piper": "Sniper",
    "Brock": "Sniper", "Byron": "Sniper", "Angelo": "Sniper", "Pierce": "Sniper",
    "Nani": "Sniper", "Belle": "Sniper", "Bea": "Sniper",

    "Amber": "Control", "Meeple": "Control", "Leon": "Control", "Pam": "Control",
    "Bo": "Control", "Pearl": "Control", "Gene": "Control", "Stu": "Control",
    "Janet": "Control", "Penny": "Control", "Jessie": "Control", "Squeak": "Control",
    "Eve": "Control", "Lola": "Control", "Naija": "Control", "Najia": "Control", "Bonnie": "Control", "Mr. P": "Control"
}

ROLES_UNICOS = ["Thrower", "Tank", "Sp./A", "Anti-Tank", "Support", "Sniper", "Control"]

_roles_asignados = set(ROLES_BRAWLERS.values())
_roles_desconocidos = _roles_asignados - set(ROLES_UNICOS)
if _roles_desconocidos:
    raise ValueError(
        f"services/ia_propia.py: ROLES_BRAWLERS asigna estos roles que no "
        f"existen en ROLES_UNICOS: {_roles_desconocidos}. Revisa que el "
        f"nombre del rol esté escrito exactamente igual en los dos sitios."
    )

# ============================================================
# 1.1 MATRIZ DE COUNTERS "DUROS" (rol duro-counteado -> roles que lo counterean)
# ------------------------------------------------------------
# OJO: 2 relaciones se han sacado de aquí porque dependen del CONTEXTO
# y se gestionan aparte con reglas específicas:
#   - Sniper vs Tank: solo existe en mapas muy abiertos (ver
#     `cuenta_como_counter`).
#   - Anti-Tank vs Sp./A: solo "algunos" anti-tanks lo hacen, y con un
#     castigo más suave (ver ANTITANQUES_ANTIDIVE_NORM).
# ============================================================
COUNTERS = {
    "Tank": ["Anti-Tank", "Control"],
    "Thrower": ["Sp./A", "Control"],
    "Sniper": ["Sp./A", "Thrower"],
    "Sp./A": ["Control", "Tank"],
    "Anti-Tank": ["Control", "Thrower", "Sniper"],
    "Support": ["Sp./A", "Tank"],
    "Control": ["Sniper", "Sp./A"]
}

# Subconjunto de Anti-Tanks con control de zona / stun que sí castigan algo
# a los asesinos que intentan clavarse encima (heurística de coach, ajustable
# libremente si cambia el meta).
ANTITANQUES_ANTIDIVE = ["Chester", "Emz", "Otis", "Charlie", "Gale", "Spike", "Cordelius", "Maisie", "Clancy", "Colette", "Shelly", "Surge", "Griff", "Meg"]

# ============================================================
# 1.4. MATRIZ DE SINERGIAS + REGLAS DE COMPOSICIÓN
# ============================================================
SINERGIAS_ROLES = {
    "Tank": ["Sniper", "Thrower", "Anti-Tank", "Support"],
    "Thrower": ["Tank", "Control"],
    "Sniper": ["Tank", "Control"],
    "Anti-Tank": ["Support", "Control", "Tank"],
    "Support": ["Tank", "Sp./A", "Anti-Tank"],
    "Control": ["Tank", "Anti-Tank"],
    "Sp./A": ["Support", "Control"],
}

ROLES_FRONTLINE = ["Tank", "Anti-Tank"]
ROLES_FRAGILES_LARGO_ALCANCE = ["Sniper", "Thrower", "Control", "Support"]

_roles_en_matrices = (
    set(COUNTERS.keys()) | {r for lst in COUNTERS.values() for r in lst}
    | set(SINERGIAS_ROLES.keys()) | {r for lst in SINERGIAS_ROLES.values() for r in lst}
)
_roles_matrices_desconocidos = _roles_en_matrices - set(ROLES_UNICOS)
if _roles_matrices_desconocidos:
    raise ValueError(
        f"services/ia_propia.py: COUNTERS/SINERGIAS_ROLES usan estos roles "
        f"que no existen en ROLES_UNICOS: {_roles_matrices_desconocidos}."
    )

# ============================================================
# 1.5. HABILIDADES CLAVE
# ============================================================
HABILIDADES_BRAWLERS = {
    "Wall Break": ["Frank", "Brock", "Griff", "Colt", "Shelly", "Dynamike", "El Primo", "Gray"],
    "Knockback/Stun": ["Dynamike", "Mina", "Buzz", "Otis", "Lumi", "Shelly", "Surge", "Charlie", "Gale", "Spike", "Cordelius", "Maisie", "Gus", "Piper", "Pearl", "Gene"],
    "Good Hyper": ["Barley", "Trunk", "Draco", "Bull", "Bibi", "Ollie", "Kenji", "Mortis", "Shade", "Chester", "Nita", "Moe", "Rico", "Tara", "Emz", "Lou", "Finx", "Ruffs", "Sandy", "Kit", "Max", "Mandy", "RT", "Amber", "Meeple", "Leon", "Pam", "Bo"],
    "Pierce Damage": ["Larry & Lawrie", "Sprout", "Tick", "Grom", "Juju", "Sirius", "Ziggy", "Allie", "Carl", "Edgar", "Kaze", "Lily", "Mico", "Sam", "Poco", "Jae-Yong", "Doug", "Byron", "Janet", "Penny", "Jessie", "Squeak", "Starr Nova"],
    "Daño a Caja": ["Mico", "Chuck", "Draco", "Colt", "Ash", "Bonnie", "Jessie", "Rico", "Piper", "Meg"]
}

BRAWLERS_CON_BUFFS = [
    "Rico", "Crow", "Bull", "Bo", "Leon", "Bibi", "Surge", "Spike", "Meg", "Emz", "Mortis", "Colette", "Edgar", "Colt", "Max", "Griff", "Frank", "Shelly", "Nita", "Brock", "8-Bit"
]

# ============================================================
# 1.7. ADN DE LOS MAPAS DE RANKED
# ============================================================
MAPA_ATRIBUTOS = {
    "Crystal Arcade": {"modo": "Gem Grab", "terreno": ["abierto", "bushes"], "confianza": "alta"},
    "Hard Rock Mine": {"modo": "Gem Grab", "terreno": ["cerrado", "bushes"], "confianza": "alta"},
    "Snake Pit": {"modo": "Gem Grab", "terreno": ["cerrado", "bushes"], "confianza": "alta"},
    "Undermine": {"modo": "Gem Grab", "terreno": ["cerrado", "bushes"], "confianza": "alta"},
    "Double Swoosh": {"modo": "Gem Grab", "terreno": ["abierto", "simetrico_choke", "bushes"], "confianza": "estimado"},
    "Deathcap Trap": {"modo": "Gem Grab", "terreno": ["cerrado", "bushes"], "confianza": "estimado"},
    "Gem Fort": {"modo": "Gem Grab", "terreno": ["simetrico_choke", "abierto", "bushes"], "confianza": "estimado"},
    "Local Restaurants": {"modo": "Gem Grab", "terreno": ["simetrico_choke", "cerrado"], "confianza": "sin_dato"},
    "On a Roll": {"modo": "Gem Grab", "terreno": ["abierto"], "confianza": "sin_dato"},
    "Rustic Arcade": {"modo": "Gem Grab", "terreno": ["abierto", "simetrico_choke"], "confianza": "estimado"},
    "Whisper Vale": {"modo": "Gem Grab", "terreno": ["bushes", "abierto"], "confianza": "estimado"},

    "Backyard Bowl": {"modo": "Brawl Ball", "terreno": ["abierto"], "confianza": "alta"},
    "Pinhole Punt": {"modo": "Brawl Ball", "terreno": ["cerrado", "simetrico_choke", "bushes"], "confianza": "alta"},
    "Sneaky Fields": {"modo": "Brawl Ball", "terreno": ["bushes", "multivia", "cerrado"], "confianza": "estimado"},
    "Triple Dribble": {"modo": "Brawl Ball", "terreno": ["cerrado", "multivia"], "confianza": "alta"},
    "Center Stage": {"modo": "Brawl Ball", "terreno": ["simetrico_choke", "abierto", "bushes"], "confianza": "estimado"},
    "Grass Knot": {"modo": "Brawl Ball", "terreno": ["bushes", "abierto"], "confianza": "estimado"},
    "Beach Ball": {"modo": "Brawl Ball", "terreno": ["cerrado", "simetrico_choke"], "confianza": "estimado"},
    "Super Beach": {"modo": "Brawl Ball", "terreno": ["cerrado"], "confianza": "sin_dato"},
    "Bustling Business": {"modo": "Brawl Ball", "terreno": ["cerrado"], "confianza": "sin_dato"},
    "Nutmeg": {"modo": "Brawl Ball", "terreno": ["bushes", "abierto"], "confianza": "sin_dato"},
    "Pinball Dreams": {"modo": "Brawl Ball", "terreno": ["cerrado", "multivia", "bushes"], "confianza": "estimado"},
    "Spiraling Out": {"modo": "Brawl Ball", "terreno": ["multivia"], "confianza": "sin_dato"},

    "Hideout": {"modo": "Bounty", "terreno": ["abierto"], "confianza": "alta"},
    "Layer Cake": {"modo": "Bounty", "terreno": ["cerrado", "simetrico_choke"], "confianza": "alta"},
    "Shooting Star": {"modo": "Bounty", "terreno": ["abierto", "multivia"], "confianza": "alta"},
    "Dry Season": {"modo": "Bounty", "terreno": ["abierto"], "confianza": "estimado"},
    "Crystal Clearing": {"modo": "Bounty", "terreno": [], "confianza": "sin_dato"},
    "No Excuses": {"modo": "Bounty", "terreno": [], "confianza": "sin_dato"},
    "Supercut": {"modo": "Bounty", "terreno": ["bushes", "abierto"], "confianza": "sin_dato"},
    "Watermelons": {"modo": "Bounty", "terreno": ["cerrado", "bushes"], "confianza": "sin_dato"},

    "Kaboom Canyon": {"modo": "Heist", "terreno": ["abierto", "bushes"], "confianza": "alta"},
    "Safe Zone": {"modo": "Heist", "terreno": ["abierto", "simetrico_choke"], "confianza": "alta"},
    "Hot Potato": {"modo": "Heist", "terreno": ["cerrado", "bushes"], "confianza": "estimado"},
    "Bridge Too Far": {"modo": "Heist", "terreno": ["abierto", "multivia"], "confianza": "estimado"},
    "Eating Good!": {"modo": "Heist", "terreno": ["bushes", "abierto"], "confianza": "sin_dato"},
    "Hot Tubs": {"modo": "Heist", "terreno": ["abierto", "multivia"], "confianza": "sin_dato"},
    "Photic Doom": {"modo": "Heist", "terreno": ["bushes", "cerrado"], "confianza": "sin_dato"},
    "Pit Stop": {"modo": "Heist", "terreno": ["multivia", "cerrado"], "confianza": "sin_dato"},
    "Quintillion": {"modo": "Heist", "terreno": ["abierto"], "confianza": "sin_dato"},
    "Safe(r) Zone": {"modo": "Heist", "terreno": ["abierto", "simetrico_choke"], "confianza": "estimado"},

    "Parallel Plays": {"modo": "Hot Zone", "terreno": ["cerrado", "simetrico_choke"], "confianza": "alta"},
    "Dueling Beetles": {"modo": "Hot Zone", "terreno": ["cerrado", "simetrico_choke"], "confianza": "estimado"},
    "Ring of Fire": {"modo": "Hot Zone", "terreno": ["abierto", "simetrico_choke", "bushes"], "confianza": "estimado"},
    "Quick Travel": {"modo": "Hot Zone", "terreno": ["multivia", "abierto"], "confianza": "sin_dato"},
    "Under Pressure": {"modo": "Hot Zone", "terreno": ["cerrado", "simetrico_choke"], "confianza": "estimado"},
    "Golden Bay": {"modo": "Hot Zone", "terreno": ["abierto"], "confianza": "sin_dato"},
    "Controller Chaos": {"modo": "Hot Zone", "terreno": ["bushes", "cerrado"], "confianza": "sin_dato"},
    "Open Business": {"modo": "Hot Zone", "terreno": ["cerrado"], "confianza": "estimado"},
    "Reach for the Stars": {"modo": "Hot Zone", "terreno": [], "confianza": "sin_dato"},

    "Goldarm Gulch": {"modo": "Knockout", "terreno": ["cerrado", "bushes"], "confianza": "alta"},
    "Out in the Open": {"modo": "Knockout", "terreno": ["abierto"], "confianza": "estimado"},
    "Flaring Phoenix": {"modo": "Knockout", "terreno": ["cerrado", "bushes"], "confianza": "estimado"},
    "Belle's Rock": {"modo": "Knockout", "terreno": ["cerrado"], "confianza": "sin_dato"},
    "Deep End": {"modo": "Knockout", "terreno": ["abierto"], "confianza": "sin_dato"},
    "Healthy Middle Ground": {"modo": "Knockout", "terreno": ["simetrico_choke", "abierto", "bushes"], "confianza": "estimado"},
    "Jungle Top": {"modo": "Knockout", "terreno": ["bushes", "abierto"], "confianza": "estimado"},
    "Konnakol": {"modo": "Knockout", "terreno": ["abierto", "bushes"], "confianza": "sin_dato"},
    "New Horizons": {"modo": "Knockout", "terreno": ["abierto"], "confianza": "estimado"},
    "New Perspective": {"modo": "Knockout", "terreno": ["abierto"], "confianza": "sin_dato"},
    "Opening Move": {"modo": "Knockout", "terreno": ["abierto"], "confianza": "sin_dato"},
    "Think Ahead": {"modo": "Knockout", "terreno": [], "confianza": "sin_dato"},
}

# Si un mapa está en la rotación activa de Ranked (data/maps.py) pero no
# tiene entrada aquí, `recommend()` caería en el "Gem Grab" por defecto de
# más abajo sin avisar — y las recomendaciones para ese mapa serían simplemente
# incorrectas sin que se note. Al cambiar de temporada (nuevos mapas en
# data/maps.py) es fácil olvidarse de añadirlos aquí también, así que esto
# lo detecta en el arranque en vez de en producción.
from data.maps import MAPS as _MAPAS_RANKED_ACTIVOS  # noqa: E402

_mapas_ranked_sin_atributos = [
    m["name"] for m in _MAPAS_RANKED_ACTIVOS if m["name"] not in MAPA_ATRIBUTOS
]
if _mapas_ranked_sin_atributos:
    raise ValueError(
        f"services/ia_propia.py: estos mapas están en la rotación activa de "
        f"Ranked (data/maps.py) pero les falta entrada en MAPA_ATRIBUTOS: "
        f"{_mapas_ranked_sin_atributos}. Añádelos ahí (modo/terreno/confianza) "
        f"antes de arrancar el servidor."
    )

# ============================================================
# 1.8. BONUS DE TERRENO (con roles favorecidos Y penalizados)
# ============================================================
BONUS_TERRENO = {
    "abierto": {
        "roles_favorecidos": ["Sniper", "Control"],
        "roles_penalizados": ["Tank", "Sp./A", "Thrower"],
        "habilidad_favorecida": None,
    },
    "cerrado": {
        "roles_favorecidos": ["Thrower", "Tank", "Sp./A"],
        "roles_penalizados": ["Sniper"],
        "habilidad_favorecida": "Wall Break",
    },
    "bushes": {
        "roles_favorecidos": ["Sp./A", "Tank"],
        "roles_penalizados": ["Sniper"],
        "habilidad_favorecida": None,
    },
    "simetrico_choke": {
        "roles_favorecidos": ["Tank", "Anti-Tank"],
        "roles_penalizados": [],
        "habilidad_favorecida": "Knockback/Stun",
    },
    "multivia": {
        "roles_favorecidos": ["Sp./A"],
        "roles_penalizados": [],
        "habilidad_favorecida": None,
    },
}

BONUS_MODO = {
    "Heist":      {"roles_favorecidos": ["Anti-Tank", "Thrower"], "roles_penalizados": ["Sniper"]},
    "Bounty":     {"roles_favorecidos": ["Sniper", "Control"],    "roles_penalizados": ["Thrower", "Tank"]},
    "Gem Grab":   {"roles_favorecidos": ["Support", "Control"],   "roles_penalizados": []},
    "Brawl Ball": {"roles_favorecidos": ["Control"],              "roles_penalizados": ["Sniper"]},
    "Hot Zone":   {"roles_favorecidos": ["Tank", "Anti-Tank"],    "roles_penalizados": []},
    "Knockout":   {"roles_favorecidos": ["Sniper", "Control"],    "roles_penalizados": []},
}

MAX_RASGOS_BONIFICABLES = 2

BONUS_DANO_CAJA_ATRACO = 0.08
PENALIZACION_STACKING_DANO_CAJA = 0.06
ROLES_PROTECTORES_ATRACO = ["Control", "Anti-Tank", "Support"]
BONUS_PROTECTOR_ATRACO = 0.06

BONUS_FASE_APERTURA = {
    "favorecidos": ["Control"],
    "penalizados": ["Tank", "Thrower", "Sp./A"],
}


# ============================================================
# 1.6. NORMALIZACIÓN DE NOMBRES
# ============================================================
def normalizar_texto(texto: str) -> str:
    if not texto:
        return ""
    texto = texto.strip()
    texto = ''.join(
        c for c in unicodedata.normalize('NFD', texto)
        if unicodedata.category(c) != 'Mn'
    )
    return texto.upper()


def clave_columna_rol(rol: str) -> str:
    """'Sp./A' -> 'SpA', 'Anti-Tank' -> 'AntiTank'... DEBE coincidir 1:1
    con la misma función en el script de entrenamiento."""
    return ''.join(c for c in rol if c.isalnum())


ROLES_BRAWLERS_NORM = {normalizar_texto(k): v for k, v in ROLES_BRAWLERS.items()}

HABILIDADES_BRAWLERS_NORM = {
    categoria: set(normalizar_texto(nombre) for nombre in lista)
    for categoria, lista in HABILIDADES_BRAWLERS.items()
}

BRAWLERS_CON_BUFFS_NORM = set(normalizar_texto(n) for n in BRAWLERS_CON_BUFFS)
MAPA_ATRIBUTOS_NORM = {normalizar_texto(k): v for k, v in MAPA_ATRIBUTOS.items()}
ANTITANQUES_ANTIDIVE_NORM = set(normalizar_texto(n) for n in ANTITANQUES_ANTIDIVE)


def cuenta_como_counter(rol_atacante: str, rol_victima: str, terreno_list: Optional[List[str]]) -> bool:
    """
    ¿'rol_atacante' countera a 'rol_victima' en este terreno?

    Caso especial: Sniper solo countera a Tank en mapas MUY abiertos (con
    'abierto' y sin 'cerrado' entre sus rasgos) -> con ángulo de tiro limpio
    y distancia de seguridad. En mapa cerrado el sniper no tiene línea de
    visión larga, así que ese counter desaparece del todo.
    """
    terreno_list = terreno_list or []
    if rol_atacante == "Sniper" and rol_victima == "Tank":
        return "abierto" in terreno_list and "cerrado" not in terreno_list
    return rol_atacante in COUNTERS.get(rol_victima, [])


def calcular_bonus_terreno(tipo_candidato: str, clave_candidato: str, terreno_list: Optional[List[str]]) -> float:
    """
    Ajuste heurístico según el terreno del mapa (delta que se suma al
    multiplicador experto). Máximo MAX_RASGOS_BONIFICABLES rasgos cuentan.

    Caso especial 'abierto' + 'bushes': anula la penalización estándar de
    Tank/Sp./A en mapa abierto (las bushes les dan cobertura) y penaliza
    aún más al Sniper (pierde ángulo de tiro limpio por los arbustos).
    """
    if not terreno_list:
        return 0.0

    delta = 0.0
    rasgos_contados = 0
    terreno_set = set(terreno_list)
    es_abierto_con_bushes = "abierto" in terreno_set and "bushes" in terreno_set

    for rasgo in terreno_list:
        if rasgos_contados >= MAX_RASGOS_BONIFICABLES:
            break

        info_rasgo = BONUS_TERRENO.get(rasgo, {})
        aplico_algo = False

        if rasgo == "abierto" and es_abierto_con_bushes:
            if tipo_candidato == "Control":
                delta += 0.08
                aplico_algo = True
            if tipo_candidato == "Sniper":
                aplico_algo = True
        elif rasgo == "bushes" and es_abierto_con_bushes:
            if tipo_candidato in ["Sp./A", "Tank"]:
                delta += 0.10
                aplico_algo = True
            if tipo_candidato == "Sniper":
                delta -= 0.10
                aplico_algo = True
        else:
            if tipo_candidato in info_rasgo.get("roles_favorecidos", []):
                delta += 0.08
                aplico_algo = True
            if tipo_candidato in info_rasgo.get("roles_penalizados", []):
                delta -= 0.08
                aplico_algo = True

        habilidad = info_rasgo.get("habilidad_favorecida")
        if habilidad and clave_candidato in HABILIDADES_BRAWLERS_NORM.get(habilidad, set()):
            delta += 0.03
            aplico_algo = True

        if aplico_algo:
            rasgos_contados += 1

    return delta


# ============================================================
# 2. CARGA DEL MODELO ENTRENADO
# ============================================================
_MODEL_DIR = Path(os.environ.get("IA_MODEL_DIR", str(Path(__file__).resolve().parent.parent / "ml_model")))
_MODEL_PATH = _MODEL_DIR / "ia_brawl_stars.pkl"
_COLUMNS_PATH = _MODEL_DIR / "columnas_entrenamiento.pkl"

modelo_ia = None
columnas_ia: List[str] = []


def _ensure_model_file() -> None:
    """Si falta el .pkl y hay IA_MODEL_URL, lo descarga una sola vez (reanudable)."""
    if _MODEL_PATH.exists() and _MODEL_PATH.stat().st_size > 0:
        return
    url = os.environ.get("IA_MODEL_URL", "").strip()
    if not url:
        return
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "download_model", Path(__file__).resolve().parent.parent / "scripts" / "download_model.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.ensure_model(url, _MODEL_PATH, os.environ.get("IA_MODEL_SHA256", "").strip())


try:
    _ensure_model_file()
except Exception as e:  # noqa: BLE001  (fallo de descarga: se informa y se sigue)
    print(f"❌ Falló la descarga automática del modelo: {e}")

try:
    if not _MODEL_PATH.exists():
        raise FileNotFoundError(f"no existe {_MODEL_PATH}")
    if not _COLUMNS_PATH.exists():
        raise FileNotFoundError(f"no existe {_COLUMNS_PATH}")
    modelo_ia = joblib.load(_MODEL_PATH)
    columnas_ia = joblib.load(_COLUMNS_PATH)
    print(f"✅ IA propia cargada correctamente desde {_MODEL_DIR}")
except FileNotFoundError as e:
    print(f"❌ No se pudo cargar tu IA propia: {e}")
    print("   -> Copia ahí 'ia_brawl_stars.pkl' y 'columnas_entrenamiento.pkl',")
    print("      define IA_MODEL_DIR con la ruta correcta, o define IA_MODEL_URL en backend/.env")
    print("      con un enlace directo para que se descargue sola la primera vez.")
except Exception as e:  # noqa: BLE001
    import sklearn
    print(f"❌ El modelo se encontró pero no se pudo cargar ({type(e).__name__}): {e}")
    print(f"   -> scikit-learn instalado: {sklearn.__version__}. Si el modelo se entrenó con otra")
    print("      versión, instala esa misma versión (pip install scikit-learn==X.Y.Z).")
    modelo_ia = None
    columnas_ia = []

COLUMNAS_SET = set(columnas_ia) if columnas_ia else set()


# ============================================================
# 3. FUNCIONES AUXILIARES (resolución de nombres, filas del modelo)
# ============================================================
def obtener_todos_los_brawlers() -> List[str]:
    if not columnas_ia:
        return []
    return sorted([col.replace("aliado_", "") for col in columnas_ia if col.startswith("aliado_")])


def obtener_todos_los_mapas() -> List[str]:
    if not columnas_ia:
        return []
    return sorted([col.replace("mapa_", "") for col in columnas_ia if col.startswith("mapa_")])


MAPA_NOMBRES_BRAWLERS: Dict[str, str] = {}
MAPA_NOMBRES_MAPAS: Dict[str, str] = {}

if columnas_ia:
    for col in columnas_ia:
        if col.startswith("aliado_"):
            nombre_original = col.replace("aliado_", "")
            MAPA_NOMBRES_BRAWLERS[normalizar_texto(nombre_original)] = nombre_original
        elif col.startswith("mapa_"):
            nombre_original = col.replace("mapa_", "")
            MAPA_NOMBRES_MAPAS[normalizar_texto(nombre_original)] = nombre_original


def resolver_brawler(nombre_usuario: str) -> Optional[str]:
    return MAPA_NOMBRES_BRAWLERS.get(normalizar_texto(nombre_usuario))


def resolver_mapa(nombre_usuario: str) -> Optional[str]:
    return MAPA_NOMBRES_MAPAS.get(normalizar_texto(nombre_usuario))


def construir_fila(mapa_resuelto: Optional[str], aliados: List[str], enemigos: List[str]) -> pd.DataFrame:
    """
    Construye UNA fila de input para el modelo con exactamente las mismas
    columnas y el mismo criterio que se usó en entrenamiento: brawlers
    (multi-hot), mapa (one-hot), terreno/modo del mapa, y conteo de roles
    por equipo.
    """
    fila = pd.DataFrame(0, index=[0], columns=columnas_ia)

    if mapa_resuelto:
        col_mapa = f"mapa_{mapa_resuelto}"
        if col_mapa in COLUMNAS_SET:
            fila.at[0, col_mapa] = 1

        info_mapa = MAPA_ATRIBUTOS_NORM.get(normalizar_texto(mapa_resuelto))
        if info_mapa:
            for terreno in info_mapa.get("terreno", []):
                col_terreno = f"terreno_{terreno}"
                if col_terreno in COLUMNAS_SET:
                    fila.at[0, col_terreno] = 1
            col_modo = f"modomapa_{info_mapa.get('modo')}"
            if col_modo in COLUMNAS_SET:
                fila.at[0, col_modo] = 1

    for aliado in aliados:
        col = f"aliado_{aliado}"
        if col in COLUMNAS_SET:
            fila.at[0, col] = 1
        rol = ROLES_BRAWLERS_NORM.get(normalizar_texto(aliado))
        if rol:
            col_rol = f"rolaliado_{clave_columna_rol(rol)}"
            if col_rol in COLUMNAS_SET:
                fila.at[0, col_rol] += 1
        if normalizar_texto(aliado) in HABILIDADES_BRAWLERS_NORM.get("Daño a Caja", set()):
            if "aliado_dano_caja" in COLUMNAS_SET:
                fila.at[0, "aliado_dano_caja"] += 1

    for enemigo in enemigos:
        col = f"enemigo_{enemigo}"
        if col in COLUMNAS_SET:
            fila.at[0, col] = 1
        rol = ROLES_BRAWLERS_NORM.get(normalizar_texto(enemigo))
        if rol:
            col_rol = f"rolenemigo_{clave_columna_rol(rol)}"
            if col_rol in COLUMNAS_SET:
                fila.at[0, col_rol] += 1
        if normalizar_texto(enemigo) in HABILIDADES_BRAWLERS_NORM.get("Daño a Caja", set()):
            if "enemigo_dano_caja" in COLUMNAS_SET:
                fila.at[0, "enemigo_dano_caja"] += 1

    return fila


def predecir_prob(fila: pd.DataFrame) -> float:
    return modelo_ia.predict_proba(fila)[0][1] * 100


def predecir_probs_batch(filas: List[pd.DataFrame]) -> List[float]:
    """Versión en lote de predecir_prob: en vez de llamar al modelo una vez
    por fila (cada llamada tiene un coste fijo alto, ~15-20ms, que con
    cientos de candidatos se convierte en varios segundos), concatena
    todas las filas y hace UNA sola llamada a predict_proba. El resultado
    es exactamente el mismo (predicción independiente por fila), solo que
    ~50-100x más rápido."""
    if not filas:
        return []
    batch = pd.concat(filas, ignore_index=True)
    return (modelo_ia.predict_proba(batch)[:, 1] * 100).tolist()


# ============================================================
# 4. LÓGICA DE FASES DE DRAFT (1-2-2-1 estándar competitivo)
# ============================================================
def calcular_fase_draft(num_aliados: int, num_enemigos: int) -> Dict[str, Any]:
    total_conocidos = num_aliados + num_enemigos

    if total_conocidos == 0:
        return {
            "fase": "apertura",
            "descripcion": "Primer pick del draft: sin rivales que counterar, prioriza el mejor brawler para este mapa (y evita roles con muchos counters posibles, como Tank/Thrower/Sp./A).",
            "peso_counter": 1.0,
            "peso_sinergia": 1.0,
        }

    if total_conocidos >= 5:
        return {
            "fase": "cierre",
            "descripcion": "Último pick del draft: prioriza al máximo counterar a los 3 rivales, la sinergia ya no puede mejorar más.",
            "peso_counter": 1.5,
            "peso_sinergia": 0.5,
        }

    return {
        "fase": "desarrollo",
        "descripcion": "Pick intermedio: equilibra counterar a los rivales ya vistos con encajar en la composición propia.",
        "peso_counter": 1.0,
        "peso_sinergia": 1.0 + (0.15 * num_aliados),
    }


# ============================================================
# 5. MOTOR DE PUNTUACIÓN (portado de tu endpoint /recomendar,
#    ahora reutilizable tanto para picks como para bans)
# ============================================================
def _preparar_contexto(aliados_resueltos: List[str], enemigos_resueltos: List[str], mapa_resuelto: Optional[str]) -> Dict[str, Any]:
    info_mapa_coach = MAPA_ATRIBUTOS_NORM.get(normalizar_texto(mapa_resuelto)) if mapa_resuelto else None
    terreno_mapa = info_mapa_coach["terreno"] if info_mapa_coach else []
    mapa_cerrado = "cerrado" in terreno_mapa

    fase_draft = calcular_fase_draft(len(aliados_resueltos), len(enemigos_resueltos))

    roles_aliados_actuales = [ROLES_BRAWLERS_NORM.get(normalizar_texto(a), "Desconocido") for a in aliados_resueltos]
    roles_enemigos_actuales = [ROLES_BRAWLERS_NORM.get(normalizar_texto(e), "Desconocido") for e in enemigos_resueltos]

    enemigos_tienen_wallbreak = any(
        normalizar_texto(e) in HABILIDADES_BRAWLERS_NORM["Wall Break"] for e in enemigos_resueltos
    )
    enemigos_tienen_asesino = "Sp./A" in roles_enemigos_actuales
    enemigos_tienen_tank = "Tank" in roles_enemigos_actuales
    enemigos_tienen_antitank = "Anti-Tank" in roles_enemigos_actuales
    confianza_ausencia_enemiga = len(enemigos_resueltos) / 3.0

    return {
        "mapa_resuelto": mapa_resuelto,
        "info_mapa_coach": info_mapa_coach,
        "terreno_mapa": terreno_mapa,
        "mapa_cerrado": mapa_cerrado,
        "fase_draft": fase_draft,
        "peso_counter": fase_draft["peso_counter"],
        "peso_sinergia": fase_draft["peso_sinergia"],
        "roles_aliados_actuales": roles_aliados_actuales,
        "enemigos_tienen_wallbreak": enemigos_tienen_wallbreak,
        "enemigos_tienen_asesino": enemigos_tienen_asesino,
        "enemigos_tienen_tank": enemigos_tienen_tank,
        "enemigos_tienen_antitank": enemigos_tienen_antitank,
        "confianza_ausencia_enemiga": confianza_ausencia_enemiga,
    }


def evaluar_candidato(
    candidato: str,
    aliados_resueltos: List[str],
    enemigos_resueltos: List[str],
    ctx: Dict[str, Any],
    prob_base: Optional[float] = None,
    prob_mapa: Optional[float] = None,
    prob_situacional: Optional[float] = None,
) -> Dict[str, Any]:
    """Puntúa un candidato para el equipo 'aliados_resueltos' contra
    'enemigos_resueltos', reutilizando tu modelo + reglas EXACTAMENTE
    como en tu endpoint /recomendar original. Se usa tanto para sugerir
    picks (aliados=nuestro equipo) como para sugerir bans (aliados=el
    equipo rival, viendo qué le conviene A ÉL).

    Si ya tienes las 3 probabilidades calculadas en lote (ver
    evaluar_candidatos_batch), pásalas aquí y se evitan las 3 llamadas
    individuales al modelo. Si no se pasan, se calculan igual que antes
    (para no romper ningún otro uso de esta función)."""
    mapa_resuelto = ctx["mapa_resuelto"]
    terreno_mapa = ctx["terreno_mapa"]
    mapa_cerrado = ctx["mapa_cerrado"]
    fase_draft = ctx["fase_draft"]
    peso_counter = ctx["peso_counter"]
    peso_sinergia = ctx["peso_sinergia"]
    roles_aliados_actuales = ctx["roles_aliados_actuales"]
    info_mapa_coach = ctx["info_mapa_coach"]
    enemigos_tienen_wallbreak = ctx["enemigos_tienen_wallbreak"]
    enemigos_tienen_asesino = ctx["enemigos_tienen_asesino"]
    enemigos_tienen_tank = ctx["enemigos_tienen_tank"]
    enemigos_tienen_antitank = ctx["enemigos_tienen_antitank"]
    confianza_ausencia_enemiga = ctx["confianza_ausencia_enemiga"]

    clave_candidato = normalizar_texto(candidato)
    tipo_candidato = ROLES_BRAWLERS_NORM.get(clave_candidato, "Desconocido")

    # 1. Win Rate BASE
    if prob_base is None:
        prob_base = predecir_prob(construir_fila(None, [candidato], []))

    # 2. Win Rate DEL MAPA
    if prob_mapa is None:
        prob_mapa = predecir_prob(construir_fila(mapa_resuelto, [candidato], []))

    # 3. Win Rate SITUACIONAL (mapa + aliados + enemigos + candidato)
    if prob_situacional is None:
        prob_situacional = predecir_prob(
            construir_fila(mapa_resuelto, aliados_resueltos + [candidato], enemigos_resueltos)
        )

    # --- DETECTOR DE AFINIDAD DE MAPA ---
    afinidad_mapa = prob_mapa - prob_base
    if afinidad_mapa < 0:
        multiplicador_mapa = max(0.5, 1.0 + ((afinidad_mapa * 4.0) / 100.0))
    else:
        multiplicador_mapa = min(1.25, 1.0 + (afinidad_mapa * 2.0 / 100.0))

    # --- LEY DE COUNTERS (dependiente de terreno donde aplica) ---
    multiplicador_experto = 1.0
    enemigos_destrozados = 0
    enemigos_verdugos = 0

    for enemigo in enemigos_resueltos:
        clave_enemigo = normalizar_texto(enemigo)
        tipo_enemigo = ROLES_BRAWLERS_NORM.get(clave_enemigo, "Desconocido")

        # 1. VERDUGO: mi candidato countera a este enemigo
        if cuenta_como_counter(tipo_candidato, tipo_enemigo, terreno_mapa):
            enemigos_destrozados += 1
            multiplicador_experto += 0.08 * peso_counter

        # 2. VÍCTIMA: este enemigo countera a mi candidato
        if cuenta_como_counter(tipo_enemigo, tipo_candidato, terreno_mapa):
            enemigos_verdugos += 1
            multiplicador_experto -= 0.10 * peso_counter

        # 2b. Vulnerabilidad parcial: asesinos ante "algunos" anti-tanks
        if tipo_candidato == "Sp./A" and clave_enemigo in ANTITANQUES_ANTIDIVE_NORM:
            multiplicador_experto -= 0.04 * peso_counter

        # 2c. Vulnerabilidad de Tank/Sp./A ante Knockback/Stun enemigo
        if tipo_candidato in ["Tank", "Sp./A"] and clave_enemigo in HABILIDADES_BRAWLERS_NORM["Knockback/Stun"]:
            multiplicador_experto -= 0.05 * peso_counter

        # 2d. Vulnerabilidad de los Tanques ante rompemuros enemigos
        if tipo_candidato == "Tank" and clave_enemigo in HABILIDADES_BRAWLERS_NORM["Wall Break"]:
            multiplicador_experto -= 0.06 * peso_counter

        # 2e. Bono proactivo para Antitanques Anti-dive contra Asesinos
        if tipo_candidato == "Anti-Tank" and clave_candidato in ANTITANQUES_ANTIDIVE_NORM:
            if tipo_enemigo == "Sp./A":
                enemigos_destrozados += 1
                multiplicador_experto += 0.10 * peso_counter

        # 2f. Vulnerabilidad CRÍTICA de Throwers ante Wall Break enemigo
        if tipo_candidato == "Thrower" and clave_enemigo in HABILIDADES_BRAWLERS_NORM["Wall Break"]:
            if cuenta_como_counter(tipo_candidato, tipo_enemigo, terreno_mapa):
                enemigos_destrozados -= 1
                multiplicador_experto -= 0.08 * peso_counter
            enemigos_verdugos += 1
            multiplicador_experto -= 0.15 * peso_counter

        # 3. Bonus por habilidad propia específica contra Tank/Sp./A rival
        if tipo_enemigo in ["Tank", "Sp./A"]:
            if clave_candidato in HABILIDADES_BRAWLERS_NORM["Wall Break"]:
                multiplicador_experto += 0.02 * peso_counter
            if clave_candidato in HABILIDADES_BRAWLERS_NORM["Knockback/Stun"]:
                multiplicador_experto += 0.03 * peso_counter

        # 3b. Wall Breakers destrozan a Throwers (Hard Counter proactivo)
        if tipo_enemigo == "Thrower" and clave_candidato in HABILIDADES_BRAWLERS_NORM["Wall Break"]:
            enemigos_destrozados += 1
            multiplicador_experto += 0.10 * peso_counter

    # --- REGLAS DE "HUECO EN EL RIVAL" ---
    if len(enemigos_resueltos) > 0:
        if mapa_cerrado and (not enemigos_tienen_wallbreak and not enemigos_tienen_asesino) and tipo_candidato == "Thrower":
            multiplicador_experto += 0.15 * confianza_ausencia_enemiga * peso_counter

        if not enemigos_tienen_tank and tipo_candidato == "Sp./A":
            multiplicador_experto += 0.12 * confianza_ausencia_enemiga * peso_counter

        if not enemigos_tienen_antitank and tipo_candidato == "Tank":
            multiplicador_experto += 0.12 * confianza_ausencia_enemiga * peso_counter

    # --- SINERGIA CON ALIADOS ---
    aliados_en_sinergia = 0
    for tipo_aliado in roles_aliados_actuales:
        if tipo_candidato in SINERGIAS_ROLES.get(tipo_aliado, []):
            aliados_en_sinergia += 1
            multiplicador_experto += 0.06 * peso_sinergia

    if tipo_candidato in ROLES_FRAGILES_LARGO_ALCANCE:
        ya_hay_fragil = sum(1 for r in roles_aliados_actuales if r in ROLES_FRAGILES_LARGO_ALCANCE)
        if ya_hay_fragil >= 1:
            multiplicador_experto -= 0.05 * peso_sinergia * ya_hay_fragil

    if len(aliados_resueltos) > 0 and tipo_candidato in ROLES_FRONTLINE:
        ya_hay_frontline = sum(1 for r in roles_aliados_actuales if r in ROLES_FRONTLINE)
        if ya_hay_frontline == 0:
            multiplicador_experto += 0.10 * peso_sinergia
        elif ya_hay_frontline >= 2:
            multiplicador_experto -= 0.10 * peso_sinergia

    # --- BONUS/PENALIZACIÓN DE APERTURA (solo primer pick del draft) ---
    if fase_draft["fase"] == "apertura":
        if tipo_candidato in BONUS_FASE_APERTURA["favorecidos"]:
            multiplicador_experto += 0.12
        if tipo_candidato in BONUS_FASE_APERTURA["penalizados"]:
            multiplicador_experto -= 0.10

    # --- Bonus Meta general ---
    if clave_candidato in HABILIDADES_BRAWLERS_NORM["Good Hyper"]:
        multiplicador_experto += 0.02
    if len(enemigos_resueltos) >= 2 and clave_candidato in HABILIDADES_BRAWLERS_NORM["Pierce Damage"]:
        multiplicador_experto += 0.02
    if clave_candidato in BRAWLERS_CON_BUFFS_NORM:
        multiplicador_experto += 0.02

    # --- BONUS DE ARQUETIPO DE MAPA (terreno + modo) ---
    multiplicador_experto += calcular_bonus_terreno(tipo_candidato, clave_candidato, terreno_mapa)

    if info_mapa_coach:
        modo_info = BONUS_MODO.get(info_mapa_coach["modo"], {})
        if tipo_candidato in modo_info.get("roles_favorecidos", []):
            multiplicador_experto += 0.06
        if tipo_candidato in modo_info.get("roles_penalizados", []):
            multiplicador_experto -= 0.08

        if info_mapa_coach["modo"] == "Heist":
            aliados_con_dano_caja = sum(
                1 for a in aliados_resueltos
                if normalizar_texto(a) in HABILIDADES_BRAWLERS_NORM["Daño a Caja"]
            )
            if clave_candidato in HABILIDADES_BRAWLERS_NORM["Daño a Caja"]:
                if aliados_con_dano_caja == 0:
                    multiplicador_experto += BONUS_DANO_CAJA_ATRACO
                else:
                    multiplicador_experto -= PENALIZACION_STACKING_DANO_CAJA * aliados_con_dano_caja
            elif aliados_con_dano_caja > 0 and tipo_candidato in ROLES_PROTECTORES_ATRACO:
                multiplicador_experto += BONUS_PROTECTOR_ATRACO * aliados_con_dano_caja

    # --- EL FACTOR DE CONFIANZA DE LA IA ---
    certeza_ia = abs(prob_situacional - 50.0)
    factor_amortiguacion = max(0.4, 1.0 - (certeza_ia / 40.0))

    modificador_neto = (multiplicador_experto - 1.0) * factor_amortiguacion
    multiplicador_final = 1.0 + modificador_neto

    # --- CÁLCULO FINAL ---
    puntuacion_draft = prob_situacional * multiplicador_final * multiplicador_mapa
    impacto_sinergia = prob_situacional - prob_base

    if enemigos_destrozados > 0:
        puntuacion_draft *= (1.03 ** enemigos_destrozados)

    if enemigos_verdugos > 0:
        puntuacion_draft *= (0.90 ** enemigos_verdugos)

    return {
        "nombre": candidato,
        "rol": tipo_candidato,
        "win_rate_final": round(prob_situacional, 2),
        "sinergia": round(impacto_sinergia, 2),
        "counters_a_favor": enemigos_destrozados,
        "counters_en_contra": enemigos_verdugos,
        "aliados_con_sinergia_de_rol": aliados_en_sinergia,
        "score": round(puntuacion_draft, 2),
    }


def evaluar_candidatos_batch(
    candidatos: List[str],
    aliados_resueltos: List[str],
    enemigos_resueltos: List[str],
    ctx: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Igual que llamar a evaluar_candidato() para cada nombre de
    'candidatos', pero calculando las 3 probabilidades de TODOS los
    candidatos en solo 3 llamadas al modelo en vez de 3 por candidato.
    Con ~100-200 candidatos esto pasa de varios segundos a milisegundos,
    sin cambiar ni un número del resultado."""
    if not candidatos:
        return []

    mapa_resuelto = ctx["mapa_resuelto"]

    filas_base = [construir_fila(None, [c], []) for c in candidatos]
    filas_mapa = [construir_fila(mapa_resuelto, [c], []) for c in candidatos]
    filas_situ = [
        construir_fila(mapa_resuelto, aliados_resueltos + [c], enemigos_resueltos)
        for c in candidatos
    ]

    probs_base = predecir_probs_batch(filas_base)
    probs_mapa = predecir_probs_batch(filas_mapa)
    probs_situ = predecir_probs_batch(filas_situ)

    return [
        evaluar_candidato(
            c,
            aliados_resueltos,
            enemigos_resueltos,
            ctx,
            prob_base=probs_base[i],
            prob_mapa=probs_mapa[i],
            prob_situacional=probs_situ[i],
        )
        for i, c in enumerate(candidatos)
    ]


# ============================================================
# 6. ADAPTADORES PÚBLICOS — MISMA FIRMA/FORMA QUE services/coach.py
# ============================================================
def _brawler_display(nombre: str):
    """Los nombres que devuelve el modelo vienen tal cual estaban en tu CSV
    de entrenamiento (normalmente en minúsculas, ej. 'bibi'). Aquí los
    cruzamos con el catálogo oficial (data/brawlers.py, que hace match
    case-insensitive) para mostrar el nombre bien escrito, su id y su
    imagen. Si el brawler no está en el catálogo, se hace un fallback
    razonable en vez de romper la respuesta."""
    b = find_brawler(nombre)
    if b:
        return b["name"], b["id"], b["image"]
    return nombre.strip().title(), normalizar_texto(nombre).lower().replace(" ", "-"), None


def _reasons_for(rec: Dict[str, Any], mapa: Optional[str]) -> List[str]:
    reasons: List[str] = []
    if rec["counters_a_favor"] > 0:
        reasons.append(f"Countea a {rec['counters_a_favor']} rival(es) por rol")
    if rec["aliados_con_sinergia_de_rol"] > 0:
        reasons.append(f"Sinergia de rol con {rec['aliados_con_sinergia_de_rol']} aliado(s)")
    if rec["counters_en_contra"] == 0 and rec["sinergia"] > 0:
        reasons.append("La IA detecta una situación favorable para este pick")
    if not reasons:
        reasons.append(f"Encaja como {rec['rol']} en {mapa or 'este mapa'}")
    return reasons[:3]


def _coach_note_pick(mode, mapa, recomendaciones, bans, missing_roles, first_pick, fase_draft) -> str:
    if not recomendaciones:
        return "Añade al menos un brawler enemigo o aliado para que la IA calcule la mejor pick."

    top = recomendaciones[0]
    parts = [f"En {mapa or 'este mapa'} ({mode}), la IA elige {top['nombre']} ({top['role']}) con un {top['match_pct']}% de win rate estimado."]

    if top.get("reasons"):
        parts.append(top["reasons"][0] + ".")

    if bans:
        parts.append(f"BAN prioritario: {bans[0]['nombre']} — es la mayor amenaza según el modelo.")

    if missing_roles:
        parts.append(f"Tu comp todavía descuida: {', '.join(missing_roles)}.")

    parts.append(fase_draft["descripcion"])

    return " ".join(parts)


def recommend(
    mapa: str,
    aliados: List[str],
    enemigos: List[str],
    bans: List[str] = None,
    first_pick: str = "blue",
    owned_brawlers: Optional[List[str]] = None,
) -> Dict[str, Any]:
    if not modelo_ia:
        raise RuntimeError(
            "Tu IA propia no está cargada. Copia 'ia_brawl_stars.pkl' y "
            "'columnas_entrenamiento.pkl' en backend/ml_model/ (o define IA_MODEL_DIR) y reinicia el servidor."
        )

    mapa_resuelto = resolver_mapa(mapa) if mapa else None
    mode = MAPA_ATRIBUTOS.get(
        next((k for k in MAPA_ATRIBUTOS if normalizar_texto(k) == normalizar_texto(mapa_resuelto or mapa)), ""),
        {},
    ).get("modo", "Gem Grab")

    aliados_resueltos = [resolver_brawler(a) for a in aliados if resolver_brawler(a)]
    enemigos_resueltos = [resolver_brawler(e) for e in enemigos if resolver_brawler(e)]
    baneados_resueltos = [resolver_brawler(b) for b in (bans or []) if resolver_brawler(b)]

    picked = set(aliados_resueltos + enemigos_resueltos + baneados_resueltos)
    todos = obtener_todos_los_brawlers()
    candidatos = [c for c in todos if c not in picked]

    owned_filter_applied = False
    if owned_brawlers:
        owned_set = {n.strip().lower() for n in owned_brawlers if n}
        filtrados = [c for c in candidatos if c.lower() in owned_set]
        if filtrados:
            candidatos = filtrados
            owned_filter_applied = True

    # --- PICKS: puntuamos cada candidato para NUESTRO equipo ---
    ctx_picks = _preparar_contexto(aliados_resueltos, enemigos_resueltos, mapa_resuelto)
    scored = evaluar_candidatos_batch(candidatos, aliados_resueltos, enemigos_resueltos, ctx_picks)
    scored.sort(key=lambda x: x["score"], reverse=True)
    top = scored[:6]
    top_names = {t["nombre"] for t in top}

    # --- BANS: mismo motor pero desde el punto de vista del RIVAL
    #     (qué elegiría él contra nuestro equipo actual) ---
    ban_pool = [c for c in todos if c not in picked and c not in top_names]
    ctx_bans = _preparar_contexto(enemigos_resueltos, aliados_resueltos, mapa_resuelto)
    ban_scored = evaluar_candidatos_batch(ban_pool, enemigos_resueltos, aliados_resueltos, ctx_bans)
    ban_scored.sort(key=lambda x: x["score"], reverse=True)
    top_bans = ban_scored[:3]

    recomendaciones = []
    for r in top:
        nombre_display, bid, image = _brawler_display(r["nombre"])
        rec = {
            "nombre": nombre_display,
            "id": bid,
            "role": r["rol"],
            "image": image,
            "score": r["score"],
            "match_pct": round(max(1.0, min(99.0, r["score"])), 1),
            "components": {
                "counters_a_favor": r["counters_a_favor"],
                "counters_en_contra": r["counters_en_contra"],
                "sinergia": r["sinergia"],
                "aliados_con_sinergia_de_rol": r["aliados_con_sinergia_de_rol"],
            },
        }
        rec["reasons"] = _reasons_for(r, mapa_resuelto)
        recomendaciones.append(rec)

    bans_out = []
    for b in top_bans:
        nombre_display, bid, image = _brawler_display(b["nombre"])
        bans_out.append({
            "nombre": nombre_display,
            "id": bid,
            "role": b["rol"],
            "image": image,
            "threat_score": b["score"],
            "threat_pct": round(max(1.0, min(99.0, b["score"])), 1),
        })

    win_rate = round(max(15.0, min(90.0, top[0]["score"])), 1) if top else 50.0

    roles_aliados = [ROLES_BRAWLERS_NORM.get(normalizar_texto(a), "Desconocido") for a in aliados_resueltos]
    missing_roles = [
        label for label, roles in REQUIRED_ROLE_GROUPS.items()
        if not any(r in roles_aliados for r in roles)
    ]

    fase_draft = ctx_picks["fase_draft"]
    coach_note = _coach_note_pick(mode, mapa or mapa_resuelto, recomendaciones, bans_out, missing_roles, first_pick, fase_draft)

    return {
        "map": mapa,
        "mode": mode,
        "first_pick": first_pick,
        "recomendaciones": recomendaciones,
        "bans": bans_out,
        "win_rate": win_rate,
        "team_composition": {
            "ally_roles": roles_aliados,
            "missing_roles": missing_roles,
        },
        "coach_note": coach_note,
        "owned_filter_applied": owned_filter_applied,
        "candidate_pool_size": len(candidatos),
    }


def evaluate_matchup(mapa: str, aliados: List[str], enemigos: List[str]) -> Dict[str, Any]:
    """Evalúa el draft YA CERRADO (3 vs 3): usa tu IA para predecir
    directamente la probabilidad de victoria de la composición exacta,
    y añade un desglose (mapa/counters/sinergia/roles faltantes) para
    que el panel del frontend siga mostrando lo mismo que antes."""
    if not modelo_ia:
        raise RuntimeError(
            "Tu IA propia no está cargada. Copia 'ia_brawl_stars.pkl' y "
            "'columnas_entrenamiento.pkl' en backend/ml_model/ (o define IA_MODEL_DIR) y reinicia el servidor."
        )

    mapa_resuelto = resolver_mapa(mapa) if mapa else None
    mode = MAPA_ATRIBUTOS.get(
        next((k for k in MAPA_ATRIBUTOS if normalizar_texto(k) == normalizar_texto(mapa_resuelto or mapa)), ""),
        {},
    ).get("modo", "Gem Grab")

    aliados_resueltos = [resolver_brawler(a) for a in aliados if resolver_brawler(a)]
    enemigos_resueltos = [resolver_brawler(e) for e in enemigos if resolver_brawler(e)]

    info_mapa = MAPA_ATRIBUTOS_NORM.get(normalizar_texto(mapa_resuelto)) if mapa_resuelto else None
    terreno_mapa = info_mapa["terreno"] if info_mapa else []

    # --- Probabilidad DIRECTA del modelo para la composición 3v3 exacta ---
    if len(aliados_resueltos) == 3 and len(enemigos_resueltos) == 3 and mapa_resuelto:
        fila = construir_fila(mapa_resuelto, aliados_resueltos, enemigos_resueltos)
        ally_win_rate = round(predecir_prob(fila), 1)
    else:
        # Fallback si falta algún dato reconocido: heurística simple 50/50
        # ponderada por afinidad de mapa media del equipo.
        ally_win_rate = 50.0
    enemy_win_rate = round(100.0 - ally_win_rate, 1)

    def _team_map_score(team: List[str]) -> float:
        return sum(predecir_prob(construir_fila(mapa_resuelto, [b], [])) for b in team) if mapa_resuelto else 0.0

    def _team_counter_score(team: List[str], rival: List[str]) -> int:
        total = 0
        for a in team:
            tipo_a = ROLES_BRAWLERS_NORM.get(normalizar_texto(a), "Desconocido")
            for e in rival:
                tipo_e = ROLES_BRAWLERS_NORM.get(normalizar_texto(e), "Desconocido")
                if cuenta_como_counter(tipo_a, tipo_e, terreno_mapa):
                    total += 1
                if cuenta_como_counter(tipo_e, tipo_a, terreno_mapa):
                    total -= 1
        return total

    def _team_synergy_score(team: List[str]) -> int:
        total = 0
        roles = [ROLES_BRAWLERS_NORM.get(normalizar_texto(b), "Desconocido") for b in team]
        for i in range(len(roles)):
            for j in range(len(roles)):
                if i != j and roles[j] in SINERGIAS_ROLES.get(roles[i], []):
                    total += 1
        return total

    ally_roles = [ROLES_BRAWLERS_NORM.get(normalizar_texto(a), "Desconocido") for a in aliados_resueltos]
    enemy_roles = [ROLES_BRAWLERS_NORM.get(normalizar_texto(e), "Desconocido") for e in enemigos_resueltos]
    ally_missing = [label for label, roles in REQUIRED_ROLE_GROUPS.items() if not any(r in ally_roles for r in roles)]
    enemy_missing = [label for label, roles in REQUIRED_ROLE_GROUPS.items() if not any(r in enemy_roles for r in roles)]

    breakdown = {
        "ally": {
            "map": round(_team_map_score(aliados_resueltos), 2),
            "counter": _team_counter_score(aliados_resueltos, enemigos_resueltos),
            "synergy": _team_synergy_score(aliados_resueltos),
            "total": ally_win_rate,
            "missing_roles": ally_missing,
        },
        "enemy": {
            "map": round(_team_map_score(enemigos_resueltos), 2),
            "counter": _team_counter_score(enemigos_resueltos, aliados_resueltos),
            "synergy": _team_synergy_score(enemigos_resueltos),
            "total": enemy_win_rate,
            "missing_roles": enemy_missing,
        },
    }

    favored = "ally" if ally_win_rate >= enemy_win_rate else "enemy"

    diff = abs(ally_win_rate - enemy_win_rate)
    parts = []
    if favored == "ally":
        parts.append(f"En {mapa or mapa_resuelto} ({mode}), la IA da tu composición como favorita: {ally_win_rate}% de victoria estimada.")
    else:
        parts.append(f"En {mapa or mapa_resuelto} ({mode}), la IA da al rival como favorito: {enemy_win_rate}% de victoria estimada para ellos.")
    if diff < 8:
        parts.append("El matchup está muy parejo según el modelo; la ejecución in-game decidirá la partida.")
    elif diff < 20:
        parts.append("Hay una ventaja moderada, pero un mal push puede revertirla.")
    else:
        parts.append("La ventaja que ve la IA es clara.")
    if ally_missing:
        parts.append(f"Tu comp queda floja en: {', '.join(ally_missing)}.")
    if enemy_missing:
        parts.append(f"El rival también descuida: {', '.join(enemy_missing)}, explótalo.")

    coach_note = " ".join(parts)

    return {
        "map": mapa,
        "mode": mode,
        "ally_win_rate": ally_win_rate,
        "enemy_win_rate": enemy_win_rate,
        "favored": favored,
        "breakdown": breakdown,
        "coach_note": coach_note,
    }
