"""
Cafe Matchmaker — Graph Theory Dating Game Engine.
Implements:
  - Fixed 12-character café cast (6 Guys Group A, 6 Girls Group B) with
    Appearance / Education (GPA) / Job base ratings, hobbies, minimum standard θ,
    social circles (friends), and testimony ripple effects.
  - Ford-Fulkerson (Edmonds-Karp BFS Max-Flow) for Maximum Cardinality Matching.
  - Hungarian Algorithm (Kuhn-Munkres O(n^3)) for Maximum-Weight Quality Matching.
  - Hall's Marriage Theorem & Loneliness Deficit δ(G) = max(|S| - |N(S)|).
"""

from collections import deque
from copy import deepcopy
import random
from typing import Dict, List, Optional, Set, Tuple

CAFE_STANDARD_GOAL = 7.0
MAX_DAYS = 8

ALL_HOBBIES = [
    "Coffee", "Gaming", "Art", "Hiking", "Music", "Reading", "Cooking", "Fitness",
    "Sports", "Watching Sports", "Foodie", "Museums", "Clubbing", "TV Shows",
    "Theater", "Movies", "Concerts", "Shopping", "Yoga",
]

HOBBY_PROMPTS: Dict[str, Dict[str, str]] = {
    "Coffee": {
        "title": "Compare Pour-Over Roasts",
        "desc": "Ask about their favorite single-origin beans and share tasting notes on the café's espresso.",
        "good_reply": "Finally someone who actually appreciates a good single-origin roast!",
        "bad_reply": "Uh, I just drink tea... I really don't care about bean acidity.",
    },
    "Gaming": {
        "title": "Talk Indie Games & Co-Op",
        "desc": "Bring up your favorite co-op boss fights and ask what they've been playing lately.",
        "good_reply": "Wait, you play that too?! We have to queue up together this weekend!",
        "bad_reply": "Oh... I haven't touched a controller since middle school, honestly.",
    },
    "Art": {
        "title": "Chat About Local Galleries",
        "desc": "Mention a weekend art exhibit downtown and ask what visual styles inspire them.",
        "good_reply": "I've been dying to see that exhibit! You actually have great taste.",
        "bad_reply": "Galleries always put me to sleep, sorry—not really my scene.",
    },
    "Hiking": {
        "title": "Swap Sunrise Trail Stories",
        "desc": "Share a favorite weekend mountain trail and ask if they like outdoor escapes.",
        "good_reply": "A sunrise hike sounds amazing! Count me in for the next trail!",
        "bad_reply": "Bugs and mud at 6 AM? Hard pass, I'm strictly an indoors person.",
    },
    "Music": {
        "title": "Trade Live Gig Playlists",
        "desc": "Ask about the best concert they've ever been to and swap indie playlist tracks.",
        "good_reply": "No way you listen to them too?! Best conversation I've had all week!",
        "bad_reply": "Honestly I just leave the radio off—I don't really follow music.",
    },
    "Reading": {
        "title": "Recommend a Favorite Novel",
        "desc": "Ask what book is on their nightstand and trade favorite plot twists over lattes.",
        "good_reply": "I literally have that exact book on my shelf! Let's swap favorites!",
        "bad_reply": "I barely read anything longer than a text message, haha.",
    },
    "Cooking": {
        "title": "Debate Midnight Recipes",
        "desc": "Talk about homemade pasta sauces and ask what signature dish they love making.",
        "good_reply": "You actually cook from scratch?! Okay, I'm officially impressed.",
        "bad_reply": "I burn toast... I survive 100% on takeout.",
    },
    "Fitness": {
        "title": "Share Morning Workout Goals",
        "desc": "Talk about training routines, half-marathons, and staying energized all week.",
        "good_reply": "Love that energy! We should totally go for a morning run sometime!",
        "bad_reply": "Please don't make me talk about cardio while I'm eating pastry.",
    },
    "Sports": {
        "title": "Talk Weekend Pickup Games",
        "desc": "Ask what sports they play for fun and share a story from a close match.",
        "good_reply": "Yes! I'm super competitive—we should play a match sometime!",
        "bad_reply": "I'm honestly the least athletic person in this whole café.",
    },
    "Watching Sports": {
        "title": "Debate Last Night's Playoffs",
        "desc": "Bring up the biggest upset of the season and ask which team they root for.",
        "good_reply": "Finally someone who actually watched that fourth-quarter comeback!",
        "bad_reply": "I genuinely have no idea what team that even is, sorry!",
    },
    "Foodie": {
        "title": "Swap Hidden-Gem Restaurants",
        "desc": "Trade secret late-night ramen spots and ask what cuisine they could eat forever.",
        "good_reply": "Ooh, I've been wanting to try that place! Take me there next!",
        "bad_reply": "I mostly just meal-prep plain chicken and rice, not really a foodie.",
    },
    "Museums": {
        "title": "Discuss Natural History Exhibits",
        "desc": "Talk about your favorite museum wing and ask what eras or collections fascinate them.",
        "good_reply": "I could spend a whole Sunday wandering museums—love that!",
        "bad_reply": "Walking around quiet halls for hours isn't really my vibe.",
    },
    "Clubbing": {
        "title": "Trade Late-Night DJ Spots",
        "desc": "Ask about their favorite dance floor downtown and swap stories from epic nights out.",
        "good_reply": "You know that rooftop DJ set?! Okay, we're definitely going out!",
        "bad_reply": "Loud clubs give me a headache—I'm in bed by 10 PM.",
    },
    "TV Shows": {
        "title": "Binge-Watch Series Recommendations",
        "desc": "Ask what show they're hooked on right now and debate the best season finales.",
        "good_reply": "Wait, don't spoil Episode 8! Let's watch the finale together!",
        "bad_reply": "I don't even own a TV—I barely ever watch shows.",
    },
    "Theater": {
        "title": "Chat About Live Stage Plays",
        "desc": "Mention a Broadway or indie theater show you loved and ask about their favorite performances.",
        "good_reply": "Live theater is pure magic! You actually get it!",
        "bad_reply": "Musicals and stage plays really aren't my thing, haha.",
    },
    "Movies": {
        "title": "Debate All-Time Favorite Films",
        "desc": "Ask for their top-3 comfort movies and trade hot takes on classic directors.",
        "good_reply": "That's literally my #1 movie of all time—instant chemistry!",
        "bad_reply": "I fall asleep twenty minutes into almost every movie.",
    },
    "Concerts": {
        "title": "Compare Front-Row Concert Stories",
        "desc": "Share your favorite live tour memory and ask who's on their concert bucket list.",
        "good_reply": "No way you saw them live?! I'm so jealous—let's go to the next show!",
        "bad_reply": "Crowded venues and ringing ears aren't really my idea of fun.",
    },
    "Shopping": {
        "title": "Talk Thrift Finds & Street Style",
        "desc": "Compliment their outfit and swap favorite vintage boutiques and style picks.",
        "good_reply": "You noticed! Let's hit the weekend vintage market together!",
        "bad_reply": "I buy five identical t-shirts online once a year—I hate shopping.",
    },
    "Yoga": {
        "title": "Chat About Mindfulness & Yoga",
        "desc": "Talk about morning stretching routines, breathing exercises, and unplugging from stress.",
        "good_reply": "Love how grounded you are! We should try a sunrise yoga class!",
        "bad_reply": "I can barely touch my knees, let alone do yoga poses.",
    },
}

INITIAL_CAST: List[Dict] = [
    # ---- Group A: 6 Guys ----
    {
        "id": "m1", "name": "Julian", "gender": "M", "role": "VIP Star",
        "sprite": "/static/sprites/man_star_0.png",
        "stats": {"appearance": 8.6, "gpa": 8.4, "job": 8.5},
        "job_title": "Tech Lead", "gpa_display": "3.85",
        "threshold": 7.4,
        "hobbies": ["Coffee", "Fitness", "Music"],
        "friends": ["m2", "w1"],
    },
    {
        "id": "m2", "name": "Leo", "gender": "M", "role": "Regular",
        "sprite": "/static/sprites/man_reg_1.png",
        "stats": {"appearance": 6.2, "gpa": 6.5, "job": 6.2},
        "job_title": "Junior Designer", "gpa_display": "3.30",
        "threshold": 6.2,
        "hobbies": ["Hiking", "Music", "Coffee"],
        "friends": ["m1", "m3"],
    },
    {
        "id": "m3", "name": "Max", "gender": "M", "role": "Regular",
        "sprite": "/static/sprites/man_reg_0.png",
        "stats": {"appearance": 5.6, "gpa": 7.0, "job": 5.7},
        "job_title": "QA Engineer", "gpa_display": "3.55",
        "threshold": 6.0,
        "hobbies": ["Gaming", "Reading", "Coffee"],
        "friends": ["m2", "m4"],
    },
    {
        "id": "m4", "name": "Sam", "gender": "M", "role": "Regular",
        "sprite": "/static/sprites/man_reg_2.png",
        "stats": {"appearance": 5.8, "gpa": 5.6, "job": 5.7},
        "job_title": "Indie Musician", "gpa_display": "3.10",
        "threshold": 5.8,
        "hobbies": ["Art", "Cooking", "Music"],
        "friends": ["m3", "m5"],
    },
    {
        "id": "m5", "name": "Owen", "gender": "M", "role": "Regular",
        "sprite": "/static/sprites/man_reg_3.png",
        "stats": {"appearance": 5.3, "gpa": 6.0, "job": 5.2},
        "job_title": "Grad Researcher", "gpa_display": "3.45",
        "threshold": 5.8,
        "hobbies": ["Hiking", "Cooking", "Fitness"],
        "friends": ["m4", "m6"],
    },
    {
        "id": "m6", "name": "Kai", "gender": "M", "role": "Regular",
        "sprite": "/static/sprites/man_reg_4.png",
        "stats": {"appearance": 5.1, "gpa": 5.5, "job": 5.0},
        "job_title": "Barista", "gpa_display": "3.05",
        "threshold": 5.5,
        "hobbies": ["Gaming", "Art", "Reading"],
        "friends": ["m5", "m2"],
    },
    # ---- Group B: 6 Girls ----
    {
        "id": "w1", "name": "Chloe", "gender": "F", "role": "VIP Star",
        "sprite": "/static/sprites/woman_star_0.png",
        "stats": {"appearance": 8.8, "gpa": 8.2, "job": 8.2},
        "job_title": "Brand Director", "gpa_display": "3.80",
        "threshold": 7.9,
        "hobbies": ["Fitness", "Coffee", "Art"],
        "friends": ["w2", "w3"],
    },
    {
        "id": "w2", "name": "Ava", "gender": "F", "role": "VIP Star",
        "sprite": "/static/sprites/woman_star_1.png",
        "stats": {"appearance": 8.4, "gpa": 7.8, "job": 8.1},
        "job_title": "Architect", "gpa_display": "3.70",
        "threshold": 7.7,
        "hobbies": ["Music", "Hiking", "Coffee"],
        "friends": ["w1", "w4"],
    },
    {
        "id": "w3", "name": "Maya", "gender": "F", "role": "Regular",
        "sprite": "/static/sprites/woman_reg_0.png",
        "stats": {"appearance": 7.2, "gpa": 7.4, "job": 7.0},
        "job_title": "UX Writer", "gpa_display": "3.60",
        "threshold": 7.4,
        "hobbies": ["Gaming", "Reading", "Coffee"],
        "friends": ["w1", "w5"],
    },
    {
        "id": "w4", "name": "Nora", "gender": "F", "role": "Regular",
        "sprite": "/static/sprites/woman_reg_1.png",
        "stats": {"appearance": 7.0, "gpa": 7.5, "job": 7.1},
        "job_title": "Art Curator", "gpa_display": "3.65",
        "threshold": 7.3,
        "hobbies": ["Art", "Cooking", "Music"],
        "friends": ["w2", "w6"],
    },
    {
        "id": "w5", "name": "Ruby", "gender": "F", "role": "Regular",
        "sprite": "/static/sprites/woman_reg_2.png",
        "stats": {"appearance": 6.9, "gpa": 7.1, "job": 6.8},
        "job_title": "Nutritionist", "gpa_display": "3.50",
        "threshold": 7.2,
        "hobbies": ["Hiking", "Cooking", "Fitness"],
        "friends": ["w3", "w6"],
    },
    {
        "id": "w6", "name": "Clara", "gender": "F", "role": "Regular",
        "sprite": "/static/sprites/woman_reg_3.png",
        "stats": {"appearance": 6.8, "gpa": 7.2, "job": 6.7},
        "job_title": "Game Illustrator", "gpa_display": "3.55",
        "threshold": 7.1,
        "hobbies": ["Gaming", "Art", "Reading"],
        "friends": ["w4", "w5"],
    },
]


def base_rating(char: Dict) -> float:
    st = char["stats"]
    return round((st["appearance"] + st["gpa"] + st["job"]) / 3.0, 2)


def live_rating(char: Dict) -> float:
    val = base_rating(char) + float(char.get("rating_delta", 0.0))
    return round(max(1.0, min(10.0, val)), 2)


def shared_hobbies(a: Dict, b: Dict) -> List[str]:
    s = set(a.get("hobbies", []))
    return [h for h in b.get("hobbies", []) if h in s]


def effective_standing(actor: Dict, target: Dict) -> float:
    """How attractive `actor` appears to `target`: live rating + hobby bonus + testimony/ripple modifier."""
    rating = live_rating(actor)
    hobby_bonus = 0.45 * len(shared_hobbies(actor, target))
    pair_mod = float(actor.get("pair_modifiers", {}).get(target["id"], 0.0))
    return round(max(1.0, min(11.5, rating + hobby_bonus + pair_mod)), 2)


MALE_NAMES = ["Julian", "Leo", "Max", "Sam", "Owen", "Kai", "Mateo", "Ethan", "Noah", "Liam", "Dante", "Caleb"]
FEMALE_NAMES = ["Chloe", "Ava", "Maya", "Nora", "Ruby", "Clara", "Zoe", "Sofia", "Elena", "Mila", "Hannah", "Iris"]
MALE_SPRITES = [
    "/static/sprites/man_star_0.png",
    "/static/sprites/man_reg_0.png", "/static/sprites/man_reg_1.png",
    "/static/sprites/man_reg_2.png", "/static/sprites/man_reg_3.png",
    "/static/sprites/man_reg_4.png",
]
FEMALE_SPRITES = [
    "/static/sprites/woman_star_0.png", "/static/sprites/woman_star_1.png",
    "/static/sprites/woman_reg_0.png", "/static/sprites/woman_reg_1.png",
    "/static/sprites/woman_reg_2.png", "/static/sprites/woman_reg_3.png",
]
JOBS_POOL = [
    "Tech Lead", "Junior Designer", "QA Engineer", "Indie Musician", "Grad Researcher", "Barista",
    "Brand Director", "Architect", "UX Writer", "Art Curator", "Nutritionist", "Game Illustrator",
    "Product Manager", "Film Editor", "Data Analyst", "Pastry Chef", "Photographer", "Med Resident",
]


def _make_stats(target_avg: float, rng: random.Random) -> Tuple[Dict[str, float], str]:
    a = round(max(3.5, min(9.8, target_avg + rng.uniform(-0.6, 0.6))), 1)
    g = round(max(3.5, min(9.8, target_avg + rng.uniform(-0.6, 0.6))), 1)
    j = round(max(3.5, min(9.8, 3 * target_avg - a - g)), 1)
    gpa_disp = f"{max(2.6, min(4.0, 2.2 + g * 0.2)):.2f}"
    return {"appearance": a, "gpa": g, "job": j}, gpa_disp


def _generate_cast(mode: str, rng: random.Random) -> Tuple[List[Dict], int, str]:
    """Generate a varied, guaranteed-broken but solvable 6v6 café cast for the chosen scenario."""
    if mode == "classic":
        return deepcopy(INITIAL_CAST), MAX_DAYS, "Hypergamy Classic"

    m_names = rng.sample(MALE_NAMES, 6)
    f_names = rng.sample(FEMALE_NAMES, 6)
    m_sprites = [MALE_SPRITES[0]] + rng.sample(MALE_SPRITES[1:], 5)
    f_sprites = [FEMALE_SPRITES[0], FEMALE_SPRITES[1]] + rng.sample(FEMALE_SPRITES[2:], 4)
    jobs = rng.sample(JOBS_POOL, 12)

    # Generate 6 hobby sets so every struggling person has at least one strong hobby synergy partner
    base_triplets = [rng.sample(ALL_HOBBIES, 3) for _ in range(6)]
    m_hobbies = [list(t) for t in base_triplets]
    f_hobbies = [list(t) for t in base_triplets]
    # Perturb 1 hobby on half the cast for variety while keeping 2-3 shared hobbies on natural pairs
    for idx in range(6):
        if rng.random() < 0.55:
            extras = [h for h in ALL_HOBBIES if h not in f_hobbies[idx]]
            f_hobbies[idx][rng.randrange(3)] = rng.choice(extras)
    rng.shuffle(f_hobbies)

    if mode == "reverse":
        # Girls are the struggling singles chasing picky high-standard guys
        m_avgs = [8.7, 8.2, 7.3, 7.1, 7.0, 6.9]
        m_thetas = [7.9, 7.6, 7.4, 7.3, 7.2, 7.1]
        f_avgs = [8.5, 6.2, 6.0, 5.7, 5.5, 5.2]
        f_thetas = [7.3, 6.2, 6.0, 5.8, 5.8, 5.5]
        max_days = 8
        label = "Reverse Hypergamy (Play the Girls)"
    elif mode == "chaos":
        # Both sides have high standards; only 1/6 matches at start -> 10 days!
        m_avgs = [8.8, 6.3, 6.0, 5.8, 5.5, 5.3]
        m_thetas = [7.6, 6.8, 6.7, 6.6, 6.5, 6.4]
        f_avgs = [8.7, 7.1, 6.9, 6.7, 6.6, 6.5]
        f_thetas = [8.0, 7.7, 7.6, 7.5, 7.4, 7.3]
        max_days = 10
        label = "High-Standards Chaos"
    else:
        # "random": Fresh randomized hypergamy distribution every single run!
        flip = rng.random() < 0.35  # 35% chance girls are the struggling side!
        hi_avgs = [round(rng.uniform(8.3, 9.0), 1), round(rng.uniform(7.9, 8.5), 1)] + [round(rng.uniform(6.8, 7.5), 1) for _ in range(4)]
        hi_thetas = [round(rng.uniform(7.7, 8.1), 1), round(rng.uniform(7.5, 7.9), 1)] + [round(rng.uniform(7.1, 7.5), 1) for _ in range(4)]
        lo_avgs = [round(rng.uniform(8.3, 8.9), 1), round(rng.uniform(6.0, 6.5), 1), round(rng.uniform(5.8, 6.2), 1), round(rng.uniform(5.4, 5.9), 1), round(rng.uniform(5.2, 5.7), 1), round(rng.uniform(5.0, 5.5), 1)]
        lo_thetas = [round(rng.uniform(7.1, 7.5), 1)] + [round(rng.uniform(5.5, 6.3), 1) for _ in range(5)]
        if flip:
            m_avgs, m_thetas, f_avgs, f_thetas = hi_avgs, hi_thetas, lo_avgs, lo_thetas
        else:
            m_avgs, m_thetas, f_avgs, f_thetas = lo_avgs, lo_thetas, hi_avgs, hi_thetas
        max_days = 8
        label = "Random Shuffle"

    # Shuffle order of rows so VIPs aren't always at the very top!
    m_order = list(range(6))
    f_order = list(range(6))
    rng.shuffle(m_order)
    rng.shuffle(f_order)

    chars: List[Dict] = []
    for slot, idx in enumerate(m_order):
        st, gpa_d = _make_stats(m_avgs[idx], rng)
        chars.append({
            "id": f"m{slot + 1}",
            "name": m_names[slot],
            "gender": "M",
            "role": "VIP Star" if m_avgs[idx] >= 8.0 else "Regular",
            "sprite": m_sprites[idx],
            "stats": st,
            "job_title": jobs[slot],
            "gpa_display": gpa_d,
            "threshold": m_thetas[idx],
            "hobbies": m_hobbies[slot],
            "friends": [],
        })
    for slot, idx in enumerate(f_order):
        st, gpa_d = _make_stats(f_avgs[idx], rng)
        chars.append({
            "id": f"w{slot + 1}",
            "name": f_names[slot],
            "gender": "F",
            "role": "VIP Star" if f_avgs[idx] >= 8.0 else "Regular",
            "sprite": f_sprites[idx],
            "stats": st,
            "job_title": jobs[6 + slot],
            "gpa_display": gpa_d,
            "threshold": f_thetas[idx],
            "hobbies": f_hobbies[slot],
            "friends": [],
        })

    # Assign random 2-friend social circles within each group
    m_ids = [f"m{i}" for i in range(1, 7)]
    w_ids = [f"w{i}" for i in range(1, 7)]
    for c in chars:
        pool = [cid for cid in (m_ids if c["gender"] == "M" else w_ids) if cid != c["id"]]
        c["friends"] = rng.sample(pool, 2)

    return chars, max_days, label


def _generate_cast_from_dataset(
    waves: Dict[int, List], mode: str, rng: random.Random, wave_num: Optional[int] = None
) -> Tuple[List[Dict], int, str, int]:
    """
    Build a 6v6 café cast directly from real Columbia University Speed Dating Dataset participants!
    Uses each participant's real CSV avg_attr, avg_intel, avg_fun, top_hobbies, career, field,
    iid, accept_rate, and pickiness to construct an authentic hypergamy graph.
    """
    valid_waves = [
        w for w, plist in waves.items()
        if sum(1 for c in plist if c.gender == "M") >= 6 and sum(1 for c in plist if c.gender == "F") >= 6
    ]
    if not valid_waves:
        chars, max_days, label = _generate_cast(mode, rng)
        return chars, max_days, label, 0

    chosen_wave = wave_num if (wave_num in valid_waves) else rng.choice(valid_waves)
    plist = waves[chosen_wave]
    pool_m = [c for c in plist if c.gender == "M"]
    pool_f = [c for c in plist if c.gender == "F"]

    # Sort by real popularity (avg rating + likes_received) so we pick a realistic mix of VIPs + regulars
    pool_m.sort(key=lambda c: (c.is_star, c.likes_received, (c.avg_attr + c.avg_intel + c.avg_fun) / 3.0), reverse=True)
    pool_f.sort(key=lambda c: (c.is_star, c.likes_received, (c.avg_attr + c.avg_intel + c.avg_fun) / 3.0), reverse=True)

    # Pick top 1-2 stars + 4-5 sampled regulars from this real Columbia wave, sorted highest -> lowest
    sel_m = [pool_m[0]] + rng.sample(pool_m[1:], 5)
    sel_f = pool_f[:2] + rng.sample(pool_f[2:], 4)
    sel_m.sort(key=lambda c: (c.avg_attr + c.avg_intel + c.avg_fun) / 3.0, reverse=True)
    sel_f.sort(key=lambda c: (c.avg_attr + c.avg_intel + c.avg_fun) / 3.0, reverse=True)

    m_sprites = [MALE_SPRITES[0]] + rng.sample(MALE_SPRITES[1:], 5)
    f_sprites = [FEMALE_SPRITES[0], FEMALE_SPRITES[1]] + rng.sample(FEMALE_SPRITES[2:], 4)

    def _to_cafe_char(c, cid: str, sprite: str, theta_shift: float) -> Dict:
        a = round(max(3.0, min(9.8, float(c.avg_attr))), 1)
        intel = round(max(3.0, min(9.8, float(c.avg_intel))), 1)
        fun = round(max(3.0, min(9.8, float(c.avg_fun))), 1)
        # Real selectivity θ derived from CSV pickiness (1.0-10.0 scale, normalized to 0-1)
        pickiness_norm = max(0.0, min(1.0, (float(c.pickiness) - 1.0) / 9.0))
        raw_theta = 6.2 + pickiness_norm * 1.6 + theta_shift
        theta = round(max(5.5, min(8.2, raw_theta)), 1)
        hobbies = [h for h in (c.top_hobbies or []) if h in HOBBY_PROMPTS][:3]
        if len(hobbies) < 2:
            extras = [h for h in ALL_HOBBIES if h not in hobbies]
            hobbies.extend(rng.sample(extras, 2 - len(hobbies)))
        gpa_disp = f"{max(2.6, min(4.0, 2.2 + intel * 0.19)):.2f}"
        return {
            "id": cid,
            "iid": int(c.iid),
            "wave": int(chosen_wave),
            "name": c.name,
            "gender": c.gender,
            "role": "VIP Star" if c.is_star else "Regular",
            "sprite": sprite,
            "stats": {"appearance": a, "gpa": intel, "job": fun},
            "job_title": c.career or "Grad Student",
            "field": c.field or "Liberal Arts",
            "gpa_display": gpa_disp,
            "threshold": theta,
            "hobbies": hobbies,
            "friends": [],
            "dataset_meta": {
                "wave": int(chosen_wave),
                "iid": int(c.iid),
                "age": int(c.age),
                "likes_received": int(c.likes_received),
                "dates_count": int(c.dates_count),
                "accept_rate_pct": int(round(float(c.accept_rate))),
                "pickiness_pct": int(round(pickiness_norm * 100)),
            },
        }

    # Mode-specific threshold pressure on top of real CSV pickiness
    if mode == "reverse":
        m_shift, f_shift, max_days = 0.55, -0.55, 8
        label = f"Reverse Hypergamy · Columbia Wave {chosen_wave}"
    elif mode == "chaos":
        m_shift, f_shift, max_days = 0.45, 0.55, 10
        label = f"High-Standards Chaos · Columbia Wave {chosen_wave}"
    else:
        # Classic Hypergamy: top 1-2 VIP guys attract most girls; regular guys fall below girls' high θ
        m_shift, f_shift, max_days = -0.65, 0.55, 8
        label = f"Hypergamy · Columbia Wave {chosen_wave} (CSV)"

    # Assign star sprites to highest-rated real participants
    m_ranked = sorted(range(6), key=lambda i: (sel_m[i].avg_attr + sel_m[i].avg_intel + sel_m[i].avg_fun), reverse=True)
    f_ranked = sorted(range(6), key=lambda i: (sel_f[i].avg_attr + sel_f[i].avg_intel + sel_f[i].avg_fun), reverse=True)
    m_sp_map = {m_ranked[idx]: m_sprites[idx] for idx in range(6)}
    f_sp_map = {f_ranked[idx]: f_sprites[idx] for idx in range(6)}

    chars: List[Dict] = []
    for i, c in enumerate(sel_m):
        ch = _to_cafe_char(c, f"m{i + 1}", m_sp_map[i], m_shift)
        # In default hypergamy mode, put the #1 VIP guy at the top (m1) connected to ALL 6 girls
        if mode == "random":
            if i == 0:
                ch["role"] = "VIP Star"
                ch["stats"]["appearance"] = max(ch["stats"]["appearance"], 8.7)
                ch["stats"]["gpa"] = max(ch["stats"]["gpa"], 8.5)
                ch["stats"]["job"] = max(ch["stats"]["job"], 8.6)
                ch["threshold"] = 5.5
            else:
                # Cap regular guys slightly below the girls' standards so hypergamy bottlenecks on m1
                for k in ("appearance", "gpa", "job"):
                    ch["stats"][k] = round(min(ch["stats"][k], 6.4), 1)
                ch["threshold"] = round(min(ch["threshold"], 6.2), 1)
        chars.append(ch)
    for i, c in enumerate(sel_f):
        ch = _to_cafe_char(c, f"w{i + 1}", f_sp_map[i], f_shift)
        if mode == "random":
            # Ensure girls have realistic hypergamous standards (7.2 - 7.9) and ratings >= 5.8
            for k in ("appearance", "gpa", "job"):
                ch["stats"][k] = round(max(ch["stats"][k], 6.0), 1)
            ch["threshold"] = round(max(7.2, min(7.9, ch["threshold"])), 1)
        chars.append(ch)

    m_ids = [f"m{i}" for i in range(1, 7)]
    w_ids = [f"w{i}" for i in range(1, 7)]
    for ch in chars:
        pool = [cid for cid in (m_ids if ch["gender"] == "M" else w_ids) if cid != ch["id"]]
        ch["friends"] = rng.sample(pool, 2)

    return chars, max_days, label, chosen_wave


def create_initial_state(mode: str = "random", waves: Optional[Dict[int, List]] = None, wave_num: Optional[int] = None) -> Dict:
    rng = random.Random()
    # Retry up to 14 times to guarantee a broken-but-playable start (1..4 couples, deficiency >= 2)
    best_chars, best_days, best_label, best_wave = None, MAX_DAYS, "Random Shuffle", 0
    for _ in range(14):
        if waves and mode != "classic":
            raw_chars, max_days, label, chosen_wave = _generate_cast_from_dataset(waves, mode, rng, wave_num=wave_num)
        else:
            raw_chars, max_days, label = _generate_cast(mode, rng)
            chosen_wave = 0
        chars = []
        for c in raw_chars:
            item = deepcopy(c)
            item["base_rating"] = base_rating(item)
            item["rating_delta"] = 0.0
            item["rating"] = item["base_rating"]
            item["testimonies"] = []
            item["pair_modifiers"] = {}
            item["dated_partners"] = []
            item["dates_completed"] = 0
            chars.append(item)
        an = evaluate_cafe_graph(chars)
        best_chars, best_days, best_label, best_wave = chars, max_days, label, chosen_wave
        if mode == "classic":
            break
        if mode == "random":
            # Guarantee textbook hypergamy: m1 at top connects to ALL 6 girls, FF=1/6, δ(G)=5
            m1_edges = sum(1 for e in an["edges"] if e["man_id"] == "m1")
            if m1_edges == 6 and an["ford_fulkerson"]["max_couples"] == 1 and an["hall"]["deficiency"] == 5:
                break
        elif 1 <= an["ford_fulkerson"]["max_couples"] <= 4 and an["hall"]["deficiency"] >= 2:
            break

    an = evaluate_cafe_graph(best_chars)
    matched = set(an["matched_ids"])
    target_gender = "F" if mode == "reverse" else "M"
    unmatched_side = [c for c in best_chars if c["id"] not in matched and c["gender"] == target_gender]
    unmatched = unmatched_side or [c for c in best_chars if c["id"] not in matched]
    if unmatched:
        # Start on the highest-rated struggling single so the first date gives immediate momentum!
        unmatched.sort(key=lambda c: c["rating"], reverse=True)
        start_char = unmatched[0]["id"]
    else:
        start_char = best_chars[0]["id"]

    state = {
        "mode": mode,
        "mode_label": best_label,
        "dataset_wave": best_wave,
        "day": 1,
        "max_days": best_days,
        "days_left": best_days,
        "status": "playing",  # "playing" | "won" | "lost"
        "active_char_id": start_char,
        "characters": best_chars,
        "log": [
            f"[{best_label}] Real Columbia Speed Dating cast loaded! You have {best_days} Cafe Days to fix Hall's Marriage Theorem ({an['ford_fulkerson']['max_couples']}/6 → 6/6 couples)."
            if best_wave
            else f"[{best_label}] You have {best_days} Cafe Days to fix Hall's Marriage Theorem ({an['ford_fulkerson']['max_couples']}/6 → 6/6 couples)."
        ],
    }
    state["analysis"] = an
    return state


def ford_fulkerson_matching(men: List[Dict], women: List[Dict], adj: List[List[bool]]) -> Tuple[int, List[Tuple[int, int]]]:
    """
    Exact Ford-Fulkerson (Edmonds-Karp BFS augmenting paths) on unit-capacity flow network:
      SOURCE (0) -> Men (1..n_m) -> Women (1+n_m..n_m+n_w) -> SINK (total-1)
    """
    n_m = len(men)
    n_w = len(women)
    src = 0
    sink = 1 + n_m + n_w
    total_nodes = sink + 1

    cap = [[0] * total_nodes for _ in range(total_nodes)]
    for i in range(n_m):
        cap[src][1 + i] = 1
    for j in range(n_w):
        cap[1 + n_m + j][sink] = 1
    for i in range(n_m):
        for j in range(n_w):
            if adj[i][j]:
                cap[1 + i][1 + n_m + j] = 1

    flow = 0
    while True:
        parent = [-1] * total_nodes
        parent[src] = src
        q = deque([src])
        while q and parent[sink] == -1:
            u = q.popleft()
            for v in range(total_nodes):
                if parent[v] == -1 and cap[u][v] > 0:
                    parent[v] = u
                    q.append(v)
        if parent[sink] == -1:
            break
        # Augment unit flow along shortest augmenting path
        v = sink
        while v != src:
            u = parent[v]
            cap[u][v] -= 1
            cap[v][u] += 1
            v = u
        flow += 1

    pairs: List[Tuple[int, int]] = []
    for i in range(n_m):
        for j in range(n_w):
            # Forward edge saturated => reverse residual capacity == 1
            if adj[i][j] and cap[1 + n_m + j][1 + i] == 1:
                pairs.append((i, j))
    return flow, pairs


def hungarian_max_weight_matching(adj: List[List[bool]], weights: List[List[float]]) -> Tuple[float, List[Tuple[int, int]]]:
    """
    Classic O(n^3) Hungarian (Kuhn-Munkres) Algorithm maximizing valid matching size first
    and total compatibility quality score second.
    """
    n = max(len(adj), len(adj[0]) if adj else 0)
    if n == 0:
        return 0.0, []

    # Maximize valid matches (big M = 10000) + compatibility quality (scaled x100)
    BIG_M = 10000.0
    max_val = BIG_M + 2500.0
    cost = [[max_val] * (n + 1) for _ in range(n + 1)]
    for i in range(len(adj)):
        for j in range(len(adj[0])):
            if adj[i][j]:
                profit = BIG_M + weights[i][j] * 100.0
                cost[i + 1][j + 1] = max_val - profit

    u = [0.0] * (n + 1)
    v = [0.0] * (n + 1)
    p = [0] * (n + 1)
    way = [0] * (n + 1)

    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [float("inf")] * (n + 1)
        used = [False] * (n + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = float("inf")
            j1 = 0
            for j in range(1, n + 1):
                if not used[j]:
                    cur = cost[i0][j] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j
            for j in range(n + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break

    pairs: List[Tuple[int, int]] = []
    total_quality = 0.0
    for j in range(1, n + 1):
        i = p[j]
        if 1 <= i <= len(adj) and 1 <= j <= len(adj[0]) and adj[i - 1][j - 1]:
            pairs.append((i - 1, j - 1))
            total_quality += weights[i - 1][j - 1]
    pairs.sort()
    return round(total_quality, 1), pairs


def compute_hall_deficiency(men: List[Dict], women: List[Dict], adj: List[List[bool]]) -> Dict:
    """
    Exact Hall's Marriage Theorem check and Loneliness Deficit:
      δ(G) = max_{S ⊆ A} (|S| - |N(S)|)
    Also inspects women-side congestion for clear diagnostic messaging.
    """
    n_m = len(men)
    n_w = len(women)
    best_def = 0
    best_men_idx: List[int] = []
    best_women_idx: List[int] = []

    for mask in range(1, 1 << n_m):
        sub = [i for i in range(n_m) if mask & (1 << i)]
        neigh: Set[int] = set()
        for i in sub:
            for j in range(n_w):
                if adj[i][j]:
                    neigh.add(j)
        deficit = len(sub) - len(neigh)
        if deficit > best_def or (deficit == best_def and deficit > 0 and len(sub) < len(best_men_idx)):
            best_def = deficit
            best_men_idx = sub
            best_women_idx = sorted(neigh)

    violated = best_def > 0
    if violated:
        # Check if there is a classic non-zero-degree crowding witness (competing for few partners)
        crowded_w = [w["name"] for idx, w in enumerate(women) if idx in best_women_idx]
        if crowded_w:
            summary = f"Violated: {len(best_men_idx)} guys can only reach {len(crowded_w)} partner(s) ({', '.join(crowded_w)})!"
        else:
            summary = f"Violated: {len(best_men_idx)} guys currently fall below everyone's standard (0 valid edges)!"
    else:
        summary = "Hall's Condition Satisfied! Attraction is balanced enough for a full 6/6 matching."

    return {
        "violated": violated,
        "deficiency": best_def,
        "witness_men": [men[i]["id"] for i in best_men_idx],
        "witness_women": [women[j]["id"] for j in best_women_idx],
        "summary": summary,
    }


def evaluate_cafe_graph(characters: List[Dict]) -> Dict:
    """Run all 4 Graph Theory analyses (Bipartite Edges, Hall δ(G), Ford-Fulkerson, Hungarian)."""
    for c in characters:
        c["rating"] = live_rating(c)

    men = [c for c in characters if c["gender"] == "M"]
    women = [c for c in characters if c["gender"] == "F"]
    n_m, n_w = len(men), len(women)

    adj = [[False] * n_w for _ in range(n_m)]
    weights = [[0.0] * n_w for _ in range(n_m)]
    edges: List[Dict] = []

    for i, m in enumerate(men):
        for j, w in enumerate(women):
            m_to_w = effective_standing(m, w)
            w_to_m = effective_standing(w, m)
            hobbies = shared_hobbies(m, w)
            valid = (m_to_w >= float(w["threshold"])) and (w_to_m >= float(m["threshold"]))
            quality = round((m_to_w + w_to_m) / 2.0 + 0.6 * len(hobbies), 2)
            adj[i][j] = valid
            weights[i][j] = quality if valid else 0.0
            if valid:
                edges.append({
                    "man_id": m["id"],
                    "woman_id": w["id"],
                    "quality": quality,
                    "shared_hobbies": hobbies,
                    "m_eff": m_to_w,
                    "w_eff": w_to_m,
                })

    ff_count, ff_pairs_idx = ford_fulkerson_matching(men, women, adj)
    h_score, h_pairs_idx = hungarian_max_weight_matching(adj, weights)
    hall = compute_hall_deficiency(men, women, adj)

    ff_pairs = [{"man_id": men[i]["id"], "woman_id": women[j]["id"], "quality": weights[i][j]} for i, j in ff_pairs_idx]
    h_pairs = [{"man_id": men[i]["id"], "woman_id": women[j]["id"], "quality": weights[i][j]} for i, j in h_pairs_idx]

    matched_ids = set()
    for p in h_pairs:
        matched_ids.add(p["man_id"])
        matched_ids.add(p["woman_id"])

    return {
        "edges": edges,
        "ford_fulkerson": {
            "max_couples": ff_count,
            "total_possible": min(n_m, n_w),
            "pairs": ff_pairs,
        },
        "hungarian": {
            "couples": len(h_pairs),
            "quality_score": h_score,
            "pairs": h_pairs,
        },
        "hall": hall,
        "matched_ids": sorted(matched_ids),
    }


def get_date_choices(actor: Dict, partner: Dict) -> List[Dict]:
    """
    Generate 4 spoiler-free café date conversation cards in a deterministic shuffled order:
      - hobby_match: matches one of partner's actual hobbies (best reward, big boost if shared!)
      - safe_smalltalk: polite generic café chat (small safe boost, slow against the day clock)
      - hobby_miss: brings up a hobby the partner does NOT have (awkward penalty + negative ripple!)
      - bold_flex: cocky / distracted flex trap (heavy penalty + strong negative friend ripple!)
    """
    partner_hobbies = list(partner.get("hobbies", []))
    overlap = shared_hobbies(actor, partner)

    # Pick a hobby the partner DOES love (prefer shared hobby for max chemistry)
    good_hobby = overlap[0] if overlap else (partner_hobbies[0] if partner_hobbies else "Coffee")
    good_p = HOBBY_PROMPTS[good_hobby]

    # Pick a hobby the partner does NOT have (deterministic based on ids)
    missing_hobbies = [h for h in ALL_HOBBIES if h not in partner_hobbies]
    seed = sum(ord(ch) for ch in f"{actor['id']}:{partner['id']}")
    bad_hobby = missing_hobbies[seed % len(missing_hobbies)] if missing_hobbies else "Fitness"
    bad_p = HOBBY_PROMPTS[bad_hobby]

    choices = [
        {
            "id": "hobby_match",
            "title": good_p["title"],
            "desc": good_p["desc"],
            "sentiment": "positive",
            "rating_delta": 1.0 if overlap else 0.75,
            "pair_delta": 0.6 if overlap else 0.35,
            "friend_ripple": 0.35,
            "testimony": f"Loved talking {good_hobby} with {actor['name']} — super genuine!",
            "reply": good_p["good_reply"],
        },
        {
            "id": "safe_smalltalk",
            "title": "Keep It Polite & Split a Pastry",
            "desc": "Stick to safe café small talk about the weather, pastries, and the cozy playlist.",
            "sentiment": "neutral",
            "rating_delta": 0.35,
            "pair_delta": 0.15,
            "friend_ripple": 0.1,
            "testimony": f"{actor['name']} was polite and easygoing, if a little quiet.",
            "reply": "That was nice and chill! Thanks for the coffee.",
        },
        {
            "id": "hobby_miss",
            "title": bad_p["title"],
            "desc": bad_p["desc"],
            "sentiment": "negative",
            "rating_delta": -0.45,
            "pair_delta": -0.6,
            "friend_ripple": -0.35,
            "testimony": f"{actor['name']} kept going on about {bad_hobby}—total mismatch.",
            "reply": bad_p["bad_reply"],
        },
        {
            "id": "bold_flex",
            "title": "Impress With Status & Take a Call",
            "desc": "Name-drop big projects and answer a work notification mid-chat to look busy and ambitious.",
            "sentiment": "negative",
            "rating_delta": -0.8,
            "pair_delta": -0.95,
            "friend_ripple": -0.6,
            "testimony": f"{actor['name']} tried to flex and checked their phone mid-date.",
            "reply": "Are you seriously taking a call right now? My friends are gonna hear about this.",
        },
    ]

    # Deterministic shuffle so the right answer isn't always in slot #1
    order = []
    pool = list(choices)
    s = seed
    while pool:
        idx = s % len(pool)
        order.append(pool.pop(idx))
        s = (s * 7 + 13) % 997
    return order


def apply_date_choice(state: Dict, actor_id: str, partner_id: str, choice_id: str) -> Dict:
    """Apply a café date action, enforce 1-date-per-pair & day budget, propagate friend ripples, and re-solve graph."""
    if state.get("status", "playing") != "playing":
        raise ValueError("Cafe session has already ended. Click Reset Cafe to play again.")

    chars = state["characters"]
    by_id = {c["id"]: c for c in chars}
    actor = by_id[actor_id]
    partner = by_id[partner_id]

    dated = actor.setdefault("dated_partners", [])
    if partner_id in dated:
        raise ValueError(f"{actor['name']} already went on a date with {partner['name']}! Pick another partner or switch characters.")

    choices = {c["id"]: c for c in get_date_choices(actor, partner)}
    ch = choices[choice_id]

    old_rating = live_rating(actor)
    actor["rating_delta"] = round(float(actor.get("rating_delta", 0.0)) + ch["rating_delta"], 2)
    actor["rating"] = live_rating(actor)
    actor["dates_completed"] = int(actor.get("dates_completed", 0)) + 1
    dated.append(partner_id)

    # Direct chemistry modifier with this partner
    mods = actor.setdefault("pair_modifiers", {})
    mods[partner_id] = round(float(mods.get(partner_id, 0.0)) + ch["pair_delta"], 2)

    # Testimony Ripple Effect across partner's social circle (friends)
    rippled_friends: List[str] = []
    for fid in partner.get("friends", []):
        if fid in by_id and fid != actor_id:
            mods[fid] = round(float(mods.get(fid, 0.0)) + ch["friend_ripple"], 2)
            rippled_friends.append(by_id[fid]["name"])

    actor.setdefault("testimonies", []).insert(0, {
        "by": partner["name"],
        "text": ch["testimony"],
        "sentiment": ch["sentiment"],
        "delta": ch["rating_delta"],
        "rippled_to": rippled_friends,
    })

    state["day"] = int(state.get("day", 1)) + 1
    max_days = int(state.get("max_days", MAX_DAYS))
    days_used = state["day"] - 1
    state["days_left"] = max(0, max_days - days_used)
    state["analysis"] = evaluate_cafe_graph(chars)

    ff = state["analysis"]["ford_fulkerson"]
    hall = state["analysis"]["hall"]
    if ff["max_couples"] == ff["total_possible"] and hall["deficiency"] == 0:
        state["status"] = "won"
    elif state["days_left"] <= 0:
        state["status"] = "lost"
    else:
        state["status"] = "playing"

    # Check if active character just crossed café standard (>= 7.0) or joined the optimal matching!
    reached_standard = actor["rating"] >= CAFE_STANDARD_GOAL or actor["id"] in state["analysis"]["matched_ids"]

    ripple_note = ""
    if rippled_friends:
        sign = "+" if ch["friend_ripple"] > 0 else ""
        ripple_note = f" Word-of-mouth rippled ({sign}{ch['friend_ripple']}) to {', '.join(rippled_friends)}."

    summary = (
        f"Day {days_used}: {actor['name']} dated {partner['name']} ({ch['title']}) -> "
        f"Rating {old_rating:.1f} → {actor['rating']:.1f}.{ripple_note}"
    )
    state.setdefault("log", []).insert(0, summary)
    state["log"] = state["log"][:12]

    return {
        "state": state,
        "outcome": {
            "choice": ch,
            "old_rating": old_rating,
            "new_rating": actor["rating"],
            "rippled_friends": rippled_friends,
            "reached_standard": reached_standard,
            "summary": summary,
        },
    }


if __name__ == "__main__":
    st = create_initial_state()
    an = st["analysis"]
    print("Initial Edges:", len(an["edges"]))
    print("Ford-Fulkerson:", an["ford_fulkerson"]["max_couples"], "/", an["ford_fulkerson"]["total_possible"])
    print("Hungarian:", an["hungarian"]["couples"], "couples, quality =", an["hungarian"]["quality_score"])
    print("Hall:", an["hall"])
