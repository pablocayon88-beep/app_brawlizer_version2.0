"""Brawl Stars brawler catalog loaded from BrawlAPI (107+ brawlers).

Cached JSON at data/brawlers_catalog.json (refresh manually if needed).
Roles are taken from the official 'class' field. Unknowns are backfilled
from local overrides.
"""
from __future__ import annotations
import json
import os
from pathlib import Path

_DIR = Path(__file__).parent
_CATALOG_PATH = _DIR / "brawlers_catalog.json"

# Base desde la que el FRONTEND carga las imágenes. Por defecto apunta a tu
# propio backend (servidas desde backend/static/, sin depender de internet).
# El script backend/scripts/download_assets.py es el único sitio que sigue
# hablando con cdn.brawlify.com (la fuente original), y solo hace falta
# ejecutarlo una vez (o cuando salga un brawler nuevo).
ASSETS_BASE_URL = os.getenv("ASSETS_BASE_URL", "http://localhost:8000/static")

# Fallback role hints for brawlers where BrawlAPI class is 'Unknown'
_ROLE_OVERRIDES = {
    "Shelly": "Damage Dealer", "Nita": "Damage Dealer", "Colt": "Marksman",
    "Bull": "Tank", "Brock": "Marksman", "El Primo": "Tank", "Barley": "Artillery",
    "Poco": "Support", "Rosa": "Tank", "Jessie": "Damage Dealer", "Dynamike": "Artillery",
    "Tick": "Artillery", "8-Bit": "Damage Dealer", "Rico": "Marksman", "Darryl": "Tank",
    "Penny": "Damage Dealer", "Carl": "Damage Dealer", "Jacky": "Tank", "Bo": "Damage Dealer",
    "Emz": "Controller", "Stu": "Assassin", "Piper": "Marksman", "Pam": "Support",
    "Frank": "Tank", "Bibi": "Tank", "Bea": "Marksman", "Nani": "Damage Dealer",
    "Edgar": "Assassin", "Griff": "Damage Dealer", "Grom": "Artillery", "Bonnie": "Marksman",
    "Gale": "Controller", "Colette": "Damage Dealer", "Belle": "Marksman", "Ash": "Tank",
    "Lola": "Damage Dealer", "Sam": "Tank", "Mandy": "Marksman", "Maisie": "Damage Dealer",
    "Hank": "Tank", "Pearl": "Damage Dealer", "Larry & Lawrie": "Damage Dealer",
    "Angelo": "Marksman", "Berry": "Support", "Clancy": "Damage Dealer", "Moe": "Damage Dealer",
    "Juju": "Controller", "Ollie": "Tank", "Finx": "Controller", "Gene": "Controller",
    "Tara": "Controller", "Mortis": "Assassin", "Max": "Assassin", "Mr. P": "Controller",
    "Sprout": "Controller", "Byron": "Support", "Squeak": "Artillery", "Ruffs": "Support",
    "Buzz": "Assassin", "Fang": "Assassin", "Eve": "Controller", "Janet": "Marksman",
    "Otis": "Controller", "Gus": "Support", "Buster": "Tank", "Gray": "Controller",
    "R-T": "Damage Dealer", "Willow": "Controller", "Cordelius": "Assassin", "Doug": "Support",
    "Chuck": "Damage Dealer", "Charlie": "Controller", "Mico": "Assassin", "Kit": "Support",
    "Melodie": "Assassin", "Draco": "Tank", "Lily": "Assassin", "Meeple": "Damage Dealer",
    "Shade": "Assassin", "Lumi": "Damage Dealer", "Jae-yong": "Damage Dealer",
    "Surge": "Damage Dealer", "Lou": "Controller", "Spike": "Damage Dealer",
    "Crow": "Assassin", "Leon": "Assassin", "Sandy": "Controller", "Amber": "Damage Dealer",
    "Meg": "Damage Dealer", "Chester": "Damage Dealer", "Kenji": "Assassin",
    "Wendy": "Marksman", "Nori": "Damage Dealer", "Bolt": "Damage Dealer",
    "Starr Nova": "Damage Dealer", "Damian": "Damage Dealer",
}


def _range_from_role(role: str) -> str:
    return {
        "Tank": "short",
        "Assassin": "short",
        "Marksman": "long",
        "Artillery": "long",
        "Support": "medium",
        "Damage Dealer": "medium",
        "Controller": "medium",
    }.get(role, "medium")


def _hp_from_role(role: str) -> int:
    return {
        "Tank": 9000,
        "Assassin": 6000,
        "Marksman": 4000,
        "Artillery": 4200,
        "Support": 6000,
        "Damage Dealer": 5200,
        "Controller": 4800,
    }.get(role, 5000)


def _load_catalog():
    try:
        with open(_CATALOG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return []
    out = []
    for b in data.get("list", []):
        if not b.get("released", True):
            continue
        name = b["name"]
        cls_name = (b.get("class") or {}).get("name") or "Unknown"
        role = cls_name if cls_name != "Unknown" else _ROLE_OVERRIDES.get(name, "Damage Dealer")
        rarity = (b.get("rarity") or {}).get("name") or "Rare"
        out.append({
            "id": str(b["id"]),
            "sc_id": b["id"],
            "name": name,
            "role": role,
            "rarity": rarity,
            "range": _range_from_role(role),
            "hp": _hp_from_role(role),
            "image": f"{ASSETS_BASE_URL}/brawlers/borders/{b['id']}.png",
            "image_borderless": f"{ASSETS_BASE_URL}/brawlers/borderless/{b['id']}.png",
            "pin": f"{ASSETS_BASE_URL}/brawlers/emoji/{b['id']}.png",
        })
    # Sort by id (older brawlers first)
    out.sort(key=lambda x: x["sc_id"])
    return out


BRAWLERS_ENRICHED = _load_catalog()
BRAWLERS_BY_NAME = {b["name"].lower(): b for b in BRAWLERS_ENRICHED}


def find_brawler(name: str):
    if not name:
        return None
    return BRAWLERS_BY_NAME.get(name.strip().lower())
