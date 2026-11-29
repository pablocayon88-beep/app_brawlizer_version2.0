"""Meta / tier lists per game mode + counter matrix + synergies.

Compact heuristic data. Uses role-based inference to fill gaps.
Tier S=5, A=4, B=3, C=2, D=1
"""

# Base tier list per mode. Brawlers not listed default to B (3).
TIER_LIST = {
    "Gem Grab": {
        "S": ["Gene", "Pam", "Tara", "Amber", "Sandy", "Byron", "Poco", "Kit"],
        "A": ["Piper", "Nita", "Rosa", "Colette", "Frank", "Doug", "Mr. P", "Emz", "Otis"],
        "B": ["Shelly", "Rico", "8-Bit", "Sprout", "Bea", "Lou", "Bo", "Belle"],
        "C": ["Bull", "Darryl", "Edgar", "Mortis", "Leon", "Buzz"],
    },
    "Brawl Ball": {
        "S": ["Frank", "El Primo", "Rosa", "Kenji", "Melodie", "Buzz", "Hank", "Draco"],
        "A": ["Bibi", "Fang", "Mortis", "Edgar", "Cordelius", "Sam", "Ash", "Charlie"],
        "B": ["Shelly", "Bull", "Poco", "Gene", "Max", "Meg", "Buster", "Ollie"],
        "C": ["Piper", "Brock", "Rico", "Bo", "Colt"],
    },
    "Knockout": {
        "S": ["Piper", "Angelo", "Bonnie", "Mandy", "Belle", "Nani", "Maisie"],
        "A": ["Brock", "Bea", "Byron", "Colt", "Tick", "Gale", "Fang", "Surge"],
        "B": ["Colette", "Emz", "Gene", "Tara", "Lou", "Pearl", "R-T", "Otis"],
        "C": ["Frank", "El Primo", "Bull", "Rosa"],
    },
    "Bounty": {
        "S": ["Piper", "Angelo", "Belle", "Bonnie", "Mandy", "Maisie"],
        "A": ["Brock", "Nani", "Byron", "Bea", "Colt", "Tick"],
        "B": ["Bo", "Emz", "Gale", "Fang", "Surge"],
        "C": ["Frank", "El Primo", "Rosa"],
    },
    "Heist": {
        "S": ["Colt", "Bull", "Darryl", "Dynamike", "Edgar", "Kenji", "Melodie"],
        "A": ["Shelly", "Frank", "El Primo", "Rosa", "Ash", "Buster", "Hank", "Chester"],
        "B": ["Bibi", "Fang", "Carl", "8-Bit", "Amber"],
        "C": ["Piper", "Brock", "Rico", "Bo"],
    },
    "Hot Zone": {
        "S": ["Rico", "Emz", "Colette", "Jessie", "Griff", "Charlie", "Willow"],
        "A": ["Gene", "Tara", "Sandy", "Byron", "Amber", "Otis", "Pam"],
        "B": ["Bea", "Piper", "Nita", "Rosa", "Frank"],
        "C": ["Edgar", "Mortis", "Leon"],
    },
    "Duel": {
        "S": ["Fang", "Cordelius", "Leon", "Buzz", "Melodie", "Kenji", "Mortis"],
        "A": ["Colt", "Rico", "Shelly", "Bibi", "Sam", "Chester", "R-T"],
        "B": ["Piper", "Bea", "Byron", "Emz"],
        "C": ["Frank", "El Primo", "Bull"],
    },
    "Wipeout": {
        "S": ["Piper", "Bonnie", "Angelo", "Belle", "Mandy"],
        "A": ["Brock", "Nani", "Byron", "Colt"],
        "B": ["Gene", "Fang", "Colette"],
        "C": ["Frank", "El Primo"],
    },
}

_TIER_SCORE = {"S": 5.0, "A": 4.0, "B": 3.0, "C": 2.0, "D": 1.0}


def tier_score(mode: str, brawler_name: str) -> float:
    """Return numeric tier score for a brawler on a given mode."""
    tiers = TIER_LIST.get(mode, {})
    for tier, names in tiers.items():
        if brawler_name in names:
            return _TIER_SCORE[tier]
    return 3.0  # default B


# Counter matrix: role vs role effectiveness (0..1). Higher = attacker counters defender.
# Format: COUNTERS[attacker_role][defender_role]
COUNTERS_ROLE = {
    "Marksman":  {"Tank": 0.85, "Assassin": 0.55, "Damage Dealer": 0.60, "Support": 0.65, "Controller": 0.55, "Artillery": 0.70, "Marksman": 0.50},
    "Artillery": {"Tank": 0.75, "Marksman": 0.40, "Damage Dealer": 0.55, "Support": 0.65, "Controller": 0.60, "Assassin": 0.35, "Artillery": 0.50},
    "Tank":      {"Assassin": 0.60, "Support": 0.70, "Artillery": 0.65, "Controller": 0.50, "Marksman": 0.30, "Damage Dealer": 0.45, "Tank": 0.50},
    "Assassin":  {"Marksman": 0.80, "Artillery": 0.80, "Support": 0.75, "Controller": 0.65, "Damage Dealer": 0.55, "Tank": 0.40, "Assassin": 0.50},
    "Damage Dealer": {"Tank": 0.60, "Assassin": 0.55, "Support": 0.55, "Controller": 0.50, "Artillery": 0.50, "Marksman": 0.45, "Damage Dealer": 0.50},
    "Controller":{"Assassin": 0.65, "Tank": 0.60, "Damage Dealer": 0.55, "Support": 0.55, "Marksman": 0.45, "Artillery": 0.50, "Controller": 0.50},
    "Support":   {"Tank": 0.55, "Controller": 0.50, "Damage Dealer": 0.50, "Support": 0.50, "Assassin": 0.35, "Marksman": 0.40, "Artillery": 0.45},
}

# Range advantage bonus (long > medium > short)
_RANGE_ORDER = {"long": 3, "medium": 2, "short": 1}


def range_advantage(attacker_range: str, defender_range: str) -> float:
    diff = _RANGE_ORDER.get(attacker_range, 2) - _RANGE_ORDER.get(defender_range, 2)
    return diff * 0.05  # +0.05 per range step advantage


# Specific hard counters (attacker -> defender) that override role heuristic (bonus)
HARD_COUNTERS = {
    "Piper": ["Mortis", "Edgar", "Bull", "Darryl", "Frank"],
    "Emz": ["Edgar", "Mortis", "Leon", "Buzz", "Fang"],
    "Bea": ["Edgar", "Mortis", "El Primo"],
    "Belle": ["Frank", "El Primo", "Bibi", "Buster"],
    "Byron": ["Fang", "Bibi", "Edgar", "Buzz"],
    "Gene": ["Piper", "Bea", "Byron", "Mandy"],
    "Bull": ["Piper", "Brock", "Belle", "Angelo"],
    "Colt": ["Frank", "Rosa", "Bibi"],
    "Fang": ["Bibi", "Frank", "Buster", "Ash"],
    "Mortis": ["Bibi", "Rosa", "Amber", "Sandy", "Nita"],
    "Edgar": ["Bibi", "Bull", "Rosa", "Amber", "Sandy"],
    "Leon": ["Bibi", "Amber", "Sandy", "Tara"],
    "Frank": ["Piper", "Belle", "Colt", "Chester"],
    "Buster": ["Colt", "Frank", "Colette"],
    "Angelo": ["Fang", "Edgar", "Buzz", "Kenji"],
    "Melodie": ["Frank", "Bibi", "Amber"],
    "Kenji": ["Frank", "Amber", "Sandy", "Bibi"],
    "Draco": ["Piper", "Belle", "Colt", "Chester"],
    "Hank": ["Colt", "Piper", "Belle"],
    "Sprout": ["Fang", "Edgar", "Mortis", "Leon"],
    "8-Bit": ["Mortis", "Edgar", "Leon", "Buzz"],
    "Dynamike": ["Fang", "Edgar", "Mortis", "Leon"],
}

# Synergies (brawler + brawler works well together)
SYNERGIES = {
    frozenset(["Gene", "Frank"]): 0.5,
    frozenset(["Gene", "Kenji"]): 0.5,
    frozenset(["Poco", "Frank"]): 0.4,
    frozenset(["Poco", "El Primo"]): 0.4,
    frozenset(["Pam", "Bull"]): 0.5,
    frozenset(["Pam", "Darryl"]): 0.4,
    frozenset(["Byron", "Bull"]): 0.5,
    frozenset(["Byron", "El Primo"]): 0.5,
    frozenset(["Sandy", "Bea"]): 0.4,
    frozenset(["Sandy", "Piper"]): 0.5,
    frozenset(["Tara", "Frank"]): 0.4,
    frozenset(["Tara", "Bull"]): 0.4,
    frozenset(["Kit", "Frank"]): 0.5,
    frozenset(["Kit", "Kenji"]): 0.4,
    frozenset(["Berry", "Frank"]): 0.4,
    frozenset(["Doug", "Frank"]): 0.5,
    frozenset(["Doug", "Kenji"]): 0.4,
}


def synergy(a: str, b: str) -> float:
    return SYNERGIES.get(frozenset([a, b]), 0.0)


def hard_counter_bonus(attacker: str, defender: str) -> float:
    if defender in HARD_COUNTERS.get(attacker, []):
        return 0.25
    return 0.0
