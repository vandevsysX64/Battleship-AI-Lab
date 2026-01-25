# Hybrid Battleship AI (GUI + Simulation + Stats + CLI)

A Python Battleship project that lets you:
- **Play Human vs AI** (interactive Pygame game)
- **Run large batch simulations** (thousands of games) with reproducible seeding
- **Run AI vs AI self-play tournaments**
- **Generate statistical reports** (PDF + plots) to compare AI strategies
- **Run everything headless from the terminal** (CLI runner)

This repository is structured so the **game engine (rules + AI)** is separated from the **GUIs (launcher / Pygame)**, the **CLI runner**, and the **reporting layer**, making it easy to add new AI strategies and scale experiments.

---

## Table of contents
- [What’s inside](#whats-inside)
- [Quick start](#quick-start)
- [Launcher app (CustomTkinter)](#launcher-app-customtkinter)
- [Human vs AI (Pygame)](#human-vs-ai-pygame)
- [Batch simulation mode](#batch-simulation-mode)
- [AI vs AI self-play mode](#ai-vs-ai-self-play-mode)
- [CLI runner (headless)](#cli-runner-headless)
- [AI strategy catalog](#ai-strategy-catalog)
- [Reproducibility & seeding](#reproducibility--seeding)
- [Statistical reporting](#statistical-reporting)
- [Project architecture](#project-architecture)
- [How to add a new AI type (developer guide)](#how-to-add-a-new-ai-type-developer-guide)
- [Scalability notes](#scalability-notes)
- [License](#license)

---

## What’s inside

### Main modules
- **`Model_ENGINE.py`**  
  Core Battleship rules, board state, ship placement, move logic, and all AI strategies.

- **`Human_GUI.py`**  
  Interactive Human vs AI gameplay UI (Pygame). Exposes a callable entrypoint: `start_human_game(...)`.

- **`Model_GUI.py`**  
  Simulation UI (Pygame) for running many games, optional heatmap visualization, and report generation.
  Uses a clean config object: `GameConfig`.

- **`Statistics_OUTPUT.py`**  
  Report generator:
  - per-AI descriptive statistics PDFs
  - AI comparison summary PDF
  - distribution plots + QQ plots + comparison charts
  - **AI vs AI matchup reports** (PDF + plots)

- **`App_GUI.py`**  
  Modern launcher GUI (CustomTkinter) that lets you run:
  - Human vs AI
  - Batch simulations
  - AI vs AI self-play  
  …with live logs + output folder selection.

- **`battleship_runner.py`**  
  **Terminal/CLI runner** (argparse) for batch + self-play runs, including optional report generation.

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

### 3) Run the launcher (GUI)
```bash
python App_GUI.py
```

### 4) Or run headless (CLI)
```bash
python battleship_runner.py batch --ai all --n 1000 --sim_type reproducible --seed 42 --report --out reports
```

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

## CLI runner (headless)

If your screen is small, you’re on a remote machine, or you want automation, use the CLI runner:
- **`battleship_runner.py`**

It has two subcommands:
- `batch` → run one AI (or all AIs) many times
- `selfplay` → run AI vs AI many times

### Batch (one AI or all AIs)
```bash
# Run 1000 games with AI type 5.1, reproducible seeds, and generate reports
python battleship_runner.py batch --ai 5.1 --n 1000 --sim_type reproducible --seed 42 --report --out reports

# Run all AIs (random + 0..5.1), no reports
python battleship_runner.py batch --ai all --n 2000 --sim_type reproducible --seed 42
```

### Self-play (AI vs AI)
```bash
# Type 3 vs Type 5.1, 3000 games, start turn = Player 2 (default), with reports
python battleship_runner.py selfplay --ai1 3 --ai2 5.1 --n 3000 --sim_type reproducible --seed 42 --report --out reports

# Same matchup, but Player 1 starts each game
python battleship_runner.py selfplay --ai1 3 --ai2 5.1 --n 3000 --start_turn 1
```

### AI type values (CLI)
Accepted inputs:
- `random` / `none` → Random Move AI (`None`)
- `0, 1, 2, 3, 4, 4.1, 5, 5.1`
- `all` (batch only)

### Why this runner is useful
- Generates reports without opening any GUI windows
- Uses a non-interactive matplotlib backend automatically (so it works on servers)
- Easy to integrate into experiments, CI, or parameter sweeps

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
- generates many consistent “belief boards” that match:
  - all known hits
  - all known misses
  - all game rules / constraints (including forbidden zones)
- converts belief states into per-cell probabilities
- chooses the best next shot from this posterior-like distribution

### `4.1` — Heuristic Bayesian Sampling AI
- same belief-sampling approach as type 4, but adds heuristic bias:
  - cells adjacent to hits get boosted
  - cells near patterns of misses get penalized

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
      <ai_name>.pdf
      type_<ai_id>.png
      type_<ai_id>_QQ.png
    AI_comparison/
      AI_comparison_summary.pdf
      AI_mean_moves_with_CI.png
      AI_move_count_boxplot.png
    AI_vs_AI/
      AI_vs_AI_summary.pdf
      Plots/
        Selfplay_Move_Distribution.png
        Selfplay_Move_Contribution.png
        Selfplay_Accuracy_Summary.png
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
- move-count distribution plot
- QQ plot against a Normal reference

### What’s inside the AI comparison report
- ranks AIs by mean moves (lower is better)
- computes relative improvement vs a baseline
- includes visual comparisons (mean bars + boxplots)

### What’s inside the AI vs AI report
- win counts + win rates (with Wilson 95% CI)
- move-count summary statistics
- per-player shot counts + accuracies
- plots for distribution + move contribution + accuracy comparison

---

## Project architecture

### Layered design
1. **Engine layer (`Model_ENGINE.py`)**  
   - game state (players, ships, boards)
   - legal move handling
   - AI implementations  

2. **UI layer**
   - `Human_GUI.py` for interactive play
   - `Model_GUI.py` for simulation playback + optional heatmaps

3. **CLI layer**
   - `battleship_runner.py` for batch/self-play experiments without any GUI

4. **Analytics layer (`Statistics_OUTPUT.py`)**
   - takes raw move counts per AI (or self-play records)
   - produces PDFs and plots

5. **Launcher layer (`App_GUI.py`)**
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
You need to add it in **both GUI and CLI**.

**GUI simulations**: `Model_GUI.py`
```python
if AI_TYPE == "all":
    ai_types = [None, 0, 1, 2, 3, 4, 4.1, 5, 5.1]  # add 6 here
```

**CLI batch**: `battleship_runner.py`
- add the new numeric ID to the AI key mapping
- add it to the `--ai all` list (batch mode)

### Step 4 — Add a friendly name for logs/UI
Add it everywhere names are displayed:
- `Model_GUI.py` → `_ai_name()`
- `battleship_runner.py` → `_ai_name()` (CLI output)
- `App_GUI.py` → AI label dropdown mapping

### Step 5 — Expose it in the launcher GUI
Go to: **`App_GUI.py`**
1) Add it to the option menus (values list)  
2) Add it to the label→type mapping (same pattern as existing AIs)

### Step 6 — (Optional) Ensure it appears nicely in reports
Reports use the AI name string keys, so no changes are required *unless* you want custom ordering or formatting.
If you do, update helper functions in `Statistics_OUTPUT.py`:
- `pretty_ai_label(...)`
- `sanitize_ai_name_for_files(...)`

### Step 7 — Validate quickly
Recommended quick tests:
- **Single run**: 10–20 games with `sim_type=reproducible`
- **Stress**: 1000+ games to see if any edge-case crashes appear
- **Compare**: run against an existing baseline (e.g., type 3 or type 4)

---

## Scalability notes

Here’s why the project scales well as you add more strategies:

- **Config-driven simulations**: `GameConfig` cleanly passes parameters through the system.
- **Strategy plug-in point**: all AI decision logic is centralized in one engine method.
- **Visualization hook**: `player.current_heatmap` lets new AIs “opt in” to heatmap visualization without changing UI code.
- **Reporting pipeline**: statistics functions accept clean inputs:
  - batch: `{ai_name: move_counts}`
  - self-play: `records = [{moves, winner, p1_shots, ...}, ...]`
- **Reproducible evaluation**: consistent seed modes make comparisons meaningful.
- **Multiple front-ends**: GUI launcher, Pygame simulation UI, and CLI runner all share the same engine.

### If you want to scale further (future improvements)
- Replace numeric IDs with an `Enum` or a registry (`dict[id] -> strategy function`)
- Add unit tests for placement validity and AI move legality
- Add runtime/performance metrics (time per move, sampling count)
- Add a results “index.html” that links to the latest report folder for quick browsing

---

## License
This project is licensed under the **MIT License** — see the `LICENSE` file for details.

© 2025 StepanTitanyan
