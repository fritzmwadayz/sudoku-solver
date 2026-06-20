import asyncio
from solver import solve_puzzle, print_board
from fetch_puzzle import fetch_puzzle_json, parse_puzzle, close_browser, keep_browser_open

async def fetch_and_solve(mode="expert", difficulty="killer", keep_open=False):
    """Fetches a puzzle from sudoku.com, solves it, and optionally keeps the browser open.

    This is the primary orchestration function. It coordinates fetching,
    parsing, solving, display, and cleanup. The flow is:

    1. Fetch raw puzzle JSON from sudoku.com via browser automation.
    2. Parse the JSON into a starting board, solution board, and cage definitions.
    3. Display the starting board and expected solution.
    4. Solve the puzzle from the starting board using the appropriate variant rules.
    5. Display the generated solution and compare it to the expected solution.
    6. Either keep the browser open for inspection or close it automatically.

    Args:
        mode (str): Puzzle difficulty — "easy", "medium", "hard", or "expert".
            Defaults to "expert".
        difficulty (str): Puzzle variant — "classic" or "killer".
            Defaults to "killer".
        keep_open (bool): If True, the browser window remains open after solving
            until manually closed. Useful for debugging. If False, the browser
            is closed automatically. Defaults to False.

    Returns:
        None

    Side Effects:
        - Prints the starting board, expected solution, generated solution,
          and a match/no-match message to stdout.
        - Opens a Firefox browser window (via Playwright) during fetching.
        - Closes the browser or leaves it open depending on ``keep_open``.

    Raises:
        Any exception from ``fetch_puzzle_json`` (e.g., Playwright timeout)
        or ``solve_puzzle`` will propagate uncaught.

    Example:
        >>> asyncio.run(fetch_and_solve(mode="hard", difficulty="classic"))
        Fetching classic hard puzzle...
        ===================================
        Starting Board
        ===================================
        ...
    """
    print(f"Fetching {difficulty} {mode} puzzle...")
    raw_data = await fetch_puzzle_json(mode, difficulty)
    mission_board, solution_board, cages_with_sums = parse_puzzle(raw_data)

    print("===================================")
    print("Starting Board")
    print("===================================")
    print_board(mission_board)
    print("===================================")
    print("Expected Solution")
    print("===================================")
    print_board(solution_board)

    # Solve from the mission board with killer rules and the fetched cages
    success, solved_board = solve_puzzle(board=mission_board, variant="killer", cages=cages_with_sums)
    if success:
        print("===================================")
        print("Generated Solution")
        print("===================================")
        print_board(solved_board)
        # Optional: compare with known solution
        if solved_board == solution_board:
            print("\nSolutions matched!")
        else:
            print("\nSolution didn't match")
    else:
        print("\nNo solution found.")

    if keep_open:
        print("\nBrowser will stay open – close the window when done.")
        await keep_browser_open()
    else:
        await close_browser()
        print("Browser closed automatically.")

if __name__ == "__main__":
    # Run with keep_open=True to debug; set to False for automation.
    asyncio.run(fetch_and_solve(mode="expert", difficulty="killer", keep_open=False))
