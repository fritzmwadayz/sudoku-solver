#Imports, what else?
import requests
import browser_cookie3

# Test data
# Test classical sudoku
board2 = [
    [1, 0, 0, 0, 0, 7, 0, 9, 0],
    [0, 3, 0, 0, 2, 0, 0, 0, 8],
    [0, 0, 9, 6, 0, 0, 5, 0, 0],
    [0, 0, 5, 3, 0, 0, 9, 0, 0],
    [0, 1, 0, 0, 8, 0, 0, 0, 2],
    [6, 0, 0, 0, 0, 4, 0, 0, 0],
    [3, 0, 0, 0, 0, 0, 0, 1, 0],
    [0, 4, 0, 0, 0, 0, 0, 0, 7],
    [0, 0, 7, 0, 0, 0, 3, 0, 0]
]

# Test killer sudoku
cages = [
    {"cells": [(6,3), (6,2), (5,3)], "sum": 15},
    {"cells": [(1,6)], "sum": 3},
    {"cells": [(5,4), (5,5)], "sum": 6},
    {"cells": [(5,7), (6,7), (4,7)], "sum": 22},
    {"cells": [(3,5), (3,4), (2,5)], "sum": 9},
    {"cells": [(1,3), (1,2), (1,1)], "sum": 10},
    {"cells": [(5,8)], "sum": 6},
    {"cells": [(0,8), (0,7)], "sum": 3},
    {"cells": [(7,0), (7,1), (6,0), (6,1)], "sum": 25},
    {"cells": [(3,3), (2,3), (2,4), (2,2)], "sum": 22},
    {"cells": [(8,5)], "sum": 6},
    {"cells": [(4,0), (3,0), (3,1), (4,1)], "sum": 19},
    {"cells": [(7,7), (7,6)], "sum": 9},
    {"cells": [(7,2), (8,2), (8,3)], "sum": 14},
    {"cells": [(6,5)], "sum": 7},
    {"cells": [(3,6), (3,7)], "sum": 6},
    {"cells": [(0,1)], "sum": 3},
    {"cells": [(8,6), (8,7)], "sum": 8},
    {"cells": [(4,3), (4,4), (4,5)], "sum": 16},
    {"cells": [(2,0), (1,0), (0,0), (2,1)], "sum": 21},
    {"cells": [(7,5), (7,4), (8,4)], "sum": 18},
    {"cells": [(6,4)], "sum": 3},
    {"cells": [(6,8), (7,8), (8,8)], "sum": 18},
    {"cells": [(5,1), (5,2), (5,0)], "sum": 11},
    {"cells": [(7,3)], "sum": 4},
    {"cells": [(0,2), (0,3), (0,4)], "sum": 17},
    {"cells": [(1,7), (1,8), (2,8)], "sum": 19},
    {"cells": [(4,2), (3,2)], "sum": 15},
    {"cells": [(4,6), (5,6)], "sum": 15},
    {"cells": [(2,6), (2,7)], "sum": 11},
    {"cells": [(0,5), (1,5), (0,6)], "sum": 22},
    {"cells": [(6,6)], "sum": 2},
    {"cells": [(4,8), (3,8)], "sum": 4},
    {"cells": [(8,1)], "sum": 4},
    {"cells": [(8,0)], "sum": 3},
    {"cells": [(1,4)], "sum": 9},
]

# ---------------------------------------------------------------------------
# Plain sudoku constraint checking
# ---------------------------------------------------------------------------


def find_empty(board):
    """
    Return the (row, col) of the first empty cell found, scanning the
    board top-to-bottom, left-to-right. Return None if there are no empty
    cells (i.e. the board is completely filled).
 
    Not used by the current propagation-based solve(), which tracks empty
    cells via the candidates dict instead, but kept as a simple, independent
    utility (e.g. useful for quick checks or a plain-backtracking solver).
    """
    for row in range(9):
        for col in range(9):
            if board[row][col] == 0:
                return row, col
    return None

def is_valid(board, row, col, value):
    """Return True if placing `value` at (row, col) would not conflict with
    any other cell already in the same row, column, or 3x3 box.
 
    Assumes (row, col) is currently empty; this function does not check the
    cell against itself, so calling it on an already-filled cell may give
    misleading results (the cell's own value would be compared against
    itself in the row scan).
 
    For plain sudoku only.
    """
    if value in board[row]:
        return False
    for r in range(9):
        if board[r][col] == value:
            return False
    start_row = (row // 3) * 3
    start_col = (col // 3) * 3
    for r in range(start_row, start_row + 3):
        for c in range(start_col, start_col + 3):
            if board[r][c] == value:
                return False
    return True



def get_peers(row, col):
    """
    Return the set of all 20 cells that share a row, column, or 3x3 box
    with (row, col), not including (row, col) itself.
 
    Used by solve() to know which cells' candidate sets need updating after
    a value is placed. Does NOT include cage-mates -- see the module-level
    docstring's note on killer sudoku propagation limitations.
    """
    peers = set()
    # by row
    for c in range(9):
        if c != col:
            peers.add((row, c))
    # by column
    for r in range(9):
        if r != row:
            peers.add((r, col))
    # by 3x3 grid
    start_row, start_col = (row // 3) * 3, (col // 3) * 3
    for r in range(start_row, start_row + 3):
        for c in range(start_col, start_col + 3):
            if (r, c) != (row, col):
                peers.add((r, c))
    return peers

# ---------------------------------------------------------------------------
# Killer sudoku: cages
# ---------------------------------------------------------------------------
 
def cage_is_valid(board, cage):
    '''
    Checks whether a cage's currently filled cells are consistent with its target sum.
    
    Validates three things: no duplicate digits among filled cells, the filled
    sum doesn't exceed the target, and if the cage is fully filled, the sum
    matches the target exactly. For partially-filled cages with remaining empty
    cells, also checks that the remaining target is still reachable (each empty
    cell needs a value 1-9, and the total remaining sum must be achievable given
    how many empty cells are left).
    '''
    coordinates = cage["cells"]
    target = cage["sum"]
    filled_values = []
    empty_cells = []

    for r, c in coordinates:
        val = board[r][c]
        if val != 0:
            if not (1 <= val <= 9):  # Validate digit range
                return False
            filled_values.append(val)
        else:
            empty_cells.append((r, c))
    
    # Check for duplicates in filled values
    if len(filled_values) != len(set(filled_values)):
        return False
    
    current_sum = sum(filled_values)
    num_empty = len(empty_cells)
    
    # cage must sum exactly to target ===
    if num_empty == 0:
        return current_sum == target
    
    # sum exceeded: invalid
    if current_sum > target:
        return False
    
    remaining_sum = target - current_sum
    
    # single empty cell: needed value must be 1-9 and not duplicate
    if num_empty == 1:
        if not (1 <= remaining_sum <= 9):
            return False
        if remaining_sum in filled_values:
            return False
        return True
    
    # multiple empty cells: basic feasibility
    if remaining_sum < num_empty or remaining_sum > 9 * num_empty:
        return False
    
    # small cages, verify sum is achievable with unique digits
    #if num_empty <= 4:
    #    from itertools import combinations
    #    available = set(range(1, 10)) - set(filled_values)
    #    for combo in combinations(available, num_empty):
    #        if sum(combo) == remaining_sum:
    #            return True
    #    return False
    
    return True

def build_cell_to_cage(cages):
    '''
    Builds a lookup dict mapping each (row, col) to the cage dict it belongs to.
    
    Lets other functions find a cell's cage in O(1) instead of searching the
    full cages list each time.
    '''
    cell_to_cage = {}
    for cage in cages:
        for cell in cage["cells"]:
            cell_to_cage[cell] = cage
    return cell_to_cage

def is_valid_killer(board, row, col, value, cell_to_cage):
    '''Checks whether placing value at (row, col) is legal under both classic
    sudoku rules and killer sudoku cage rules.
    
    Temporarily places the value, checks the cage it belongs to via
    cage_is_valid, then undoes the placement before returning the result —
    the board is left unchanged regardless of outcome.
    '''
    if not is_valid(board, row, col, value):
        return False
    cage = cell_to_cage[(row,col)]
    board[row][col] = value
    result = cage_is_valid(board, cage)
    board[row][col] = 0
    return result

# ---------------------------------------------------------------------------
# Candidate generation, validity checking happens here
# ---------------------------------------------------------------------------
 
def get_candidates(board, variant="classic", cell_to_cage=None):
    '''Builds a dict of {(row, col): set of legal candidate values} for every
    empty cell on the board.
    
    Uses is_valid for "classic" variant or is_valid_killer for "killer" variant,
    deciding once per cell which check to apply. Returns None if any empty cell
    has zero legal candidates, signaling the board has no solution.
    '''
    candidates = {}
    for r in range(9):
        for c in range(9):
            if variant == "killer":
                check = lambda v: is_valid_killer(board, r, c, v, cell_to_cage)
            else:
                check = lambda v: is_valid(board, r, c, v)
            if board[r][c] == 0:
                candidate = {v for v in range(1, 10) if check(v)}
                if not candidate:
                    return None  #no solution
                candidates[(r, c)] = candidate
    return candidates

 
# ---------------------------------------------------------------------------
# Solver logic
# ---------------------------------------------------------------------------

count = 0  # global recursive call counter, used to compare search-tree size
           # across plain backtracking vs propagation-based approach

def solve(board, candidates, cages = None):
    '''Recursively solves the board via constraint propagation with backtracking.
    
    Picks the empty cell with the fewest remaining candidates (MRV heuristic),
    tries each candidate value, propagating the placement by removing it from
    row/column/box peers' candidate sets. Backtracks and restores state if a
    branch leads to a dead end (a peer losing all candidates) or fails to solve.
    
    Known limitation: propagation only considers row/column/box peers, not
    cage-mates, for killer sudoku. The brute-force cage re-check below (looping
    over every cage on every placement) currently compensates for this — removing
    it has been confirmed to produce boards with invalid cage sums and duplicate
    values within cages. Proper cage-aware propagation is a planned follow-up,
    not yet implemented.
    '''
    """
    Recursively solve `board` in place, given a `candidates` dict built
    by get_candidates(). Returns True if solved (board now holds the
    solution), False if no solution exists from this state.
 
    Algorithm: minimum-remaining-values (MRV) guessing with propagation.
    Repeatedly picks the cell with the fewest remaining candidates, tries
    each candidate value in turn:
      1. Place the value on the board.
      2. Propagate: strip that value from every row/column/box peer's
         candidate set (see get_peers). If any peer's candidate set becomes
         empty as a result, this guess is a dead end.
      3. Remove the now-filled cell from the candidates dict (its presence
         in the dict is what marks a cell as "still needs solving" --- an
         empty dict means the whole board is solved).
      4. Recurse. If the recursive call succeeds, propagate that success
         back up immediately.
      5. If it fails (or was already flagged a dead end), backtrack: reset
         the cell to empty, restore its original candidate set, and re-add
         the stripped value back to every peer that had it removed.
 
    `variant` and `cages` only matter for killer sudoku, and gate the
    brute-force cage safety net below -- without this gate, the safety net
    would run against `cages` regardless of which puzzle is actually being
    solved, incorrectly rejecting valid classic-sudoku placements by
    checking them against an unrelated killer puzzle's cage layout (this
    was a real bug, caught when board2 stopped solving after cage support
    was added).
 
    KNOWN GAP: propagation here only covers row/column/box peers, never
    cage-mates (killer sudoku). See the module-level docstring for details
    and why a brute-force per-cage recheck currently has to run on every
    placement to compensate (see the "sanity check" block below).
    """

    global count
    count += 1
    # Base; no empty cells left
    if not candidates:
        return True

    # Find the cell with fewest candidates
    cell = min(candidates, key=lambda k: len(candidates[k]))
    row, col = cell
    
    # Save original candidates for cell to restore on backtrack
    original_cands = candidates[cell].copy()

    for value in original_cands:
        board[row][col] = value

        ##Added some sanity check
        # --- Brute-force cage safety net (see module docstring) ---
        # Without this, killer sudoku solutions can come back with cage
        # sum/duplicate violations, because nothing else re-checks a cage
        # once solving is underway -- get_candidates() only validates
        # candidates ONCE, up front, before any guesses are made.
        # This is correctness-critical right now, not just a performance
        # nicety, despite rechecking every cage rather than just the ones
        # touched by this specific placement. Only runs for variant=="killer";
        # otherwise classic puzzles would get checked against unrelated cages.
        all_cages_ok = True
        if cages is not None:
            for cage in cages:
                if not cage_is_valid(board, cage):
                    all_cages_ok = False
                    break
            
            if not all_cages_ok:
                board[row][col] = 0
                continue
            ##End

        # remove this value from all affected peers
        affected_peers = []
        dead_end = False
        
        for pr, pc in get_peers(row, col):
            if (pr, pc) in candidates:
                if value in candidates[(pr, pc)]:
                    candidates[(pr, pc)].remove(value)
                    affected_peers.append((pr, pc))
                    
                    # If any peer loses its last option, this branch is doomed
                    if len(candidates[(pr, pc)]) == 0:
                        dead_end = True
                        #flag dead_end.

        # remove the current cell from the dictionary
        del candidates[cell]

        # recurse
        if not dead_end and solve(board, candidates, cages):
            return True

        # backtrack
        board[row][col] = 0
        candidates[cell] = original_cands  # Restore this cell's candidates
        
        # Re-add the value back to the affected peers
        for pr, pc in affected_peers:
            candidates[(pr, pc)].add(value)

    return False

# ---------------------------------------------------------------------------
# Web
# ---------------------------------------------------------------------------
##


def flat_string_to_board(s):
    rows = []
    for i in range(0, len(s), 9):
        row = [int(char) for char in s[i:i+9]]
        rows.append(row)
    return rows

def parse_puzzle(raw_data):
    mission_board = flat_string_to_board(raw_data["mission"])
    solution_board = flat_string_to_board(raw_data["solution"])
    plain_cages = []
    for cage_indices in raw_data["cages"]:
        coordinates = [divmod(index, 9) for index in cage_indices]
        plain_cages.append(coordinates)

    cages_with_sums = []
    for cage in plain_cages:
        total = 0
        for coordinates in cage:
            r, c = coordinates
            total += solution_board[r][c]
        cages_with_sums.append({"cells":cage, "sum":total})


    return mission_board, solution_board, cages_with_sums



# ---------------------------------------------------------------------------
# Display
# ---------------------------------------------------------------------------

def print_board(board):
    """Pretty-print a 9x9 board, one row per line, space-separated."""
    for row in board:
        print(" ".join(str(num) for num in row))


def solve_puzzle(board=None, variant="classic", cages = None):
    """
    Single entry point for solving either a classic or killer sudoku.
    This is the ONE place that decides which variant's validity logic to
    use -- everything it calls (get_candidates, solve) is variant-aware
    only through parameters passed in here, not through any internal
    branching of their own (except get_candidates' own single branch,
    which mirrors this same decision for symmetry with how it's called).
 
    If `board` is not provided, a fresh all-empty 9x9 board is created.
    Important: this must be a NEW list built on every call (NOT a mutable
    default argument), since Python only evaluates default argument values
    once at function-definition time -- using a shared mutable default here
    would mean every parameterless call mutates and reuses the same board
    across calls.
 
    Always returns a (success, board) tuple, regardless of which branch
    ran or whether solving succeeded -- this consistency matters because
    callers (e.g. the test script below) unpack the result the same way
    regardless of variant.
    """

    if board is None:
        board = [[0]*9 for _ in range(9)]
    if variant == "killer":
        cell_to_cage = build_cell_to_cage(cages)
        candidates = get_candidates(board, "killer", cell_to_cage)
        if candidates:
            return (solve(board, candidates, cages), board)
    else:
        candidates = get_candidates(board, "classic")
        if candidates:
            return (solve(board, candidates, None), board)
    return (False, board)


if __name__ == "__main__":
    print("==================")
    print("Solve classic")
    print("==================")
    print_board(board2)
    result, solution = solve_puzzle(board2)
    print("Solved:")
    print_board(solution)
 
    print("==================")
    print("Solve killer")
    print("==================")
    print("Solved:")
    result, solution = solve_puzzle(variant="killer", cages=cages)
    if result is True:
        print_board(solution)
    else:
        print("No solution")
