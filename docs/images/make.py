"""Photograph the running website for the README (needs `python -m flyover serve`).

    python docs/images/make.py

Writes opening.jpg and unrolled.jpg, and web/public/share.jpg, the picture shown when somebody shares the link.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from playwright.async_api import async_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SITE = "http://127.0.0.1:8786"


async def main() -> None:
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
        await page.goto(SITE)
        await page.wait_for_selector(".tags.on")
        await page.wait_for_timeout(2500)
        await page.screenshot(path=HERE / "opening.jpg", type="jpeg", quality=86)
        strip = page.locator(".unroll-scroll").first
        await strip.scroll_into_view_if_needed()
        await page.wait_for_timeout(4200)
        await strip.screenshot(path=HERE / "unrolled.jpg", type="jpeg", quality=86)
        # The picture for shared links: the satellite photo of the deck with the trucks measured in it
        marks = json.loads((ROOT / "docs" / "deck" / "cover.json").read_text())["trucks"]
        k = 1200 / 1920
        tags = "".join(f'<i style="left:{m["x"] * k - 8:.0f}px;top:{m["y"] * k - 38 - 8:.0f}px"></i><b style="left:{m["x"] * k - 40:.0f}px;top:{m["y"] * k - 38 + (-48 if m["up"] else 16):.0f}px">{m["speed"]}</b>' for m in marks)
        card = await browser.new_page(viewport={"width": 1200, "height": 630})
        await card.set_content(f'''<style>body{{margin:0;width:1200px;height:630px;position:relative;overflow:hidden;background:#000;font:600 62px/1.04 Bahnschrift;font-stretch:75%;color:#fff}}
img{{position:absolute;top:-38px;width:1200px}}div{{position:absolute;inset:0;background:linear-gradient(#0000 40%,#0a0c0fee 88%)}}p{{position:absolute;left:54px;bottom:34px;margin:0}}small{{display:block;font:400 25px/1.4 Bahnschrift;margin-top:12px}}
i{{position:absolute;width:12px;height:12px;border:2.5px solid #fff;border-radius:50%}}b{{position:absolute;width:80px;text-align:center;font:700 25px/32px Bahnschrift}}</style><img src="{await picture()}"><div></div>{tags}<p>India has thousands of flyovers.<br>This one is 786 km up<small>FLYOVER: truck speeds on Indian highways, from free satellite photos</small></p>''')
        await card.wait_for_timeout(600)
        await card.screenshot(path=ROOT / "web" / "public" / "share.jpg", type="jpeg", quality=86)
        await browser.close()


async def picture() -> str:
    import base64

    return "data:image/jpeg;base64," + base64.b64encode((ROOT / "docs" / "deck" / "cover-plain.jpg").read_bytes()).decode()


if __name__ == "__main__":
    asyncio.run(main())
