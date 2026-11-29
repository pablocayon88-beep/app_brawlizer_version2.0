"""Heuristic Brawl Stars Draft Coach.

Ports & extends the original Python IA logic:
- map/mode tier list score
- role-based counter matrix + hard counters
- team synergy bonuses
- role balance bonus (encourages tank/damage/support mix)
- anti-pick penalty (candidate heavily countered by enemy team)
Returns:
  {
    "recomendaciones": [{"nombre", "score", "reasons": [..], "role"}],
    "bans": [{"nombre", "threat_score"}, ...],
    "win_rate": 0..100,
    "team_composition": {...},
    "coach_note": "..."
  }
"""

from __future__ import annotations
from typing import List, Dict, Any
from data.brawlers import BRAWLERS_ENRICHED, find_brawler
from data.maps import find_mode_for_map
from data.meta import (
    tier_score,
    COUNTERS_ROLE,
    range_advantage,
    synergy,
    hard_counter_bonus,
)

REQUIRED_ROLES = ["Tank", "Damage Dealer", "Support"]


def _role_balance_bonus(candidate_role: str, ally_roles: List[str]) -> float:
    """Reward candidate that fills a missing critical role."""
    missing = [r for r in REQUIRED_ROLES if r not in ally_roles]
    if candidate_role in missing:
        return 0.6
    # Small penalty if we already have this role x2 among allies
    if ally_roles.count(candidate_role) >= 2:
        return -0.3
    return 0.0


def _counter_score(attacker: dict, defender: dict) -> float:
    a_role = attacker["role"]
    d_role = defender["role"]
    base = COUNTERS_ROLE.get(a_role, {}).get(d_role, 0.5)
    base += range_advantage(attacker.get("range", "medium"), defender.get("range", "medium"))
    base += hard_counter_bonus(attacker["name"], defender["name"])
    return max(0.0, min(1.2, base))


def _synergy_score(candidate: dict, allies: List[dict]) -> float:
    return sum(synergy(candidate["name"], a["name"]) for a in allies)


def score_candidate(candidate: dict, mode: str, allies: List[dict], enemies: List[dict]) -> Dict[str, Any]:
    """Compute weighted score for a candidate brawler."""
    reasons: List[str] = []

    # 1. Map/mode fit
    t = tier_score(mode, candidate["name"])
    map_component = t * 1.5  # weight 1.5, range 1.5..7.5
    if t >= 5:
        reasons.append(f"Tier S en {mode}")
    elif t >= 4:
        reasons.append(f"Tier A en {mode}")

    # 2. Counter enemies
    counter_component = 0.0
    for e in enemies:
        c = _counter_score(candidate, e)
        counter_component += c
        if c >= 0.85:
            reasons.append(f"Counter fuerte a {e['name']}")
    counter_component *= 1.8  # weight

    # 3. Anti-pick: how badly enemies counter candidate
    anti_component = 0.0
    for e in enemies:
        c = _counter_score(e, candidate)
        anti_component += c
    anti_component *= -1.2  # penalty

    # 4. Synergy with allies
    synergy_component = _synergy_score(candidate, allies) * 3.0
    if synergy_component > 0.8:
        allied_names = [a["name"] for a in allies if synergy(candidate["name"], a["name"]) > 0]
        if allied_names:
            reasons.append(f"Sinergia con {', '.join(allied_names)}")

    # 5. Role balance
    ally_roles = [a["role"] for a in allies]
    role_component = _role_balance_bonus(candidate["role"], ally_roles) * 2.0
    if role_component > 0.5:
        reasons.append(f"Cubre rol faltante: {candidate['role']}")

    total = map_component + counter_component + anti_component + synergy_component + role_component

    return {
        "brawler": candidate,
        "score": total,
        "components": {
            "map": round(map_component, 2),
            "counter": round(counter_component, 2),
            "anti_pick": round(anti_component, 2),
            "synergy": round(synergy_component, 2),
            "role_balance": round(role_component, 2),
        },
        "reasons": reasons[:3],
    }


def _normalize_scores(items: List[dict]) -> List[dict]:
    """Compute a stable, meaningful display % (50..99) based on absolute score.

    Adds a small rank-based tiebreaker so ties visually differentiate.
    """
    if not items:
        return items
    for idx, i in enumerate(items):
        pct = 55 + (i["score"] - 5) * 3.2 - idx * 0.6
        i["display_score"] = round(max(50.0, min(99.0, pct)), 1)
    return items


def recommend(mapa: str, aliados: List[str], enemigos: List[str], bans: List[str] = None, first_pick: str = "blue", owned_brawlers: List[str] = None) -> Dict[str, Any]:
    mode = find_mode_for_map(mapa) if mapa else "Gem Grab"
    allies_b = [b for b in (find_brawler(n) for n in aliados) if b]
    enemies_b = [b for b in (find_brawler(n) for n in enemigos) if b]
    banned_b = [b for b in (find_brawler(n) for n in (bans or [])) if b]

    picked_names = {b["name"] for b in allies_b + enemies_b + banned_b}

    # Score every unpicked, unbanned brawler
    candidates = [b for b in BRAWLERS_ENRICHED if b["name"] not in picked_names]

    # Filter by roster ownership if provided (case-insensitive match)
    owned_filter_applied = False
    if owned_brawlers:
        owned_set = {n.strip().lower() for n in owned_brawlers if n}
        filtered = [c for c in candidates if c["name"].lower() in owned_set]
        if filtered:
            candidates = filtered
            owned_filter_applied = True
    scored = [score_candidate(c, mode, allies_b, enemies_b) for c in candidates]
    scored.sort(key=lambda x: x["score"], reverse=True)

    top = scored[:6]
    _normalize_scores(top)

    # Bans: brawlers that would score highest FOR the enemy team. Bans consider
    # the ENTIRE pool (enemies can pick anything, not just what the user owns).
    ban_pool = [b for b in BRAWLERS_ENRICHED if b["name"] not in picked_names]
    ban_scored = [
        score_candidate(c, mode, enemies_b, allies_b)
        for c in ban_pool
        if c["name"] not in {t["brawler"]["name"] for t in top}
    ]
    ban_scored.sort(key=lambda x: x["score"], reverse=True)
    top_bans = ban_scored[:3]
    _normalize_scores(top_bans)

    # Win rate estimate: baseline 50 + weighted by top pick score & counters
    if top:
        best_score = top[0]["score"]
        win_rate = max(35, min(85, 50 + (best_score - 5) * 3))
    else:
        win_rate = 50

    # Team composition analysis
    ally_roles = [a["role"] for a in allies_b]
    missing_roles = [r for r in REQUIRED_ROLES if r not in ally_roles]

    # Build response
    recomendaciones = [
        {
            "nombre": r["brawler"]["name"],
            "id": r["brawler"]["id"],
            "role": r["brawler"]["role"],
            "image": r["brawler"]["image"],
            "score": round(r["score"], 2),
            "match_pct": r["display_score"],
            "reasons": r["reasons"],
            "components": r["components"],
        }
        for r in top
    ]

    bans = [
        {
            "nombre": b["brawler"]["name"],
            "id": b["brawler"]["id"],
            "role": b["brawler"]["role"],
            "image": b["brawler"]["image"],
            "threat_score": round(b["score"], 2),
            "threat_pct": b["display_score"],
        }
        for b in top_bans
    ]

    coach_note = _generate_coach_note(mode, mapa, recomendaciones, bans, missing_roles, first_pick)

    return {
        "map": mapa,
        "mode": mode,
        "first_pick": first_pick,
        "recomendaciones": recomendaciones,
        "bans": bans,
        "win_rate": round(win_rate, 1),
        "team_composition": {
            "ally_roles": ally_roles,
            "missing_roles": missing_roles,
        },
        "coach_note": coach_note,
        "owned_filter_applied": owned_filter_applied,
        "candidate_pool_size": len(candidates),
    }


def evaluate_matchup(mapa: str, aliados: List[str], enemigos: List[str]) -> Dict[str, Any]:
    """Evalúa el draft YA CERRADO: compara el equipo aliado completo contra el
    equipo enemigo completo (en vez de sugerir el siguiente pick) y devuelve
    una probabilidad de victoria estimada para cada bando.
    """
    mode = find_mode_for_map(mapa) if mapa else "Gem Grab"
    allies_b = [b for b in (find_brawler(n) for n in aliados) if b]
    enemies_b = [b for b in (find_brawler(n) for n in enemigos) if b]

    def team_map_score(team: List[dict]) -> float:
        return sum(tier_score(mode, b["name"]) for b in team)

    def team_counter_score(team: List[dict], rival: List[dict]) -> float:
        total = 0.0
        for a in team:
            for e in rival:
                total += _counter_score(a, e)
        return total

    def team_synergy_score(team: List[dict]) -> float:
        total = 0.0
        for i in range(len(team)):
            for j in range(i + 1, len(team)):
                total += synergy(team[i]["name"], team[j]["name"])
        return total

    ally_map = team_map_score(allies_b)
    enemy_map = team_map_score(enemies_b)
    ally_counter = team_counter_score(allies_b, enemies_b)
    enemy_counter = team_counter_score(enemies_b, allies_b)
    ally_synergy = team_synergy_score(allies_b)
    enemy_synergy = team_synergy_score(enemies_b)

    # Mismos pesos que score_candidate, para que "next pick" y "matchup final"
    # cuenten la historia de forma consistente.
    ally_total = ally_map * 1.5 + ally_counter * 1.8 + ally_synergy * 3.0
    enemy_total = enemy_map * 1.5 + enemy_counter * 1.8 + enemy_synergy * 3.0

    diff = ally_total - enemy_total
    ally_win_rate = max(10.0, min(90.0, 50.0 + diff * 2.2))
    enemy_win_rate = round(100.0 - ally_win_rate, 1)
    ally_win_rate = round(ally_win_rate, 1)

    ally_roles = [a["role"] for a in allies_b]
    enemy_roles = [e["role"] for e in enemies_b]
    ally_missing = [r for r in REQUIRED_ROLES if r not in ally_roles]
    enemy_missing = [r for r in REQUIRED_ROLES if r not in enemy_roles]

    favored = "ally" if ally_win_rate >= enemy_win_rate else "enemy"
    coach_note = _generate_matchup_note(
        mode, mapa, ally_win_rate, enemy_win_rate, favored, ally_missing, enemy_missing
    )

    return {
        "map": mapa,
        "mode": mode,
        "ally_win_rate": ally_win_rate,
        "enemy_win_rate": enemy_win_rate,
        "favored": favored,
        "breakdown": {
            "ally": {
                "map": round(ally_map, 2),
                "counter": round(ally_counter, 2),
                "synergy": round(ally_synergy, 2),
                "total": round(ally_total, 2),
                "missing_roles": ally_missing,
            },
            "enemy": {
                "map": round(enemy_map, 2),
                "counter": round(enemy_counter, 2),
                "synergy": round(enemy_synergy, 2),
                "total": round(enemy_total, 2),
                "missing_roles": enemy_missing,
            },
        },
        "coach_note": coach_note,
    }


def _generate_matchup_note(mode, mapa, ally_wr, enemy_wr, favored, ally_missing, enemy_missing):
    parts = []
    if favored == "ally":
        parts.append(f"En {mapa or 'este mapa'} ({mode}) tu comp parte como favorita: {ally_wr}% de victoria estimada.")
    else:
        parts.append(f"En {mapa or 'este mapa'} ({mode}) el rival parte favorito: {enemy_wr}% de victoria estimada para ellos.")

    diff = abs(ally_wr - enemy_wr)
    if diff < 8:
        parts.append("El matchup está muy parejo, la ejecución in-game decidirá la partida.")
    elif diff < 20:
        parts.append("Hay una ventaja moderada, pero un mal push puede revertirla.")
    else:
        parts.append("La ventaja es clara según counters, sinergias y tier list del mapa.")

    if ally_missing:
        parts.append(f"Tu comp queda floja en rol {', '.join(ally_missing)}.")
    if enemy_missing:
        parts.append(f"El rival también descuida el rol {', '.join(enemy_missing)}, explótalo.")

    return " ".join(parts)


def _generate_coach_note(mode, mapa, recs, bans, missing_roles, first_pick):
    if not recs:
        return "Añade al menos un brawler enemigo o aliado para calcular la mejor pick."

    top = recs[0]
    parts = []
    parts.append(f"En {mapa or 'este mapa'} ({mode}), {top['nombre']} es tu mejor apuesta ({top['match_pct']}% fit).")

    if top.get("reasons"):
        parts.append(" ".join(top["reasons"]) + ".")

    if bans:
        parts.append(f"BAN prioritario: {bans[0]['nombre']} — su amenaza escala rápido si el rival lo saca.")

    if missing_roles:
        parts.append(f"Tu comp necesita rol {', '.join(missing_roles)} para no ser desbalanceada.")

    if first_pick == "blue":
        parts.append("Tienes primer pick: no reveles carta pesada, deja counter en la manga.")
    else:
        parts.append("Segundo pick: aprovecha para contrarrestar el enemigo pick a pick.")

    return " ".join(parts)
