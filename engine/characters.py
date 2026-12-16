"""
Character & Cast Builder for the Hypergamy Dating Games.
Builds usable, stateful 2D characters directly from the real
Columbia University Speed Dating Dataset (Speed_Dating_Data.csv).
"""

import csv
import os
from dataclasses import dataclass, field as dc_field, asdict
from typing import Dict, List, Optional

DATA_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "data", "Speed_Dating_Data.csv"
)

INTEREST_LABELS = {
    "sports": "Sports",
    "tvsports": "Watching Sports",
    "exercise": "Fitness",
    "dining": "Foodie",
    "museums": "Museums",
    "art": "Art",
    "hiking": "Hiking",
    "gaming": "Gaming",
    "clubbing": "Clubbing",
    "reading": "Reading",
    "tv": "TV Shows",
    "theater": "Theater",
    "movies": "Movies",
    "concerts": "Concerts",
    "music": "Music",
    "shopping": "Shopping",
    "yoga": "Yoga",
}

MALE_NAMES = [
    "Leo", "Max", "Sam", "Liam", "Noah", "Ethan", "Kai", "Owen",
    "Milo", "Lucas", "Julian", "Ryan", "Dylan", "Theo", "Felix",
    "Caleb", "Jude", "Nolan", "Eli", "Cole", "Arlo", "Toby", "Zane", "Evan",
]

FEMALE_NAMES = [
    "Chloe", "Ava", "Maya", "Noa", "Zoe", "Luna", "Nora", "Iris",
    "Ruby", "Mila", "Clara", "Elena", "Sofia", "Lily", "Hana",
    "Tara", "Cleo", "Jade", "Vera", "Nina", "Aria", "Rose", "Ivy", "Gemma",
]

SKIN_TONES = ["#FDE0C8", "#F5C49E", "#E0A370", "#B97A4B", "#854F2D"]
HAIR_COLORS = ["#1C1917", "#4A2C2A", "#8C5230", "#D4A34A", "#A8382B"]
MALE_HAIR_STYLES = ["short", "spiky", "curly", "side_part", "buzz"]
FEMALE_HAIR_STYLES = ["long_wave", "bob", "ponytail", "bun", "bangs"]
MALE_SHIRTS = ["#38BDF8", "#0284C7", "#16A34A", "#F2B448", "#6366F1", "#EA580C"]
FEMALE_SHIRTS = ["#FB7185", "#EC4899", "#A855F7", "#F2B448", "#14B8A6", "#C94C38"]

SPECIAL_CHARACTERS = [
    {
        "id": "matchmaker",
        "name": "Aria",
        "role": "Matchmaker · Player 1",
        "tagline": "Links singles into booths and triggers Augmenting Swaps.",
        "sprite_url": "/static/sprites/special_matchmaker.png",
        "accent": "#FFF1F2",
    },
    {
        "id": "saboteur",
        "name": "Vex",
        "role": "Saboteur · Chaos AI",
        "tagline": "Snips heart-strings with Min-Cut and inflates pickiness.",
        "sprite_url": "/static/sprites/special_saboteur.png",
        "accent": "#FEE2E2",
    },
]


def _safe_float(val: Optional[str], default: Optional[float] = None) -> Optional[float]:
    if val is None:
        return default
    s = val.strip()
    if not s or s.upper() == "NA":
        return default
    try:
        return float(s)
    except ValueError:
        return default


def _safe_int(val: Optional[str], default: int = 0) -> int:
    f = _safe_float(val)
    return int(round(f)) if f is not None else default


def _clean_text(val: Optional[str], fallback: str) -> str:
    if not val:
        return fallback
    s = " ".join(val.strip().split())
    if not s or s.upper() == "NA":
        return fallback
    acronyms = {"ceo": "CEO", "cfo": "CFO", "mba": "MBA", "phd": "PhD", "it": "IT", "pr": "PR"}
    titled = s.title() if s.islower() or s.isupper() else s
    words = [acronyms.get(w.lower(), w) for w in titled.split(" ")]
    return " ".join(words)


@dataclass
class Character:
    iid: int
    wave: int
    gender: str  # "M" or "F"
    name: str
    age: int
    field: str
    career: str
    top_hobbies: List[str]
    bio: str
    avg_attr: float
    avg_fun: float
    avg_intel: float
    avg_shar: float
    likes_received: int
    likes_given: int
    dates_count: int
    accept_rate: float
    pickiness: float
    is_star: bool
    sprite_url: str = ""
    patience_max: int = 3
    avatar: Dict = dc_field(default_factory=dict)
    outgoing: Dict[int, Dict] = dc_field(default_factory=dict)

    def to_dict(self, include_outgoing: bool = True) -> Dict:
        d = asdict(self)
        if not include_outgoing:
            d.pop("outgoing", None)
        return d


def _build_avatar(iid: int, gender: str, avg_intel: float, reading_score: float, is_star: bool) -> Dict:
    skin = SKIN_TONES[(iid * 7 + 3) % len(SKIN_TONES)]
    hair_color = HAIR_COLORS[(iid * 11 + 1) % len(HAIR_COLORS)]
    if gender == "M":
        hair_style = MALE_HAIR_STYLES[iid % len(MALE_HAIR_STYLES)]
        shirt_color = MALE_SHIRTS[(iid * 3) % len(MALE_SHIRTS)]
    else:
        hair_style = FEMALE_HAIR_STYLES[iid % len(FEMALE_HAIR_STYLES)]
        shirt_color = FEMALE_SHIRTS[(iid * 5) % len(FEMALE_SHIRTS)]

    has_glasses = (avg_intel >= 7.6 or reading_score >= 8.0) and (iid % 2 == 0)
    return {
        "skin_tone": skin,
        "hair_color": hair_color,
        "hair_style": hair_style,
        "shirt_color": shirt_color,
        "glasses": has_glasses,
        "star_crown": is_star,
    }


def load_all_waves(csv_path: str = DATA_PATH) -> Dict[int, List[Character]]:
    """Parse Speed_Dating_Data.csv into wave -> list of Character objects."""
    with open(csv_path, mode="r", encoding="ISO-8859-1") as f:
        rows = list(csv.DictReader(f))

    # Aggregate raw info per iid
    raw_by_iid: Dict[int, Dict] = {}
    for r in rows:
        iid = _safe_int(r.get("iid"))
        if iid <= 0:
            continue

        if iid not in raw_by_iid:
            gender = "M" if r.get("gender") == "1" else "F"
            hobbies_scores = []
            for col, label in INTEREST_LABELS.items():
                score = _safe_float(r.get(col), 0.0) or 0.0
                hobbies_scores.append((score, label))
            hobbies_scores.sort(key=lambda x: (-x[0], x[1]))
            top_hobbies = [lbl for sc, lbl in hobbies_scores[:2] if sc > 0] or ["Music", "Movies"]

            raw_by_iid[iid] = {
                "iid": iid,
                "wave": _safe_int(r.get("wave"), 1),
                "gender": gender,
                "age": _safe_int(r.get("age"), 24),
                "field": _clean_text(r.get("field"), "Liberal Arts"),
                "career": _clean_text(r.get("career"), "Grad Student"),
                "top_hobbies": top_hobbies,
                "reading_score": _safe_float(r.get("reading"), 5.0) or 5.0,
                "attr_recv": [],
                "fun_recv": [],
                "intel_recv": [],
                "shar_recv": [],
                "likes_received": 0,
                "likes_given": 0,
                "dates_count": 0,
                "outgoing": {},
            }

        entry = raw_by_iid[iid]
        pid = _safe_int(r.get("pid"))
        dec = r.get("dec")
        dec_o = r.get("dec_o")

        if dec in ("0", "1"):
            entry["dates_count"] += 1
            if dec == "1":
                entry["likes_given"] += 1

        if dec_o == "1":
            entry["likes_received"] += 1

        # Ratings received from partner (*_o columns)
        for col, key in [("attr_o", "attr_recv"), ("fun_o", "fun_recv"), ("intel_o", "intel_recv"), ("shar_o", "shar_recv")]:
            val = _safe_float(r.get(col))
            if val is not None:
                entry[key].append(val)

        if pid > 0:
            entry["outgoing"][pid] = {
                "dec": 1 if dec == "1" else 0,
                "dec_o": 1 if dec_o == "1" else 0,
                "match": 1 if r.get("match") == "1" else 0,
                "attr": _safe_float(r.get("attr"), 5.0) or 5.0,
                "fun": _safe_float(r.get("fun"), 5.0) or 5.0,
                "intel": _safe_float(r.get("intel"), 5.0) or 5.0,
                "shar": _safe_float(r.get("shar"), 5.0) or 5.0,
                "like": _safe_float(r.get("like"), 5.0) or 5.0,
            }

    # Group by wave and assign unique names + Top-15% Star status per gender
    waves: Dict[int, List[Character]] = {}
    by_wave_gender: Dict[tuple, List[Dict]] = {}
    for entry in raw_by_iid.values():
        by_wave_gender.setdefault((entry["wave"], entry["gender"]), []).append(entry)

    for (wave_num, gender), group in by_wave_gender.items():
        # Rank for Star designation (likes received + avg attractiveness)
        def _star_rank(e: Dict) -> tuple:
            avg_a = sum(e["attr_recv"]) / len(e["attr_recv"]) if e["attr_recv"] else 5.0
            return (e["likes_received"], avg_a, -e["iid"])

        ranked_ids = [e["iid"] for e in sorted(group, key=_star_rank, reverse=True)]
        star_cutoff = max(1, round(len(group) * 0.15))
        star_set = set(ranked_ids[:star_cutoff])

        # Assign clean unique names within this wave
        group_sorted_id = sorted(group, key=lambda e: e["iid"])
        name_pool = MALE_NAMES if gender == "M" else FEMALE_NAMES

        star_idx = 0
        reg_idx = 0
        for idx, e in enumerate(group_sorted_id):
            base_name = name_pool[idx % len(name_pool)]
            avg_attr = round(sum(e["attr_recv"]) / len(e["attr_recv"]), 1) if e["attr_recv"] else 6.0
            avg_fun = round(sum(e["fun_recv"]) / len(e["fun_recv"]), 1) if e["fun_recv"] else 6.0
            avg_intel = round(sum(e["intel_recv"]) / len(e["intel_recv"]), 1) if e["intel_recv"] else 7.0
            avg_shar = round(sum(e["shar_recv"]) / len(e["shar_recv"]), 1) if e["shar_recv"] else 5.5

            dates_n = max(1, e["dates_count"])
            accept_rate = round((e["likes_given"] / dates_n) * 100, 1)
            pickiness = round(10.0 - (e["likes_given"] / dates_n) * 9.0, 1)
            is_star = e["iid"] in star_set

            prefix = "man" if gender == "M" else "woman"
            if is_star:
                sprite_url = f"/static/sprites/{prefix}_star_{star_idx % 2}.png"
                star_idx += 1
            else:
                sprite_url = f"/static/sprites/{prefix}_reg_{reg_idx % 6}.png"
                reg_idx += 1

            bio = f"{e['field']} · Loves {' & '.join(e['top_hobbies'])}"
            avatar = _build_avatar(e["iid"], gender, avg_intel, e["reading_score"], is_star)

            char = Character(
                iid=e["iid"],
                wave=wave_num,
                gender=gender,
                name=base_name,
                age=e["age"],
                field=e["field"],
                career=e["career"],
                top_hobbies=e["top_hobbies"],
                bio=bio,
                avg_attr=avg_attr,
                avg_fun=avg_fun,
                avg_intel=avg_intel,
                avg_shar=avg_shar,
                likes_received=e["likes_received"],
                likes_given=e["likes_given"],
                dates_count=e["dates_count"],
                accept_rate=accept_rate,
                pickiness=pickiness,
                is_star=is_star,
                sprite_url=sprite_url,
                avatar=avatar,
                outgoing=e["outgoing"],
            )
            waves.setdefault(wave_num, []).append(char)

    for w in waves:
        waves[w].sort(key=lambda c: (c.gender, -int(c.is_star), c.iid))

    return waves


if __name__ == "__main__":
    all_waves = load_all_waves()
    print(f"Loaded {len(all_waves)} waves, total {sum(len(v) for v in all_waves.values())} characters.")
    w1 = all_waves[1]
    print(f"Wave 1 sample ({len(w1)} chars):")
    for c in w1[:4]:
        print(f"  {'★ ' if c.is_star else '  '}{c.name} (#{c.iid}, {c.gender}, {c.age}) | {c.bio} | Attr={c.avg_attr}, LikesRecv={c.likes_received}, Pickiness={c.pickiness}")
