import asyncio
from playwright.async_api import async_playwright

PROFILE_DIR = "./firefox_profile"
URL = "https://sudoku.com/killer/expert/"

async def explore():
    async with async_playwright() as p:
        context = await p.firefox.launch_persistent_context(
            user_data_dir=PROFILE_DIR,
            headless=False,
            viewport={"width": 1280, "height": 800}
        )
        page = context.pages[0] if context.pages else await context.new_page()

        # Block trackers to reduce noise (optional)
        async def block_route(route):
            if any(pat in route.request.url for pat in [
                "google-analytics.com", "googletagmanager.com", "doubleclick.net"
            ]):
                await route.abort()
            else:
                await route.continue_()
        await page.route("**/*", block_route)

        print(f"Navigating to {URL} ...")
        await page.goto(URL, wait_until="load", timeout=60000)

        # ---- Exploration: dump global variables ----
        print("\n--- Dumping window keys that likely relate to the game ---")
        likely_keys = await page.evaluate("""
            () => {
                const keywords = ['game', 'board', 'puzzle', 'sudoku', 'app', 'store', 'state', 'cells', 'grid'];
                const found = {};
                for (const key of Object.keys(window)) {
                    if (keywords.some(k => key.toLowerCase().includes(k))) {
                        found[key] = typeof window[key];
                    }
                }
                return found;
            }
        """)
        for k, v in likely_keys.items():
            print(f"  {k} : {v}")

        # ---- Additional: try to find any method that might set a cell ----
        print("\n--- Searching for methods that contain 'set' or 'fill' or 'value' ---")
        methods = await page.evaluate("""
            () => {
                const results = [];
                for (const key of Object.keys(window)) {
                    try {
                        const obj = window[key];
                        if (obj && typeof obj === 'object') {
                            for (const prop of Object.getOwnPropertyNames(obj)) {
                                if (typeof obj[prop] === 'function' &&
                                    /set|fill|value|cell/i.test(prop)) {
                                    results.push(`${key}.${prop}`);
                                }
                            }
                        }
                    } catch(e) {}
                }
                return results.slice(0, 30);  // limit to avoid spam
            }
        """)
        for m in methods:
            print(f"  {m}")

        # ---- Now, keep browser open for manual investigation ----
        print("\n=== Browser is open. Use DevTools (F12) to explore ===")
        print("=== The script will wait 10 minutes for you to inspect. ===")
        print("=== You can close the browser manually to exit earlier. ===\n")

        # Use a long sleep – or uncomment the line below to use Playwright's pause
        await asyncio.sleep(600)   # 10 minutes
        # await page.pause()       # this opens Playwright's inspector

        await context.close()

if __name__ == "__main__":
    asyncio.run(explore())