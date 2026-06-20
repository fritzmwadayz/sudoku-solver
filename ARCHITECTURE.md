# Architecture Document — Sudoku Solver

## Overview

This project is a Python Sudoku solver with two main capabilities:
1. **Fetching live puzzles** from sudoku.com via browser automation (Playwright)
2. **Solving puzzles** using a constraint-propagation-based backtracking algorithm

It supports both **classic** and **killer** Sudoku variants through a unified solver interface.

---

## System Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   sudoku.com    │────▶│  fetch_puzzle.py │────▶│     main.py     │
│  (puzzle API)   │     │ (Playwright +    │     │ (orchestration) │
│                 │     │  JSON parsing)   │     │                 │
└─────────────────┘     └──────────────────┘     └────────┬────────┘
                                                          │
                                                          ▼
                                                   ┌──────────────┐
                                                   │  solver.py   │
                                                   │ (core engine)│
                                                   └──────────────┘
```

---

## Module Breakdown

### `fetch_puzzle.py` — Puzzle Acquisition Layer

**Responsibility**: Automate a browser to visit sudoku.com, intercept the puzzle API response, and parse the raw JSON into usable Python structures.

**Key Components**:

| Function | Purpose |
|----------|---------|
| `fetch_puzzle_json(mode, difficulty)` | Launches Firefox via Playwright, navigates to the puzzle page, intercepts the API response, and returns raw JSON |
| `parse_puzzle(raw_data)` | Extracts `mission` (starting board), `solution` (answer key), and `cages` (killer constraints) |
| `flat_string_to_board(s)` | Converts an 81-character flat string into a 9×9 integer matrix |
| `keep_browser_open()` / `close_browser()` | Lifecycle helpers for browser management |

**Design Decisions**:
- Uses **persistent Firefox context** (`launch_persistent_context`) so session state is preserved across runs
- Blocks trackers (Google Analytics, GTM, DoubleClick) to reduce noise and load time
- Uses `page.expect_response()` to reliably capture the puzzle API call rather than polling
- Cages are parsed with **precomputed sums** derived from the solution board — this avoids needing to parse sum labels from the DOM

**Data Flow**:
```
sudoku.com API JSON
    ├── mission: "003000100..."  →  9×9 starting board
    ├── solution: "123456789..." →  9×9 solution board
    └── cages: [[0,1,2], [3,4], ...] → list of cage cell indices
                                        ↓
                              convert indices → (row, col) tuples
                                        ↓
                              compute sum from solution board
                                        ↓
                              [{"cells": [...], "sum": N}, ...]
```

---

### `solver.py` — Core Solving Engine

**Responsibility**: Solve any valid 9×9 Sudoku puzzle (classic or killer) using constraint propagation with recursive backtracking.

**Key Components**:

#### 1. Constraint Checking

| Function | Variant | Purpose |
|----------|---------|---------|
| `is_valid(board, row, col, value)` | Classic | Checks row, column, and 3×3 box uniqueness |
| `cage_is_valid(board, cage)` | Killer | Validates cage sum constraints, duplicate prevention, and reachability |
| `is_valid_killer(board, row, col, value, cell_to_cage)` | Killer | Combines classic + cage checks; temporarily places value, validates, then reverts |
| `get_candidates(board, variant, cell_to_cage)` | Both | Builds a dict of `{(row, col): {candidates}}` for all empty cells |

#### 2. Propagation & Search

| Function | Purpose |
|----------|---------|
| `get_peers(row, col)` | Returns the 20 cells sharing a row, column, or 3×3 box with the given cell |
| `solve(board, candidates, cages)` | Recursive MRV solver with forward propagation and backtracking |
| `solve_puzzle(board, variant, cages)` | Unified entry point — dispatches to classic or killer logic |

#### 3. Algorithm: MRV + Forward Propagation

```
solve(board, candidates):
    if no empty cells (candidates is empty):
        return True  ← solved

    pick cell with fewest candidates (MRV heuristic)
    for each candidate value:
        place value on board

        ── KILLER SAFETY NET ──
        if variant is killer:
            for every cage:
                if cage is invalid: skip this value

        ── PROPAGATION ──
        for each peer (row/col/box) of this cell:
            remove value from peer's candidate set
            if peer now has 0 candidates:
                mark as dead end

        remove this cell from candidates dict

        if not dead_end and solve(board, candidates, cages) succeeds:
            return True

        ── BACKTRACK ──
        unplace value on board
        restore this cell's original candidates
        re-add value to all affected peers' candidate sets

    return False  ← no valid value for this cell
```

**Why MRV?** Minimum Remaining Values selects the most constrained cell first, dramatically reducing the search tree depth.

#### 4. Known Design Gaps

| Gap | Impact | Mitigation |
|-----|--------|------------|
| Cage-mates are **not** in `get_peers()` | Forward propagation doesn't eliminate candidates from cage-mates | Brute-force `cage_is_valid()` recheck on **every** placement compensates |
| No cage-aware candidate pre-filtering | Initial `get_candidates()` only checks single-cell cage validity | The brute-force recheck catches violations during search |

These are documented in the code as planned follow-ups.

---

### `main.py` — Orchestration Layer

**Responsibility**: Wire together fetching and solving, display results, and optionally keep the browser open for debugging.

**Flow**:
```
fetch puzzle JSON
    ↓
parse into boards + cages
    ↓
print starting board
    ↓
print expected solution (from API)
    ↓
solve from mission board with killer rules
    ↓
print generated solution
    ↓
compare generated vs expected
    ↓
keep browser open OR close automatically
```

---

## Data Structures

### Board Representation
```python
# 9×9 list of lists, 0 = empty
board = [
    [1, 0, 0, 0, 0, 7, 0, 9, 0],
    ...
]
```

### Cage Representation (Killer)
```python
cage = {
    "cells": [(row, col), ...],  # ordered list of cell coordinates
    "sum": 15                     # target sum for all cells in cage
}
```

### Candidate Dictionary
```python
candidates = {
    (row, col): {1, 3, 5, 7},   # possible values for this empty cell
    ...
}
```

### Cell-to-Cage Lookup
```python
cell_to_cage = {
    (row, col): cage_dict,   # O(1) cage lookup
    ...
}
```

---

## Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| **Precompute cage sums from solution** | Avoids DOM parsing complexity; the API provides both mission and solution boards |
| **Brute-force cage recheck** | Correctness over speed — cage propagation is a planned optimization |
| **Unified `solve_puzzle()` API** | Callers don't need to know internal variant branching |
| **Global `count` counter** | Enables empirical comparison of search-tree sizes between approaches |
| **Mutable board, immutable candidates** | Board is modified in-place; candidates dict is restored on backtrack |
| **No default mutable arguments** | Prevents shared state bugs across multiple `solve_puzzle()` calls |

---

## Error Handling & Edge Cases

| Scenario | Behavior |
|----------|----------|
| Empty cell with zero candidates | `get_candidates()` returns `None` → `solve_puzzle()` returns `(False, board)` |
| Cage sum exceeded during search | Placement is rejected immediately, branch pruned |
| Cage fully filled but sum wrong | `cage_is_valid()` returns `False` → placement rejected |
| Duplicate digits in a cage | `cage_is_valid()` returns `False` → placement rejected |
| Browser fetch timeout | Playwright raises exception (60s timeout configured) |
| No browser context for close | `close_browser()` silently returns without error |

---

## Future Improvements

1. **Cage-aware propagation**: Add cage-mates to `get_peers()` or maintain a separate cage propagation step
2. **Candidate pre-filtering for cages**: Use combinatorial analysis to eliminate impossible cage candidates before search begins
3. **Puzzle caching**: Save fetched puzzles to disk (JSON) for offline solving
4. **Headless-only mode**: Option to run fully headless without any visible browser window
5. **Performance benchmarking**: Compare search-tree sizes across difficulty levels
6. **Unit tests**: Add pytest suite for `is_valid`, `cage_is_valid`, and full puzzle solving
7. **CLI arguments**: Replace hardcoded parameters in `main.py` with `argparse`

---

## Dependencies

| Package | Purpose |
|---------|---------|
| `playwright` | Browser automation for puzzle fetching |
| `asyncio` | Async I/O for browser operations |
| `itertools` | (commented out) Potential use for cage candidate enumeration |
| `requests`, `browser_cookie3` | Imported but currently unused (legacy?) |
