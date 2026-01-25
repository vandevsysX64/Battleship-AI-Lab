# Hybrid Battleship AI (GUI + Simulation + Stats)

A Python Battleship project that lets you:
- **Play Human vs AI** (interactive Pygame game)
- **Run large batch simulations** (thousands of games) with reproducible seeding
- **Run AI vs AI self-play tournaments**
- **Generate statistical reports** (PDF + plots) to compare AI strategies

This repository is structured so the **game engine (rules + AI)** is separated from the **GUIs (launcher / Pygame)** and the **reporting layer**, making it easy to add new AI strategies and scale experiments.
- The project can be used both as:
  - A teaching tool for search algorithms and Bayesian reasoning,
  - And as a small experimental framework for implementing and comparing AI strategies in a simple, transparent environment.

---

## Table of contents
- [What’s inside](#whats-inside)
- [Quick start](#quick-start)
- [Launcher app (CustomTkinter)](#launcher-app-customtkinter)
- [Human vs AI (Pygame)](#human-vs-ai-pygame)
- [Batch simulation mode](#batch-simulation-mode)
- [AI vs AI self-play mode](#ai-vs-ai-self-play-mode)
- [AI strategy catalog](#ai-strategy-catalog)
- [Reproducibility & seeding](#reproducibility--seeding)
- [Statistical reporting](#statistical-reporting)
- [Project architecture](#project-architecture)
- [How to add a new AI type (developer guide)](#how-to-add-a-new-ai-type-developer-guide)
- [Scalability notes](#scalability-notes)

---

## What’s inside

### Main modules
- **`Model_ENGINE.py`**  
  Core Battleship rules, board state, ship placement, move logic, and all AI strategies.

- **`Human_GUI.py`**  
  Interactive Human vs AI gameplay UI (Pygame).

- **`Model_GUI.py`**  
  Simulation UI (Pygame) for running many games + optional heatmap visualization + report generation.

- **`Statistics_OUTPUT.py`**  
  Report generator:
  - per-AI descriptive statistics PDFs
  - comparison summary PDF
  - distribution plots, QQ plots, and comparison charts

- **`App_GUI.py`**  
  Modern launcher GUI (CustomTkinter) that lets you run:
  - Human vs AI
  - Batch simulations
  - AI vs AI simulations  
  …with live logs + output folder selection.

---

## Quick start

### 1) Create and activate a virtual environment (recommended)
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
```

### 2) Install dependencies
```bash
pip install -r requirements.txt
```

### 3) Run the launcher
```bash
python App_GUI.py
```

> If you prefer not to use the launcher, you can directly run the Pygame modules:
> - `python Human_GUI.py` (if you add a `__main__` entry) or call `start_human_game(...)` from another script
> - `python Model_GUI.py` (if you add a `__main__` entry) or call `run_game(GameConfig(...))`

---

## Launcher app (CustomTkinter)

`App_GUI.py` is the “control center” with three modes:

### 1) Human vs AI
- Pick who starts: **You start** / **AI starts**
- Pick the **AI opponent type**
- Set **AI delay (ms)** (how fast the AI plays)

### 2) Batch simulation
- Set **simulation count** (e.g., 1000 / 5000 / 10000)
- Choose **simulation type** (random / reproducible / academic)
- Choose a **seed**
- Choose **AI type** (single model or “all models”)
- Optionally **save stats report**
- Choose **output folder** (defaults to `./reports`)

### 3) AI vs AI simulation (self-play)
- Pick **AI Player 1**
- Pick **AI Player 2**
- Run **N games** under your chosen seed + simulation type
- Optionally **save stats report**

### Live logs
The launcher shows:
- current mode and chosen AI(s)
- simulation progress counters
- where reports were saved
- errors (if any)

---

## Human vs AI (Pygame)

`Human_GUI.start_human_game(...)` starts an interactive Battleship match.

### Controls
- **Mouse click**: shoot the cell you clicked on (when it’s your turn)
- **SPACE**: pause/unpause
- **ENTER**: restart the match (same settings)
- **ESC**: quit
  
Controls are the same for all the simulation modules, except the shooting mechanic.

### Layout (4 boards)
- **Top-left**: your *shooting/search* grid (where you click)
- **Top-right**: enemy ships grid (can be covered/hidden)
- **Bottom-left**: your ships grid
- **Bottom-right**: enemy shooting/search grid

### Optional ship covers
You can hide the enemy fleet area (useful for fair play / demos).

---

## Batch simulation mode

Batch simulations are run through `Model_GUI.py` (either directly or via the launcher).

What you get:
- automatic game resets between runs
- reproducible experiments via seeding
- optional heatmap visualization (for AI types that support it)
- optional PDF + plot report output

---

## AI vs AI self-play mode

This mode runs a tournament-style matchup:
- **AI_TYPE_1** controls Player 1’s decisions
- **AI_TYPE_2** controls Player 2’s decisions
- the game alternates turns (with Battleship’s “hit = keep shooting” rule handled)
- the UI can show both boards (and heatmaps where supported)

You can use it to answer questions like:
- “Does the Bayesian AI consistently beat the heatmap AI?”
- “How much does heuristic bias improve Bayesian sampling?”
- “How stable are results across seeds?”

---

## AI strategy catalog

All AIs live in **`Model_ENGINE.Game.basic_constrainted_AI(player, AI_type)`**.

Below is the meaning of each `AI_type` (as implemented in the engine):

### `None` — Random Move AI
- shoots uniformly at random among unknown cells

### `0` — Constraint-Aware AI
- understands basic “local continuation”:
  - after a hit, prioritize neighbor cells
  - continue direction once multiple hits align
  - recognizes when a ship is sunk and switches behavior accordingly

### `1` — No-Adjacency Rule AI
- adds Battleship rule awareness:
  - if a ship is sunk, mark surrounding cells as **forbidden**
  - never waste shots adjacent to confirmed sunk ships

### `2` — No-Singleton Ships AI
- same as type 1, plus:
  - assumes there are **no size-1 ships**
  - uses a parity-style filtering pattern to reduce search space

### `3` — Probabilistic Sampling AI (Heatmap)
- builds a **heatmap** of how likely each unknown cell is to contain a remaining ship
- uses the set of **ships left** and legal placements to score cells
- selects the current best-scoring cell
- **Heatmap is visualized** in the simulation UI

### `4` — Bayesian Belief Sampling AI
- generates many consistent “belief boards” (e.g., 500 samples) that match:
  - all known hits
  - all known misses
  - all game rules / constraints (including forbidden zones)
- converts belief states into per-cell probabilities
- chooses the best next shot from this posterior-like distribution

### `4.1` — Heuristic Bayesian Sampling AI
- same belief-sampling approach as type 4, but adds heuristic bias:
  - cells adjacent to hits get boosted
  - cells near patterns of misses get penalized
- idea: reduce sampling noise and guide selection early/mid game

### `5` — Probabilistic → Bayesian Hybrid AI
- early game: behaves like **type 3 heatmap** (fast global search)
- after first useful evidence: switches to **type 4 Bayesian** (strong exploitation)

### `5.1` — Probabilistic → Heuristic Bayesian Hybrid AI
- same as type 5, but switches to **type 4.1** (Bayesian + heuristics)

---

## Reproducibility & seeding

The simulation layer supports 3 seed modes:

### `random`
- fully random games (no explicit seed)
- best for “realistic variety”, worst for reproducibility

### `academic`
- every simulation uses the **same seed**
- meaning: each run replays the same “world” conditions
- good for demonstrations and controlled comparisons

### `reproducible`
- starts at `START_SEED`
- each simulation increments the seed by 1
- meaning:
  - you get variety
  - but the entire batch is reproducible and repeatable

---

## Statistical reporting

When report generation is enabled, the project creates a timestamped folder like:

```
reports/
  report_YYYY-MM-DD_HH-MM-SS/
    Per_ai_data/
      <AI_name>.pdf
      <AI_name>_Histogram.png
      <AI_name>_QQ.png
    AI_comparison/
      AI_comparison_summary.pdf
      MeanMoves_Bar.png
      AI_Boxplot.png
```

### What’s inside the per-AI PDF
For each AI, the report includes metrics like:
- n, mean, median
- **trimmed mean (10%)**
- standard deviation, variance
- skewness and excess kurtosis
- coefficient of variation
- 95% confidence interval for the mean
- **Shapiro–Wilk** normality p-value (when the sample size allows it)

Plus:
- histogram plot
- QQ plot against a Normal reference

### What’s inside the comparison report
- ranks AIs by mean moves (lower is better)
- computes relative improvement vs a baseline
- includes visual comparisons (mean bars + boxplots)

### What’s inside the AI vs AI report
- !!!Yet to be implemented
---

## Project architecture

### Layered design
1. **Engine layer (`Model_ENGINE.py`)**  
   - game state (players, ships, boards)
   - legal move handling
   - AI implementations  

2. **UI layer**
   - `Human_GUI.py` for interactive play
   - `Model_GUI.py` for simulation playback + heatmaps

3. **Analytics layer (`Statistics_OUTPUT.py`)**
   - takes raw move counts per AI
   - produces PDFs and plots

4. **Launcher layer (`App_GUI.py`)**
   - collects parameters
   - starts the correct mode
   - streams logs/progress into a modern GUI

This separation is what makes the project scalable: you can add new AIs without rewriting the UI or the reporting.

---

## How to add a new AI type (developer guide)

This section is written so someone can **add a new AI strategy in one sitting**.

### Step 1 — Choose an ID for the new AI
Current IDs:
- `None, 0, 1, 2, 3, 4, 4.1, 5, 5.1`

Pick something consistent (examples):
- `6`
- `6.1` (variant)
- or switch to enums later (optional refactor)

### Step 2 — Implement the strategy in the engine
Go to: **`Model_ENGINE.py` → `Game.basic_constrainted_AI(self, player, AI_type)`**

Add a new branch, for example:
```python
elif AI_type == 6:
    # 1) Read game state you need:
    #    - player.search, player.ships_left, hits/misses, forbidden cells, etc.
    # 2) Compute your move (r, c)
    # 3) Call self.make_move((r, c)) OR fall back to random if needed
    pass
```

**Important conventions in this project:**
- Use `player.search[r][c] == "U"` to check an unknown target.
- If your AI creates a heatmap-like score grid, assign it to:
  - `player.current_heatmap = heatmap`
  so the simulation UI can visualize it.
- If your method sometimes can’t find a valid move, fall back to:
  - `self.random_AI(player)` or choose any unknown cell.

### Step 3 — Make sure “All available models” includes your new type
Go to: **`Model_GUI.py`**
Find:
```python
if AI_TYPE == "all":
    ai_types = [None, 0, 1, 2, 3, 4, 4.1, 5, 5.1]
```
Add your type:
```python
ai_types = [None, 0, 1, 2, 3, 4, 4.1, 5, 5.1, 6]
```

### Step 4 — Add a friendly name for logs/UI
Go to: **`Model_GUI.py` → `_ai_name()`**  
Add:
```python
6: "Your New AI Name",
```

### Step 5 — Expose it in the launcher GUI
Go to: **`App_GUI.py`**
1) Add it to the option menus (values list) `AI_LABELS`
2) Add it to `AI_LABEL_TO_TYPE`:
```python
"Your New AI Name": 6,
```

### Step 6 — (Optional) Ensure it appears nicely in reports
Reports use the AI name string keys, so no changes are required *unless* you want custom ordering or formatting.
If you do, update helper functions in `Statistics_OUTPUT.py`:
- `pretty_ai_label(...)`
- `sanitize_ai_name_for_files(...)`

### Step 7 — Validate quickly
Recommended quick tests:
- **Single run**: 10–20 games with `SIM_TYPE="reproducible"`
- **Stress**: 1000+ games to see if any edge-case crashes appear
- **Compare**: run against an existing baseline (e.g., type 3 or type 4)

---

## Scalability notes

Here’s why the project scales well as you add more strategies:

- **Config-driven simulations**: `GameConfig` cleanly passes parameters through the system.
- **Strategy plug-in point**: all AI decision logic is centralized in one engine method.
- **Visualization hook**: `player.current_heatmap` lets new AIs “opt in” to heatmap visualization without changing UI code.
- **Reporting pipeline**: statistics functions accept a dictionary of `{ai_name: move_counts}` so adding AIs automatically extends reports.
- **Reproducible evaluation**: consistent seed modes make comparisons meaningful.

### If you want to scale further (future improvements)
- Replace numeric IDs with an `Enum` or a registry (`dict[id] -> strategy function`)
- Add CLI entrypoints (`python -m ...`) for headless runs
- Add unit tests for placement validity and AI move legality
- Add performance metrics (time per move, memory, sampling count)

---

## License
This project is licensed under the **MIT License** — see the [LICENSE] file for details.

© 2025 StepanTitanyan

