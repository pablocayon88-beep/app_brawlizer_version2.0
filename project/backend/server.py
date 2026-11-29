from fastapi import FastAPI, APIRouter, HTTPException
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Any, Dict
import uuid
from datetime import datetime, timezone

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

import sys
sys.path.insert(0, str(ROOT_DIR))

from data.brawlers import BRAWLERS_ENRICHED
from data.maps import MAPS, MODES
from services.ia_propia import recommend, evaluate_matchup
# Nota: la IA heurística genérica original sigue disponible en services/coach.py
# por si quieres volver a ella o comparar resultados; solo tendrías que
# cambiar el import de arriba de vuelta a "from services.coach import ...".
from services.brawl_api import get_player, get_battlelog, BrawlApiError

# ------------------------------------------------------------------
# Almacenamiento de drafts guardados: EN MEMORIA.
# Vive mientras el proceso de uvicorn esté corriendo; al reiniciar
# el servidor se pierde. Es la opción más simple para probar todo
# el resto de la app sin montar ninguna base de datos.
#
# Si más adelante quieres persistencia real, sustituye esta lista
# por una base de datos (SQLite es la opción más simple para un
# proyecto de este tamaño) — las tres rutas de abajo (/drafts/save,
# /drafts, /drafts/{id}) son las únicas que tocarían.
# ------------------------------------------------------------------
_DRAFTS_STORE: List[Dict[str, Any]] = []

app = FastAPI(title="Brawlyzer API")

# Sirve las imágenes descargadas por scripts/download_assets.py en
# /static/... (por ejemplo /static/brawlers/borders/16000108.png), para
# que la app funcione sin conexión a internet una vez descargadas.
_STATIC_DIR = Path(__file__).parent / "static"
_STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")
api_router = APIRouter(prefix="/api")


@app.on_event("startup")
async def _descargar_assets_si_faltan():
    """Primer arranque: baja a disco las imagenes/fuentes que falten (en segundo
    plano, sin retrasar ni romper el arranque). Si ya estan todas, no toca la red;
    si no hay internet, lo intentara de nuevo en el proximo arranque."""
    import importlib.util
    import threading

    def _worker():
        try:
            spec = importlib.util.spec_from_file_location(
                "download_assets", ROOT_DIR / "scripts" / "download_assets.py"
            )
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            if mod.needs_download():
                logger.info("Descargando imagenes/fuentes que faltan (solo la primera vez)...")
                mod.run(verbose=False)
        except Exception:  # noqa: BLE001
            logger.warning("No se pudieron descargar los assets ahora; se reintentara al reiniciar.", exc_info=True)

    threading.Thread(target=_worker, daemon=True).start()


# ============ Models ============
class RecommendRequest(BaseModel):
    mapa: Optional[str] = None
    aliados: List[str] = Field(default_factory=list)
    enemigos: List[str] = Field(default_factory=list)
    bans: List[str] = Field(default_factory=list)  # brawlers baneados por cualquiera de los dos equipos
    first_pick: str = "blue"  # "blue" or "red"
    owned_brawlers: Optional[List[str]] = None  # If provided, restrict recs to these


class EvaluateRequest(BaseModel):
    mapa: Optional[str] = None
    aliados: List[str] = Field(default_factory=list)
    enemigos: List[str] = Field(default_factory=list)


class DraftRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    player_tag: Optional[str] = None
    mapa: Optional[str] = None
    mode: Optional[str] = None
    aliados: List[str] = Field(default_factory=list)
    enemigos: List[str] = Field(default_factory=list)
    ally_bans: List[str] = Field(default_factory=list)
    enemy_bans: List[str] = Field(default_factory=list)
    result: Dict[str, Any] = Field(default_factory=dict)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# ============ Routes ============
@api_router.get("/")
async def root():
    return {"message": "Brawlyzer API online", "version": "2.0"}


@api_router.get("/brawlers")
async def list_brawlers():
    return {"count": len(BRAWLERS_ENRICHED), "brawlers": BRAWLERS_ENRICHED}


@api_router.get("/maps")
async def list_maps():
    return {"modes": MODES, "maps": MAPS}


@api_router.post("/draft/recommend")
async def draft_recommend(req: RecommendRequest):
    try:
        result = recommend(
            mapa=req.mapa or "",
            aliados=req.aliados,
            enemigos=req.enemigos,
            bans=req.bans,
            first_pick=req.first_pick,
            owned_brawlers=req.owned_brawlers,
        )
        return result
    except Exception as e:
        logger.exception("recommend failed")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.post("/draft/evaluate")
async def draft_evaluate(req: EvaluateRequest):
    try:
        result = evaluate_matchup(
            mapa=req.mapa or "",
            aliados=req.aliados,
            enemigos=req.enemigos,
        )
        return result
    except Exception as e:
        logger.exception("evaluate failed")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.get("/player/{tag}")
async def player_lookup(tag: str):
    try:
        return get_player(tag)
    except BrawlApiError as e:
        raise HTTPException(status_code=e.status if e.status < 600 else 502, detail=e.message)


@api_router.get("/player/{tag}/battlelog")
async def player_battlelog(tag: str):
    try:
        return get_battlelog(tag)
    except BrawlApiError as e:
        raise HTTPException(status_code=e.status if e.status < 600 else 502, detail=e.message)


@api_router.post("/drafts/save")
async def save_draft(record: DraftRecord):
    doc = record.model_dump()
    _DRAFTS_STORE.insert(0, doc)  # más reciente primero
    return {"ok": True, "id": record.id}


@api_router.get("/drafts")
async def list_drafts(tag: Optional[str] = None, limit: int = 20):
    items = _DRAFTS_STORE
    if tag:
        items = [d for d in items if d.get("player_tag") == tag]
    return {"drafts": items[:limit]}


@api_router.delete("/drafts/{draft_id}")
async def delete_draft(draft_id: str):
    global _DRAFTS_STORE
    before = len(_DRAFTS_STORE)
    _DRAFTS_STORE = [d for d in _DRAFTS_STORE if d.get("id") != draft_id]
    if len(_DRAFTS_STORE) == before:
        raise HTTPException(status_code=404, detail="not found")
    return {"ok": True}


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
