# Informatics ITS Graph Theory IUP

## Group 1 Final Project

## Blame Graph Theory: Why Hypergamy Breaks Hall's Marriage Theorem

<div align=center>

|    NRP     |           Name              |
| :--------: |       :------------:        |
| 5025251012 | Khumaidy Syafiq El Maududy  |
| 5025251015 | Renato Kiran Arisandi       |
| 5025251016 | Keven John Gondowardojo     |
| 5025251010 | Agile Octa Agrakha Handrian |

</div>

---

### Problem Statement

In modern dating pools—especially under **hypergamy** (where participants set high minimum partner standards $\theta$)—attraction concentrates heavily onto the same 1–2 top-rated individuals. Even when the number of men and women is equal ($|A| = |B| = 6$), a **perfect 1-to-1 matching becomes mathematically impossible** because one popular person can only match with one partner, leaving everyone else competing for the same vertex and guaranteed to remain single.

This project models that phenomenon as an interactive offline dating game—**Cafe Matchmaker**—backed by a live Graph Theory engine:
- **Start State (Broken Graph):** High standards break **Hall's Marriage Theorem** ($|N(S)| < |S|$), producing a high **Loneliness Deficit** $\delta(G) = 5$ and only `1 / 6` possible couples.
- **Player Objective:** Within a limited budget of **Cafe Days** (`8` days in default Hypergamy mode), switch between struggling singles, read each partner's hobbies to choose the right date conversation, improve ratings and word-of-mouth reputations across friend circles, and spread compatibility evenly across the café until **`6 / 6` couples** are matched and **`δ(G) = 0`**.

---

### Data Explanation

All character profiles are populated from the **Columbia University Speed Dating Dataset** (`data/Speed_Dating_Data.csv`, **551 real participants across 21 waves**), parsed by `engine/characters.py` and loaded into `engine/cafe_engine.py`:

| Game Attribute | CSV Source Column(s) | Description |
|---|---|---|
| Identity & Grouping | `wave`, `iid`, `gender`, `age`, `field`, `career` | Real speed-dating session (Waves 1–21), participant ID, age, academic major, and career. |
| **Attr** (`1–10`) | Average of `attr_o` | Mean attractiveness score received across all speed-dating partners. |
| **Intel** (`1–10`) | Average of `intel_o` | Mean intelligence score received across all partners. |
| **Fun** (`1–10`) | Average of `fun_o` | Mean fun/charm score received across all partners. |
| **Base Rating** | `(Attr + Intel + Fun) / 3` | Starting 1–10 rating (dataset mean `6.68`, min `4.23`, max `8.43`; mean `attr_o = 6.20`). |
| **Hobbies** | Top 2–3 of 17 interest columns | Highest-rated interests from `sports`, `tvsports`, `exercise`, `dining`, `museums`, `art`, `hiking`, `gaming`, `clubbing`, `reading`, `tv`, `theater`, `movies`, `concerts`, `music`, `shopping`, `yoga`. |
| **Popularity (VIP)** | `dec_o` → `likes_received` | Participants receiving the most "Yes" votes become the top **VIP Stars**. |
| **Minimum Standard ($\theta$)** | `dec` → `accept_rate` & `pickiness` | Real-life selectivity (`pickiness = 1 - accept_rate`) mapped onto the `1–10` scale. |

*(Because the Columbia dataset is anonymized, first names, 2D comic sprites, and 2-friend social circles are assigned by the game engine.)*

#### Rating & Threshold Formulas
1. **Base Rating:**
   $$\text{Base Rating} = \frac{\text{Attr} + \text{Intel} + \text{Fun}}{3}$$
2. **Live Rating & Effective Standing:**
   $$\text{Live Rating}(A) = \text{clamp}_{1.0, 10.0}(\text{Base Rating}(A) + \text{Date Deltas})$$
   $$\text{Effective Standing}(A \to B) = \text{Live Rating}(A) + 0.45 \times (\text{Shared Hobbies}) + \text{Testimony / Friend Ripple}$$
3. **Minimum Standard ($\theta$):**
   $$\text{Pickiness} = 1 - \frac{\text{Yes Votes Given}}{\text{Total Dates}}, \qquad \theta = 6.2 + (\text{Pickiness} \times 1.6) + \text{Mode Shift}$$
   - `6.2` is the baseline floor aligned with the dataset's actual `attr_o` mean (`6.20` across 551 participants).
   - **Mode Shift** controls the scenario difficulty:
     - **Hypergamy (default):** Girls `+0.55` (clamped `7.2–7.9`), regular guys `-0.65` (capped `≤ 6.2`), top VIP `m1` fixed at `5.5` so `m1` connects to all 6 girls at Day 1 (`1 / 6` couples, `δ(G) = 5`).
     - **Reverse Hypergamy:** Guys `+0.55`, Girls `-0.55` (play as the struggling girls).
     - **High-Standards Chaos:** Guys `+0.45`, Girls `+0.55` (`10`-day budget).

---

### How the Graph is Implemented

The café is modeled as an undirected **weighted bipartite graph** $G = (A \cup B, E)$ in `engine/cafe_engine.py`, where Group $A$ consists of 6 Guys (`m1..m6`, sorted highest → lowest rating) and Group $B$ consists of 6 Girls (`w1..w6`, sorted highest → lowest rating).

#### 1. Edge Construction (Mutual Threshold Condition)
An edge $(i, j) \in E$ exists between Guy $i \in A$ and Girl $j \in B$ if and only if **both** sides satisfy each other's minimum standard:
$$\text{Effective Standing}(i \to j) \ge \theta_j \quad \land \quad \text{Effective Standing}(j \to i) \ge \theta_i$$

Each valid edge carries a compatibility weight:
$$w(i, j) = \frac{\text{Effective Standing}(i \to j) + \text{Effective Standing}(j \to i)}{2} + 0.6 \times (\text{Shared Hobbies})$$

#### 2. Hall's Marriage Theorem & Loneliness Deficit (`compute_hall_deficiency`)
Evaluates every non-empty subset $S \subseteq A$ (exact bitmask search over $2^6 - 1 = 63$ subsets) to compute:
$$\delta(G) = \max_{S \subseteq A} \big(|S| - |N(S)|\big)$$
- If $\delta(G) > 0$, Hall's Condition is **violated**, at least $\delta(G)$ people are mathematically guaranteed to stay single, and the witness bottleneck set $S^*$ is highlighted in red on the live SVG Match Map.
- If $\delta(G) = 0$, Hall's Condition is **satisfied** and a full `6 / 6` perfect matching exists.

#### 3. Ford–Fulkerson Max-Flow (`ford_fulkerson_matching`, Edmonds–Karp BFS)
Finds the **maximum number of couples** (`0/6` → `6/6`):
- Constructs a directed unit-capacity flow network: `SOURCE → Group A (cap 1) → Group B (cap 1 for valid edges) → SINK (cap 1)`.
- Repeatedly runs BFS to find shortest augmenting paths and updates residual capacities until no augmenting path remains.
- By König's / Hall's Theorem, $\text{max\_flow} = |A| - \delta(G)$.

#### 4. Hungarian Algorithm (`hungarian_max_weight_matching`, Kuhn–Munkres $O(n^3)$)
Finds the **highest-quality set of 1-to-1 couples** across the entire café:
- Builds an $n \times n$ profit/cost matrix where valid edges receive `BIG_M + w(i, j) * 100` (guaranteeing maximum matching cardinality first, then maximum total compatibility score).
- Solves the optimal assignment using dual potentials $(u, v)$ and powers the **Hungarian score** plus the toggleable **Ford–Fulkerson ↔ Hungarian** edge overlay in `static/cafe_game.html`.

#### 5. Testimony Ripple Effect
Each date updates the active character's `rating_delta`, direct `pair_modifiers[partner_id]`, and propagates word-of-mouth `friend_ripple` (`+0.35` on a hobby-matched date, `-0.35` to `-0.60` on a mismatched or cocky date) to every character in `partner.friends`, immediately re-evaluating all three graph algorithms.

---

### How to Install / Run

No external `pip` or `npm` packages are required—the entire project runs offline using **Python 3** standard library only (`http.server`, `csv`, `json`, `collections`).

#### 1. Clone the repository
```bash
git clone https://github.com/khumaidysyafiq/FinalProject-GraphTheory.git
cd FinalProject-GraphTheory
```

#### 2. Start the local server
```bash
python app.py
```

#### 3. Play in your browser
Open **http://127.0.0.1:8000/**

| Route | Description |
|---|---|
| `/` | **Cafe Matchmaker** — split-screen café dating game & live Match Map dashboard |
| `/roster` | **Columbia Speed Dating Roster** — inspect all 21 waves and participant stats |
| `/animations` | **Animation Preview** — walk/sit sprite studio |

#### Quick Engine Verification (CLI)
```bash
python -m engine.cafe_engine
```

---

### Sample Cases

#### Case 1 — Day 1 Hypergamy Bottleneck (Hall's Condition Violated)
- **Setup (Columbia Wave 13):** Top VIP Guy `Max` (`m1`, rating `8.6`, `θ = 5.5`) connects to all 6 girls (`Luna`, `Ruby`, `Noa`, `Ava`, `Chloe`, `Iris` with `θ = 7.6–7.9`). Regular guys `m2..m6` (`Sam 6.4`, `Ethan 6.2`, `Liam 6.3`, `Leo 6.0`, `Kai 5.7`) fall below all 6 girls' thresholds.
- **Graph Output:**
  - Valid edges: `6` (all radiating from `m1`)
  - **Ford–Fulkerson:** `1 / 6 couples`
  - **Hall's Check:** Violated (`S* = {m2, m3, m4, m5, m6}`, `|S*| = 5`, `|N(S*)| = 0`)
  - **Loneliness Deficit:** `δ(G) = 5` (5 people guaranteed single)

#### Case 2 — Positive Hobby-Matched Date + Friend Ripple
- **Action:** Player switches to `Leo` (`6.3`, hobbies: `Hiking, Music, Coffee`) and invites `Ava` (`8.1`, `θ = 7.7`, hobbies: `Music, Hiking, Coffee`, friends: `Chloe, Nora`). Reading Ava's hobbies, the player picks **"Trade Live Gig Playlists"** (`hobby_match`).
- **Calculation:**
  - `Leo` rating: `6.3 → 7.3` (`+1.0`), direct chemistry `+0.6`, positive ripple `+0.35` to `Chloe` and `Nora`.
  - Effective standing toward `Ava`: `7.3 + 0.45 × 3 + 0.6 = 9.25 ≥ 7.7` → new valid edges appear!
- **Graph Output:**
  - **Ford–Fulkerson:** rises from `2 / 6` → `3 / 6 couples`
  - **Loneliness Deficit:** drops from `δ(G) = 4` → `δ(G) = 3`
  - **Hungarian Score:** rises from `20.4 pts` → `31.4 pts`

#### Case 3 — Negative Date & Testimony Ripple Effect
- **Action:** Player controls `Kai` (`5.2`) dating `Clara` (`6.9`, `θ = 7.1`, friends: `Nora, Ruby`) and picks **"Impress With Status & Take a Call"** (`bold_flex` trap).
- **Calculation:**
  - `Kai` rating drops `5.2 → 4.4` (`-0.8`), direct chemistry `-0.95`, and negative word-of-mouth ripples `-0.60` to `Nora` and `Ruby`.
  - `Kai` receives a negative testimony in his profile, making it harder to clear `Nora` and `Ruby`'s thresholds on future turns.

#### Case 4 — Full Balanced Café (Victory: Hall's Condition Satisfied)
- **Action:** Over 4–6 smart hobby-matched dates, the player switches through each unmatched single (`Leo`, `Sam`, `Owen`, `Kai`) as soon as they join the matching, avoiding duplicate dates (`1 date per pair`) and staying within the `8`-day budget.
- **Graph Output:**
  - **Ford–Fulkerson:** `6 / 6 couples`
  - **Hungarian Algorithm:** `6 couples` (e.g., `63.1 pts` optimal compatibility score)
  - **Hall's Check:** Satisfied (`|N(S)| ≥ |S|` for all $S \subseteq A$)
  - **Loneliness Deficit:** `δ(G) = 0` (0 people guaranteed single)
