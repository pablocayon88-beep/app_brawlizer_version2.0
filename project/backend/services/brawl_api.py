"""Brawl Stars official Supercell API client.

Notes:
- Requires BRAWL_API_KEY (JWT) with server IP whitelisted at developer.brawlstars.com
- Endpoints used: /v1/players/{tag}, /v1/players/{tag}/battlelog, /v1/brawlers
"""

from __future__ import annotations
import os
import requests
from typing import Dict, Any, Optional
from urllib.parse import quote

BASE_URL = "https://api.brawlstars.com/v1"


def _key() -> str:
    return os.environ.get("BRAWL_API_KEY", "").strip()


def _normalize_tag(tag: str) -> str:
    t = (tag or "").strip().upper().lstrip("#")
    # Common mistake: user pastes with lowercase o instead of 0
    return f"#{t}"


class BrawlApiError(Exception):
    def __init__(self, status: int, message: str):
        self.status = status
        self.message = message
        super().__init__(f"[{status}] {message}")


def _get(path: str) -> Dict[str, Any]:
    key = _key()
    if not key:
        raise BrawlApiError(500, "BRAWL_API_KEY no configurada")
    headers = {"Authorization": f"Bearer {key}", "Accept": "application/json"}
    try:
        r = requests.get(f"{BASE_URL}{path}", headers=headers, timeout=10)
    except requests.exceptions.RequestException as e:
        raise BrawlApiError(502, f"Error de red: {e}")
    if r.status_code == 200:
        return r.json()
    try:
        data = r.json()
        reason = data.get("reason") or data.get("message") or "error"
    except Exception:
        reason = r.text[:200] or "error"
    raise BrawlApiError(r.status_code, reason)


def get_player(tag: str) -> Dict[str, Any]:
    tag = _normalize_tag(tag)
    encoded = quote(tag, safe="")
    return _get(f"/players/{encoded}")


def get_battlelog(tag: str) -> Dict[str, Any]:
    tag = _normalize_tag(tag)
    encoded = quote(tag, safe="")
    return _get(f"/players/{encoded}/battlelog")
