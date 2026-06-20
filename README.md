# Sudoku Solver

A Python-based Sudoku solver supporting both **classic** and **killer** Sudoku variants, with the ability to fetch live puzzles from [sudoku.com](https://sudoku.com) via browser automation.

## Features

- **Classic Sudoku**: Standard 9×9 grid with row, column, and 3×3 box constraints
- **Killer Sudoku**: Adds cage-based sum constraints on top of classic rules
- **Live Puzzle Fetching**: Automatically downloads puzzles from sudoku.com using Playwright
- **Constraint Propagation + Backtracking**: MRV heuristic with peer propagation for efficient solving
- **Solution Verification**: Compares generated solutions against fetched puzzle solutions

## Project Structure

```
.
├── README.md              # This file
├── ARCHITECTURE.md        # Technical design and algorithm details
├── fetch_puzzle.py        # Browser automation for fetching live puzzles
├── main.py                # Entry point: fetch, solve, and verify puzzles
└── solver.py              # Core solving engine (classic + killer)
```

## Installation

### Requirements

- Python 3.8+
- [Playwright](https://playwright.dev/python/) for browser automation
- Firefox browser (Playwright will install it automatically)

### Setup

```bash
# Clone the repository
git clone https://github.com/fritzmwadayz/sudoku-solver.git
cd sudoku-solver

# Install dependencies
pip install playwright
playwright install firefox

# Optional: create a virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

## Usage

### Fetch and Solve a Live Puzzle

```bash
python main.py
```

By default, this fetches an **expert killer** puzzle from sudoku.com, solves it, and compares the result with the known solution.

### Custom Difficulty / Mode

Edit `main.py` to change the puzzle parameters:

```python
asyncio.run(fetch_and_solve(mode="expert", difficulty="killer", keep_open=False))
```

| Parameter   | Options                              |
|-------------|--------------------------------------|
| `mode`      | `easy`, `medium`, `hard`, `expert`   |
| `difficulty`| `classic`, `killer`                  |
| `keep_open` | `True` (debug) / `False` (auto-close)|

### Using the Solver API Directly

```python
from solver import solve_puzzle

# Classic sudoku
board = [[0]*9 for _ in range(9)]  # or your own puzzle
success, solution = solve_puzzle(board=board, variant="classic")

# Killer sudoku
cages = [
    {"cells": [(0,0), (0,1)], "sum": 10},
    # ... more cages
]
success, solution = solve_puzzle(board=board, variant="killer", cages=cages)
```

### Fetching Puzzles Programmatically

```python
import asyncio
from fetch_puzzle import fetch_puzzle_json, parse_puzzle

async def get_puzzle():
    raw = await fetch_puzzle_json(mode="expert", difficulty="killer")
    mission, solution, cages = parse_puzzle(raw)
    return mission, solution, cages

mission, solution, cages = asyncio.run(get_puzzle())
```

## How It Works

1. **Fetch**: Playwright opens sudoku.com, intercepts the puzzle API response, and extracts the mission board, solution board, and cage definitions.
2. **Parse**: The raw JSON is converted into Python-native 9×9 boards and cage objects with precomputed sums.
3. **Solve**: The solver uses constraint propagation (MRV heuristic + peer candidate elimination) with recursive backtracking. For killer puzzles, cage sum and uniqueness constraints are enforced at every placement.
4. **Verify**: The generated solution is compared against the fetched solution to confirm correctness.

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed technical documentation on the solving algorithm, data structures, and design decisions.

## Known Limitations

- **Cage propagation gap**: Peer propagation currently covers row/column/box peers only, not cage-mates. A brute-force cage recheck on every placement compensates for this (see `solver.py` comments).
- **Browser dependency**: Fetching puzzles requires a graphical or headless Firefox instance via Playwright.
- **No persistent storage**: Fetched puzzles are not cached to disk.

## License

MIT License — see the repository for details.
