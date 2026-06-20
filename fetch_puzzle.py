import asyncio
from playwright.async_api import async_playwright

_browser_context = None

async def fetch_puzzle_json(mode="expert", difficulty="killer"):
    """
    Fetches raw puzzle JSON from sudoku.com via browser automation.

    Launches a persistent Firefox browser context, navigates to the requested
    puzzle page, intercepts the puzzle API response, and returns the raw JSON.
    Trackers (Google Analytics, GTM, DoubleClick) are blocked to reduce
    noise and load time.

    Args:
        mode (str): Difficulty mode — one of "easy", "medium", "hard", or "expert".
            Defaults to "expert".
        difficulty (str): Puzzle variant — "classic" or "killer".
            Defaults to "killer".

    Returns:
        dict: Raw puzzle JSON containing "mission", "solution", and "cages" keys.

    Raises:
        PlaywrightTimeoutError: If the page or API response takes longer than
            60 seconds to load.
        PlaywrightError: If the browser fails to launch or the page crashes.

    Side Effects:
        - Creates/modifies a "./firefox_profile" directory for persistent
          browser state.
        - Opens a visible browser window (headless=False).
        - Stores the browser context in the module-level ``_browser_context``
          variable for later cleanup.

    Example:
        >>> raw = await fetch_puzzle_json(mode="hard", difficulty="classic")
        >>> print(raw["mission"])
        '003000100...'
    """
    global _browser_context
    playwright = await async_playwright().start()
    context = await playwright.firefox.launch_persistent_context(
        user_data_dir="./firefox_profile",
        headless=False,
        viewport={"width": 1280, "height": 800}
    )
    _browser_context = context
    page = context.pages[0] if context.pages else await context.new_page()

    # Optional: block trackers
    async def block_route(route):
        if any(pat in route.request.url for pat in [
            "google-analytics.com", "googletagmanager.com", "doubleclick.net"
        ]):
            await route.abort()
        else:
            await route.continue_()
    await page.route("**/*", block_route)

    url = f"https://sudoku.com/{difficulty}/{mode}/"
    api_url = f"https://sudoku.com/api/v2/{difficulty}/{mode}/app_start"

    async with page.expect_response(lambda r: r.url == api_url) as response_info:
        await page.goto(url, wait_until="load", timeout=60000)

    response = await response_info.value
    json_data = await response.json()
    return json_data

async def keep_browser_open():
    """Blocks the event loop until the browser window is manually closed.

    Useful for debugging or inspecting the puzzle page after solving.
    Prints a message once the browser is closed.

    Returns:
        None

    Side Effects:
        - Blocks the current async task indefinitely until the browser
          context emits a "close" event.

    Note:
        If no browser context exists (e.g., ``fetch_puzzle_json`` was never
        called), prints a warning and returns immediately.
    """
    global _browser_context
    if _browser_context is None:
        print("No browser context.")
        return
    await _browser_context.wait_for_event("close")
    print("Browser closed by user.")

async def close_browser():
    """Closes the browser and cleans up the persistent context.

    Should be called after puzzle fetching is complete to free system
    resources. Safe to call multiple times — subsequent calls are no-ops.

    Returns:
        None

    Side Effects:
        - Closes the Firefox browser window.
        - Sets the module-level ``_browser_context`` to None.
    """
    global _browser_context
    if _browser_context is not None:
        await _browser_context.close()
        _browser_context = None

def flat_string_to_board(s):
    """Converts an 81-character flat string into a 9×9 board of integers.

    The input string is read left-to-right, top-to-bottom. Each character
    must be a digit 0–9, where 0 represents an empty cell.

    Args:
        s (str): An 81-character string representing the puzzle board.

    Returns:
        list[list[int]]: A 9×9 list-of-lists where each element is an int.

    Raises:
        ValueError: If ``s`` is not exactly 81 characters long.
        ValueError: If any character in ``s`` is not a digit 0–9.

    Example:
        >>> flat_string_to_board("123456789" * 9)
        [[1, 2, 3, 4, 5, 6, 7, 8, 9], ...]
    """
    if len(s) != 81:
        raise ValueError(f"Expected 81 characters, got {len(s)}")
    return [[int(ch) for ch in s[i:i+9]] for i in range(0, 81, 9)]

def parse_puzzle(raw_data):
    """Extracts mission board, solution board, and cages with sums from raw API data.

    The raw JSON from sudoku.com contains a flat string for the starting
    board ("mission"), a flat string for the answer key ("solution"), and
    a list of cage index lists ("cages"). This function converts those into
    Python-native structures and precomputes each cage's target sum using
    the solution board.

    Args:
        raw_data (dict): Raw puzzle JSON from ``fetch_puzzle_json``.
            Must contain keys: "mission", "solution", "cages".

    Returns:
        tuple: A 3-tuple of:
            - ``mission_board`` (list[list[int]]): 9×9 starting board.
            - ``solution_board`` (list[list[int]]): 9×9 solution board.
            - ``cages_with_sums`` (list[dict]): Each dict has keys
              ``"cells"`` (list of (row, col) tuples) and ``"sum"`` (int).

    Raises:
        KeyError: If ``raw_data`` is missing any required keys.
        ValueError: If "mission" or "solution" strings are not 81 chars.

    Note:
        Cage sums are derived from the solution board rather than parsed
        from the DOM. This is simpler and avoids fragile HTML scraping, but
        means the function requires the "solution" field to be present.
    """
    mission_board = flat_string_to_board(raw_data["mission"])
    solution_board = flat_string_to_board(raw_data["solution"])
    cages_with_sums = []
    for cage_indices in raw_data["cages"]:
        cells = [divmod(index, 9) for index in cage_indices]
        total = sum(solution_board[r][c] for r, c in cells)
        cages_with_sums.append({"cells": cells, "sum": total})
    return mission_board, solution_board, cages_with_sums