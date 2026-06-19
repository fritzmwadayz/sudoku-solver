import asyncio
from playwright.async_api import async_playwright

_browser_context = None

async def fetch_puzzle_json(mode="expert", difficulty="killer"):
    """Fetches raw puzzle JSON."""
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
    """Blocks until the browser window is manually closed."""
    global _browser_context
    if _browser_context is None:
        print("No browser context.")
        return
    await _browser_context.wait_for_event("close")
    print("Browser closed by user.")

async def close_browser():
    """Closes the browser."""
    global _browser_context
    if _browser_context is not None:
        await _browser_context.close()
        _browser_context = None

def flat_string_to_board(s):
    """Convert 81‑char string to 9×9 list of ints."""
    return [[int(ch) for ch in s[i:i+9]] for i in range(0, 81, 9)]

def parse_puzzle(raw_data):
    """Extract mission board, solution board, and cages with sums."""
    mission_board = flat_string_to_board(raw_data["mission"])
    solution_board = flat_string_to_board(raw_data["solution"])
    cages_with_sums = []
    for cage_indices in raw_data["cages"]:
        cells = [divmod(index, 9) for index in cage_indices]
        total = sum(solution_board[r][c] for r, c in cells)
        cages_with_sums.append({"cells": cells, "sum": total})
    return mission_board, solution_board, cages_with_sums