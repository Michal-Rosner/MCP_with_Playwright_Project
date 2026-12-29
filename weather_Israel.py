from mcp.server.fastmcp import FastMCP
from playwright.async_api import TimeoutError as PlaywrightTimeout
from playwright.async_api import async_playwright

mcp = FastMCP("weather-Israel")

FORECAST_URL = "https://www.weather2day.co.il/forecast"

playwright_instance = None
browser = None
page = None


@mcp.tool()
async def open_weather_forecast_israel() -> str:
    """Open the browser and navigate to the Israeli weather forecast website."""
    global playwright_instance, browser, page

    if playwright_instance is None:
        playwright_instance = await async_playwright().start()
    if browser is None:
        browser = await playwright_instance.chromium.launch(headless=False)
    if page is None or page.is_closed():
        page = await browser.new_page()

    await page.goto(FORECAST_URL, wait_until="domcontentloaded")
    return f"Opened {FORECAST_URL} successfully."


@mcp.tool()
async def enter_weather_forecast_city_israel(city: str) -> str:
    """Enter the city name into the search field on the weather forecast page."""
    if page is None or page.is_closed():
        return "Error: Browser page is not open. Call open_weather_forecast_israel first."

    try:
        search_input = page.locator("#city_search_forecast")
        await search_input.wait_for(state="visible", timeout=10000)
        await search_input.click()
        await search_input.press_sequentially(city, delay=100)
        return f"Entered city '{city}' into the search field."
    except PlaywrightTimeout:
        return "Error: Timed out waiting for the search input field."

@mcp.tool()
async def select_weather_forecast_city_israel() -> str:
    """Select the first item from the opened cities dropdown list."""
    if page is None or page.is_closed():
        return "Error: Browser page is not open. Call open_weather_forecast_israel first."

    try:
        first_item = page.locator("#city_search_forecastautocomplete-list > *").first
        await first_item.wait_for(state="visible", timeout=10000)
        await first_item.click()
        await page.wait_for_load_state("domcontentloaded")
        return f"Selected the first city from the list. Current URL: {page.url}"
    except PlaywrightTimeout:
        return "Error: Timed out waiting for the city dropdown list."

@mcp.tool()
async def get_weather_forecast_content_israel() -> str:
    """Extract and clean the text content from the current weather forecast page."""
    if page is None or page.is_closed():
        return "Error: Browser page is not open. Call open_weather_forecast_israel first."

    try:
        await page.wait_for_load_state("domcontentloaded", timeout=10000)

        raw_text: str = await page.evaluate(
            """() => {
                const clone = document.body.cloneNode(true);
                const noise = clone.querySelectorAll(
                    'script, style, noscript, iframe, svg, nav, header, footer, form, button'
                );
                noise.forEach(el => el.remove());

                const main = clone.querySelector('main, article, #content') || clone;
                return main.innerText || '';
            }"""
        )

        # ניקוי שורות ריקות ורווחים כפולים
        lines = [line.strip() for line in raw_text.splitlines()]
        clean_text = "\n".join(line for line in lines if line)

        if not clean_text:
            return "Error: No readable text found on the page."

        # הגבלת אורך כדי לא להעמיס על הקונטקסט של המודל
        return clean_text[:6000]
    except PlaywrightTimeout:
        return "Error: Timed out while waiting for the forecast page content to load."
def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()