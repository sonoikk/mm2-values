import re
from pathlib import Path
import requests
from bs4 import BeautifulSoup

URL = "https://supremevalues.com"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}

KNOWN_ANCIENTS = {
    "harvester",
    "icepiercer",
    "bat",
    "icebreaker",
    "logchopper",
    "icewing",
    "hallowscythe",
}


def lua_str(s: str) -> str:
    escaped = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{escaped}"'


def parse_int(text: str, default: int = 0) -> int:
    m = re.search(r"-?\d[\d,]*", text or "")
    if not m:
        return default
    return int(m.group(0).replace(",", ""))


def detect_category(card, item_name: str) -> str:
    # Check nearby section headings or data attributes if present
    for attr in ("data-category", "data-rarity", "data-type"):
        val = (card.get(attr) or "").lower()
        if "ancient" in val:
            return "Ancients"
        if "vintage" in val:
            return "Vintages"
        if "godly" in val:
            return "Godlies"

    parent_section = card.find_parent(["section", "div"])
    if parent_section:
        heading = parent_section.find(["h1", "h2", "h3"])
        if heading:
            htext = heading.get_text(" ", strip=True).lower()
            if "ancient" in htext:
                return "Ancients"
            if "vintage" in htext:
                return "Vintages"

    if item_name.strip().lower() in KNOWN_ANCIENTS:
        return "Ancients"

    return "Godlies"


def scrape_supreme() -> dict[str, dict[str, dict]]:
    resp = requests.get(URL, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    data = {
        "Godlies": {},
        "Ancients": {},
        "Vintages": {},
    }

    # Update ".item-card" and name selectors if Supreme uses different classes
    for card in soup.select(".item-card"):
        name_el = card.select_one(".item-name, h3, h4")
        if not name_el:
            continue

        name = name_el.get_text(strip=True)
        if not name:
            continue

        raw_text = card.get_text("\n", strip=True)

        value = parse_int(raw_text, 0)
        demand_match = re.search(r"Demand\s*[:\-]?\s*(\d+)", raw_text, re.I)
        rarity_match = re.search(r"Rarity\s*[:\-]?\s*(\d+)", raw_text, re.I)
        range_match = re.search(r"Range\s*[:\-]?\s*([^\n]+)", raw_text, re.I)
        stab_match = re.search(r"Stability\s*[:\-]?\s*([^\n]+)", raw_text, re.I)
        chg_match = re.search(r"Change\s*[:\-]?\s*([+\-]?\d+)", raw_text, re.I)

        category = detect_category(card, name)

        data[category][name] = {
            "Value": value,
            "Range": range_match.group(1).strip() if range_match else "N/A",
            "Stability": stab_match.group(1).strip() if stab_match else "Stable",
            "Demand": parse_int(demand_match.group(1), 1) if demand_match else 1,
            "Rarity": parse_int(rarity_match.group(1), 1) if rarity_match else 1,
            "Change": chg_match.group(1).strip() if chg_match else "0",
        }

    return data


def write_values_lua(data: dict, out_path: Path) -> None:
    lines = ["local Values = {"]
    for section in ("Godlies", "Ancients", "Vintages"):
        lines.append(f"    {section} = {{")
        for item_name, stats in data.get(section, {}).items():
            lines.append(f"        [{lua_str(item_name)}] = {{")
            lines.append(f"            Value = {stats['Value']},")
            lines.append(f"            Range = {lua_str(stats['Range'])},")
            lines.append(f"            Stability = {lua_str(stats['Stability'])},")
            lines.append(f"            Demand = {stats['Demand']},")
            lines.append(f"            Rarity = {stats['Rarity']},")
            lines.append(f"            Change = {lua_str(stats['Change'])},")
            lines.append("        },")
        lines.append("    },")
    lines.append("}")
    lines.append("")
    lines.append("return Values")
    lines.append("")
    out_path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    scraped = scrape_supreme()
    total_items = sum(len(scraped[sec]) for sec in ("Godlies", "Ancients", "Vintages"))
    if total_items == 0:
        raise RuntimeError("0 items parsed — check CSS selectors or whether the page needs JS/API.")
    write_values_lua(scraped, Path("values.lua"))
    print(f"Wrote {total_items} items to values.lua")
    
