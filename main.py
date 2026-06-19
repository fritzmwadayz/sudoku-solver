import asyncio
from solver import solve_puzzle, print_board
from fetch_puzzle import fetch_puzzle_json, parse_puzzle, close_browser, keep_browser_open

async def fetch_and_solve(mode="expert", difficulty="killer", keep_open=False):
    """Fetch a puzzle, solve it, and optionally keep the browser open."""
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
