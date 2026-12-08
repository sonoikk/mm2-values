import re
import sys
from bs4 import BeautifulSoup

try:
    import cloudscraper
    scraper = cloudscraper.create_scraper(
        browser={"browser": "chrome", "platform": "windows", "desktop": True}
    )
except ImportError:
    import requests
    scraper = requests.Session()
    scraper.headers.update({
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://supremevaluelist.com/",
    })

URLS = [
    "https://supremevaluelist.com/mm2/godlies",
    "https://supremevaluelist.com/mm2/ancients",
    "https://supremevaluelist.com/mm2/vintages",
    "https://supremevaluelist.com/mm2/chromas",
    "https://supremevaluelist.com/mm2/sets",
    "https://supremevaluelist.com/mm2/misc",
]


def parse_number(text):
    if not text:
        return None
    cleaned = text.replace(",", "").strip()
    match = re.search(r"(\d+(?:\.\d+)?)", cleaned)
    if not match:
        return None
    val = float(match.group(1))
    if "k" in cleaned.lower():
        val *= 1000
    return int(val) if val.is_integer() else val


def extract_items_from_html(html, category):
    soup = BeautifulSoup(html, "html.parser")
    items = {}

    cards = soup.select(".item-card, .item, [class*='item-box'], [class*='card']")
    for card in cards:
        name_el = card.select_one(
            ".item-name, .name, h2, h3, h4, .title, [class*='name']"
        )
        val_el = card.select_one(
            ".item-value, .value, .val, .price, [class*='value'], [class*='val']"
        )

        name = name_el.get_text(" ", strip=True) if name_el else ""
        val_text = val_el.get_text(" ", strip=True) if val_el else ""

        if not name or not val_text:
            lines = [line.strip() for line in card.get_text("\n").splitlines() if line.strip()]
            if len(lines) >= 2:
                name = name or lines[0]
                val_text = val_text or lines[1]

        value = parse_number(val_text)
        if name and value is not None and len(name) < 80:
            items[name] = {"value": value, "category": category}

    return items


def main():
    all_items = {}

    for url in URLS:
        category = url.rstrip("/").split("/")[-1].capitalize()
        try:
            resp = scraper.get(url, timeout=20)
            print(f"[{category}] GET {url} -> status {resp.status_code}")
            if resp.status_code != 200:
                continue
            parsed = extract_items_from_html(resp.text, category)
            print(f"[{category}] parsed {len(parsed)} items")
            all_items.update(parsed)
        except Exception as exc:
            print(f"[{category}] request error: {exc}")

    print(f"Total items parsed: {len(all_items)}")
    if not all_items:
        print("ERROR: No items could be parsed from Supreme Values.")
        sys.exit(1)

    lua_lines = [
        "-- Auto-generated values.lua",
        "return {",
    ]
    for name in sorted(all_items.keys()):
        entry = all_items[name]
        safe_name = name.replace("\\", "\\\\").replace('"', '\\"')
        safe_cat = entry["category"].replace("\\", "\\\\").replace('"', '\\"')
        lua_lines.append(
            f'    ["{safe_name}"] = {{ Value = {entry["value"]}, Category = "{safe_cat}" }},'
        )
    lua_lines.append("}")

    with open("values.lua", "w", encoding="utf-8") as f:
        f.write("\n".join(lua_lines) + "\n")

    print(f"Wrote {len(all_items)} items to values.lua")


if __name__ == "__main__":
    main()
    
