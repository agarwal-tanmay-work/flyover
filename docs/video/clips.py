"""Photograph the running website for the film, frame by frame.

    python -m flyover serve                  in one window
    python docs/video/clips.py               all clips
    python docs/video/clips.py swarm live    only some

Nothing on the website is faked. Its own animations are moved forward by one frame, a picture is taken,
and so on. The live check is a real one on the public website, photographed while it runs.
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path

from playwright.async_api import Browser, Page, async_playwright

HERE = Path(__file__).resolve().parent
CLIPS = HERE / "work" / "clips"
HOME, PUBLIC = "http://127.0.0.1:8786", "https://flyover-india.vercel.app"
FPS = 30
VIEW = {"width": 1280, "height": 720}
LIVE = "Vanageri"

# The website's animations stand still until `step` moves them. So a slow computer films the same as a fast one.
STEPPER = """
window.step = (ms) => {
  for (const a of document.getAnimations()) {
    if (a.filmed === undefined) { a.filmed = 0; a.pause(); }
    a.filmed += ms;
    const end = a.effect ? a.effect.getComputedTiming().endTime : 0;
    if (a.filmed >= end) a.finish(); else a.currentTime = a.filmed;
  }
};
document.startViewTransition = undefined;"""
PLAIN = "html{scrollbar-width:none!important}::-webkit-scrollbar{display:none}.nav,header.nav{transition:none!important}"


def folder(name: str) -> Path:
    out = CLIPS / name
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.jpg"):
        old.unlink()
    return out


async def still_page(browser: Browser, url: str, wait: str, settle: float = 2.5, scale: float = 2) -> Page:
    """A page whose clock only moves when we say so."""
    context = await browser.new_context(viewport=VIEW, device_scale_factor=scale)
    await context.add_init_script(STEPPER)
    page = await context.new_page()
    await page.clock.install(time=time.time())
    await page.goto(url)
    await page.wait_for_selector(wait, state="attached")
    await page.add_style_tag(content=PLAIN)
    await page.wait_for_timeout(700)
    await page.clock.pause_at(time.time() + 5)
    tool = await context.new_cdp_session(page)
    await tool.send("Animation.enable")
    await tool.send("Animation.setPlaybackRate", {"playbackRate": 0})
    await run(page, settle)
    return page


async def run(page: Page, seconds: float) -> None:
    for _ in range(round(seconds * 10)):
        await page.clock.run_for(100)
        await page.evaluate("step(100)")
        await asyncio.sleep(0.01)


async def shoot(page: Page, out: Path, seconds: float, before=None) -> None:
    for n in range(round(seconds * FPS)):
        if before:
            await before(n / FPS)
        await page.clock.run_for(round(1000 / FPS))
        await page.evaluate(f"step({1000 / FPS})")
        await page.screenshot(path=out / f"{n:04d}.jpg", type="jpeg", quality=92, scale="device")


async def top(page: Page, selector: str) -> float:
    return await page.evaluate("(s) => document.querySelector(s).getBoundingClientRect().top + scrollY", selector)


async def swarm(browser: Browser) -> None:
    """Every truck on the expressway falls into place."""
    page = await still_page(browser, f"{HOME}/", ".swarm:not(.mini) canvas")
    y = await top(page, ".swarm:not(.mini)")
    await page.evaluate("(y) => window.scrollTo(0, y)", y - 100)
    await shoot(page, folder("swarm"), 4.6)


async def unroll(browser: Browser) -> None:
    """The highway from above, with the speed on every kilometre."""
    page = await still_page(browser, f"{HOME}/", ".unroll-scroll img")
    y = await top(page, ".unroll-scroll")
    await page.evaluate("(y) => window.scrollTo(0, y)", y - 130)
    await shoot(page, folder("unroll"), 5.2)


async def stills(browser: Browser) -> None:
    """The one-page brief, the brake test and the road sensors, each as one sharp picture."""
    page = await browser.new_page(viewport={"width": 1280, "height": 1500}, device_scale_factor=2)
    out = folder("stills")
    await page.goto(f"{HOME}/roads/nh52-solapur/brief")
    await page.wait_for_selector(".paper h1")
    await page.wait_for_timeout(900)
    await page.locator(".paper").screenshot(path=out / "brief.jpg", type="jpeg", quality=93)
    await page.goto(f"{HOME}/proof")
    await page.wait_for_selector(".chart")
    for name, nth in (("sensors", 0), ("brakes", 1)):
        chart = page.locator(".chart").nth(nth)
        await chart.scroll_into_view_if_needed()
        await page.wait_for_timeout(1500)
        await chart.screenshot(path=out / f"{name}.jpg", type="jpeg", quality=94)
    await page.close()


async def live(browser: Browser) -> None:
    """A real check on the public website, from the first letter to the result."""
    out = folder("live")
    page = await browser.new_page(viewport=VIEW, device_scale_factor=1.5)
    await page.goto(f"{PUBLIC}/check")
    await page.wait_for_selector("#place-0")
    await page.add_style_tag(content=PLAIN)
    await page.wait_for_timeout(1500)
    shots: list[dict] = []

    async def shot(kind: str, at: float) -> None:
        path = out / f"{len(shots):04d}.jpg"
        await page.screenshot(path=path, type="jpeg", quality=92, scale="device")
        shots.append({"kind": kind, "at": round(at, 2)})

    await shot("type", 0)
    await page.click("#place-0")
    for i, letter in enumerate(LIVE, start=1):
        await page.keyboard.type(letter)
        await page.wait_for_timeout(120)
        await shot("type", i)
    await page.keyboard.press("Enter")
    await page.wait_for_timeout(250)
    await shot("chosen", 0)
    button = await page.locator("form button.btn").bounding_box()
    begun = time.time()
    await page.click("form button.btn")
    await page.wait_for_url("**/check?id=*", timeout=60000)
    while await page.locator(".progress").count():
        await shot("run", time.time() - begun)
        if time.time() - begun > 200:
            raise RuntimeError("The live check did not finish.")
    took = time.time() - begun
    await page.wait_for_selector(".facts")
    await page.wait_for_timeout(1600)
    await shot("result", took)
    words = (await page.locator(".facts").inner_text()).replace("\n", " ")
    y = await top(page, ".swarm")
    for n in range(75):  # down to the chart, while the dots fall
        part = min(1, n / 24)
        await page.evaluate("(y) => window.scrollTo(0, y)", (y - 150) * (1 - (1 - part) ** 3))
        await page.wait_for_timeout(16)
        await shot("chart", n)
    (out / "live.json").write_text(json.dumps({"seconds": round(took, 1), "facts": words, "button": button, "shots": shots}, indent=1), encoding="utf-8")
    print(f"live check: {took:.1f} s, {len(shots)} pictures. {words}", flush=True)
    await page.close()


ALL = {"swarm": swarm, "unroll": unroll, "stills": stills, "live": live}


async def main() -> None:
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--disable-lcd-text"])
        for name in sys.argv[1:] or ALL:
            begun = time.time()
            await ALL[name](browser)
            print(f"{name}: {len(list((CLIPS / name).glob('*.jpg')))} pictures in {time.time() - begun:.0f} s", flush=True)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
