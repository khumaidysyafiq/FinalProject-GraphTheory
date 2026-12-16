# Informatics ITS Graph Theory IUP

## Group 1 Final Project

## Blame Graph Theory: Why Hypergamy Breaks Hall's Marriage Theorem

<div align="center">

| NRP | Name |
| :---: | :---: |
| 5025251012 | Khumaidy Syafiq El Maududy |
| 5025251015 | Renato Kiran Arisandi |
| 5025251016 | Keven John Gondowardojo |
| 5025251010 | Agile Octa Agrakha Handrian |

</div>

---

### Problem Statement

In dating pools with high standards (hypergamy), most people end up interested in the same 1 or 2 top-rated individuals. Even when there are 6 guys and 6 girls, a full 1-to-1 matching becomes impossible because one popular person can only date one partner. Everyone else competes for the same person and gets stuck single.

We built **Cafe Matchmaker**, an offline dating game that turns this graph theory problem into something you can actually play and fix:

- **Starting state:** High standards break **Hall's Marriage Theorem** ($|N(S)| < |S|$). Only `1 / 6` couples can be formed, leaving a **Loneliness Deficit** of $\delta(G) = 5$.
- **Goal:** You have `8` Cafe Days (in default Hypergamy mode) to switch between unmatched singles, take them on dates, read their partner's hobbies to pick the right conversation topic, and build up their ratings and reputation with friends. Once attraction spreads out across the cafe, you reach `6 / 6` couples and `δ(G) = 0`.

---

### Data Explanation

Every character in the game comes from a real participant in the **Columbia University Speed Dating Dataset** (`data/Speed_Dating_Data.csv`, 551 participants across 21 waves). The CSV is parsed in `engine/characters.py` and loaded into `engine/cafe_engine.py`.

| Attribute in Game | Source in CSV | What It Means |
| --- | --- | --- |
| Identity | `wave`, `iid`, `gender`, `age`, `field`, `career` | Real session wave (1 to 21), participant ID, age, major, and career. |
| **Attr** (`1-10`) | Average of `attr_o` | Average attractiveness score received from all speed-dating partners. |
| **Intel** (`1-10`) | Average of `intel_o` | Average intelligence score received from all partners. |
| **Fun** (`1-10`) | Average of `fun_o` | Average fun score received from all partners. |
| **Base Rating** | `(Attr + Intel + Fun) / 3` | Starting 1 to 10 score (dataset average is `6.68`, range `4.23` to `8.43`). |
| **Hobbies** | Top 2-3 of 17 interest columns | Highest-rated interests from `sports`, `tvsports`, `exercise`, `dining`, `museums`, `art`, `hiking`, `gaming`, `clubbing`, `reading`, `tv`, `theater`, `movies`, `concerts`, `music`, `shopping`, and `yoga`. |
| **VIP Status** | `dec_o` (`likes_received`) | Participants who received the most "Yes" votes become the top VIPs. |
| **Minimum Standard (θ)** | `dec` (`accept_rate`, `pickiness`) | How picky they were in real life (`pickiness = 1 - accept_rate`), scaled to `1-10`. |

Because the Columbia dataset is anonymous, first names, 2D character sprites, and 2-friend cafe circles are assigned by the game.

#### How Ratings and Standards Are Calculated

**1. Starting Base Rating**

Each participant's base rating is the average of the Attractiveness, Intelligence, and Fun scores their real partners gave them:

```math
\text{Base Rating} = \frac{\text{Attr} + \text{Intel} + \text{Fun}}{3}
```

For example, Wave 14 participant `IID #368` has `Attr = 6.4`, `Intel = 7.5`, and `Fun = 7.5`, which gives a base rating of `7.13`.

**2. Live Rating and Effective Standing**

Going on dates changes a character's live rating (clamped between `1.0` and `10.0`). When checking if Guy $A$ is good enough for Girl $B$, we also add shared hobbies (`+0.45` each) and any testimony or friend ripple modifiers:

```math
\text{Effective Standing}(A \to B) = \text{Live Rating}(A) + 0.45 \times (\text{Shared Hobbies}) + \text{Testimony / Friend Ripple}
```

**3. Minimum Standard (θ)**

In the CSV, participants voted Yes (`dec = 1`) or No (`dec = 0`) on their dates. We turn their real pickiness into a minimum rating standard $\theta$:

```math
\text{Pickiness} = 1 - \frac{\text{Yes Votes Given}}{\text{Total Dates}}, \qquad \theta = 6.2 + (\text{Pickiness} \times 1.6) + \text{Mode Shift}
```

- We start from `6.2` because the dataset's actual average attractiveness (`attr_o`) across all 551 people is `6.20`.
- **Mode Shift** adjusts the starting scenario:
  - **Hypergamy (default):** Girls get `+0.55` (clamped to `7.2-7.9`), regular guys get `-0.65` (capped at `6.2`), and the top VIP guy `m1` has `θ = 5.5` so he connects to all 6 girls on Day 1 (`1 / 6` couples, `δ(G) = 5`).
  - **Reverse Hypergamy:** Guys get `+0.55` and girls get `-0.55`, so you play as the struggling girls instead.
  - **High-Standards Chaos:** Guys get `+0.45` and girls get `+0.55` with a `10`-day budget.

---

### How the Graph is Implemented

The cafe is represented as a **weighted bipartite graph** $G = (A \cup B, E)$ in `engine/cafe_engine.py`, with 6 Guys on the left (Group $A$, sorted highest to lowest) and 6 Girls on the right (Group $B$, sorted highest to lowest).

#### 1. How a Match Is Determined (2-Step Pipeline)

**Step 1: Can they match at all? (Draws a gray line)**

A valid edge between Guy $i$ and Girl $j$ exists if and only if **both** pass each other's minimum standard ($\theta$):

```math
\text{Effective Standing}(i \to j) \ge \theta_j \quad \text{and} \quad \text{Effective Standing}(j \to i) \ge \theta_i
```

If either side falls short, no edge is drawn and they cannot be paired.

**Step 2: Who actually gets paired? (Turns gray lines into green couples)**

Because each person can only date 1 partner at a time, the algorithms choose 1-to-1 couples from the valid gray lines:

- **Ford-Fulkerson** picks the maximum number of couples (`X / 6`).
- **Hungarian Algorithm** picks the maximum number of couples that also achieves the highest total compatibility weight $w(i, j)$.

Each valid edge is scored by:

```math
w(i, j) = \frac{\text{Effective Standing}(i \to j) + \text{Effective Standing}(j \to i)}{2} + 0.6 \times (\text{Shared Hobbies})
```

**What $w(i, j)$ is used for:** $w(i, j)$ is the compatibility score (edge weight) of a valid couple. It is **not** used to decide whether a gray line exists (that is decided first by $\theta$). It is only used by the **Hungarian Algorithm** to rank valid couples and pick the 1-to-1 pairing with the highest total score across the whole cafe (shown as the **Hungarian score** on the right sidebar).

#### 2. Hall's Marriage Theorem and Loneliness Deficit (`compute_hall_deficiency`)

This checks **why** everyone cannot be matched yet. The engine tests all non-empty subsets $S \subseteq A$ ($2^6 - 1 = 63$ subsets) to find the exact deficiency:

```math
\delta(G) = \max_{S \subseteq A} \big(|S| - |N(S)|\big)
```

- If $\delta(G) > 0$, Hall's Condition is violated and at least $\delta(G)$ people are guaranteed to stay single. Those bottleneck nodes are highlighted in red on the Match map.
- If $\delta(G) = 0$, Hall's Condition is satisfied and all 6 couples can be matched.

#### 3. Ford-Fulkerson Max-Flow (`ford_fulkerson_matching`)

This answers: **"How many couples can we make?"** (Quantity).

We add a `SOURCE` connected to all 6 Guys (capacity `1`), connect Guys to compatible Girls (capacity `1`), and connect all 6 Girls to a `SINK` (capacity `1`). Using Edmonds-Karp BFS augmenting paths, the max flow gives the exact maximum number of couples (`0/6` to `6/6`), which always equals `6 - δ(G)`.

#### 4. Hungarian Algorithm (`hungarian_max_weight_matching`)

This answers: **"Which specific couples give the best total compatibility?"** (Quality / Maximum-Weight Matching).

While Ford-Fulkerson only counts how many couples can be formed, the Hungarian Algorithm (Kuhn-Munkres, $O(n^3)$) looks at every valid edge's compatibility weight $w(i, j)$ (both people's effective ratings plus shared hobbies) and picks the 1-to-1 pairings that give the highest total score across the whole cafe:

- **Example:** Suppose two pairings both make `2` couples:
  - **Option A:** `(Leo + Clara: 7.1)` + `(Sam + Ava: 7.4)` = **`14.5 pts`**
  - **Option B:** `(Leo + Ava: 11.15)` + `(Sam + Clara: 8.2)` = **`19.35 pts`**
  - Ford-Fulkerson treats both options equally (`2` couples), whereas the Hungarian Algorithm chooses **Option B** because `19.35 > 14.5`.

In the game, it computes the **Hungarian score** on the right sidebar and lets players toggle between **Ford-Fulkerson** and **Hungarian** on the Match map to compare the optimal green couples.

#### 5. Testimony Ripple Effect

After every date, the active character's rating and chemistry with that partner update. Word-of-mouth also ripples to everyone in the partner's friend circle (`+0.35` for a great hobby-matched date, or `-0.35` to `-0.60` for a bad date), and the whole graph recalculates right away.

---

### How to Install / Run

#### Prerequisites
- **Python 3.8 or newer** (check with `python --version` or `python3 --version`)
- **No external packages needed.** Everything runs offline using only Python's built-in standard library (`http.server`, `csv`, `json`, `collections`). You do not need to run `pip install` or `npm install`.

#### Step 1: Clone the repository

```bash
git clone https://github.com/khumaidysyafiq/FinalProject-GraphTheory.git
cd FinalProject-GraphTheory
```

#### Step 2: Start the local server

On Windows:
```bash
python app.py
```

On macOS / Linux:
```bash
python3 app.py
```

You should see:
```text
Loading Columbia Speed Dating dataset...
Ready! Loaded 21 waves.
Cafe Matchmaker running at http://127.0.0.1:8000
```

#### Step 3: Open the game in your browser

Go to **http://127.0.0.1:8000/**

| Route | Page |
| --- | --- |
| `/` | **Cafe Matchmaker** (main split-screen game and live Match map) |
| `/roster` | **Columbia Roster** (browse all 21 waves from the CSV) |
| `/animations` | **Animation Studio** (preview character walk and sit sprites) |

#### Step 4: How to play
1. Pick an unmatched character (highlighted in amber in **Switch character**, or red on the **Match map**).
2. Choose an opposite-gender partner in **Choose a girl / guy** (pick someone who shares hobbies or needs the smallest boost).
3. Read their **Hobbies** strip above the 4 date conversation cards and pick the topic they actually like.
4. Once your character gets a green match line, switch to the next unmatched single before your `8` Cafe Days run out.
5. Use the dropdown in the top bar to switch modes (**Hypergamy**, **Reverse hypergamy**, **High-standards chaos**, or **Classic demo cast**) or click **New game** to load a fresh Columbia wave.

#### Stopping the server & troubleshooting
- **Stop the server:** Press `Ctrl + C` in the terminal.
- **Port 8000 already in use:** Close any other program using port `8000`, or change `port = 8000` at the bottom of `app.py` to another port (like `8080`).
- **Quick CLI test (without opening a browser):**
  ```bash
  python -m engine.cafe_engine
  ```

---

### Sample Cases

#### Case 1: Day 1 Hypergamy Bottleneck (Hall Violated)

- **Setup (Columbia Wave 13):** The top VIP guy `Max` (`m1`, rating `8.6`, `θ = 5.5`) connects to all 6 girls (`θ = 7.6` to `7.9`). The other 5 guys (`Sam 6.4`, `Ethan 6.2`, `Liam 6.3`, `Leo 6.0`, `Kai 5.7`) are below every girl's standard.
- **Result:**
  - Valid edges: `6` (all going to `m1`)
  - **Ford-Fulkerson:** `1 / 6 couples`
  - **Hall's Check:** Violated (`5` guys have `0` valid partners)
  - **Loneliness Deficit:** `δ(G) = 5` (5 people guaranteed single)

#### Case 2: Good Hobby-Matched Date + Positive Friend Ripple

- **Action:** Switch to `Leo` (`6.3`, hobbies: `Hiking, Music, Coffee`) and date `Ava` (`8.1`, `θ = 7.7`, hobbies: `Music, Hiking, Coffee`, friends: `Chloe, Nora`). Pick **"Trade Live Gig Playlists"** because Music matches her hobbies.
- **What happens:**
  - `Leo` climbs from `6.3` to `7.3` (`+1.0`), gets `+0.6` direct chemistry, and `+0.35` positive ripple to `Chloe` and `Nora`.
  - His effective standing with `Ava` becomes `7.3 + (0.45 × 3) + 0.6 = 9.25 >= 7.7`, unlocking new match lines.
- **Result:**
  - **Ford-Fulkerson:** `2 / 6` goes up to `3 / 6 couples`
  - **Loneliness Deficit:** `δ(G)` drops from `4` to `3`
  - **Hungarian Score:** increases from `20.4 pts` to `31.4 pts`

#### Case 3: Bad Date + Negative Friend Ripple

- **Action:** Play `Kai` (`5.2`) dating `Clara` (`6.9`, `θ = 7.1`, friends: `Nora, Ruby`) and pick **"Impress With Status & Take a Call"**.
- **What happens:**
  - `Kai` drops from `5.2` to `4.4` (`-0.8`) and gets `-0.95` chemistry with `Clara`.
  - Word-of-mouth ripples `-0.60` to `Nora` and `Ruby`, leaving a negative testimony on his profile and making them harder to match with later.

#### Case 4: Full 6 / 6 Matching (Victory)

- **Action:** Over 4 to 6 smart hobby-matched dates, switch to each unmatched single (`Leo`, `Sam`, `Owen`, `Kai`) as soon as they get a green line so you do not waste any of your `8` Cafe Days (each pair can only date once).
- **Result:**
  - **Ford-Fulkerson:** `6 / 6 couples`
  - **Hungarian Algorithm:** `6 couples` (e.g., `63.1 pts` total compatibility score)
  - **Hall's Check:** Satisfied (`|N(S)| >= |S|` for every subset)
  - **Loneliness Deficit:** `δ(G) = 0` (0 people guaranteed single)
