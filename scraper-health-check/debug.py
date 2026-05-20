"""Quick debug: fetch one event page and dump text/structure info."""
import config
from scrapling.fetchers import StealthyFetcher

fetcher = StealthyFetcher(auto_match=False)

# Debug 1: Homepage — check what text event links have
print("=== HOMEPAGE: first 3 event links ===")
page = fetcher.fetch(config.TARGET_URL, headless=config.HEADLESS, network_idle=True)

links = page.css("a[href*='/event']") or []
for i, link in enumerate(links[:3]):
    href = link.attrib.get('href', '')
    text_direct = repr(link.text)
    # Try get_all_text
    try:
        text_all = repr(link.get_all_text(' '))
    except Exception as e:
        text_all = f"get_all_text error: {e}"
    # Try children
    children = []
    for tag in ['h3', 'h4', 'h2', 'p', 'span', 'div']:
        try:
            for ch in link.css(tag) or []:
                ch_text = repr(ch.text)
                ch_class = ch.attrib.get('class', '')
                children.append(f"  <{tag} class='{ch_class}'> text={ch_text}")
        except Exception:
            pass

    print(f"\n[{i}] href: {href[:80]}...")
    print(f"  .text = {text_direct}")
    print(f"  .get_all_text = {text_all}")
    if children:
        print(f"  children:")
        for c in children[:10]:
            print(f"    {c}")

# Debug 2: Event page — dump text around dates/sessions/prices
# Set EVENT_URL to a real event page URL you want to debug
EVENT_URL = config.TARGET_URL + "/event/example-event"
print(f"\n\n=== EVENT PAGE: {EVENT_URL} ===")
epage = fetcher.fetch(EVENT_URL, headless=config.HEADLESS, network_idle=True)

title_el = epage.css_first('h1')
print(f"h1.text = {repr(title_el.text if title_el else None)}")

# Get full page text and search for date/price patterns
try:
    full_text = epage.get_all_text('\n')
    # Print lines containing digits (likely dates/prices)
    lines = [l.strip() for l in full_text.split('\n') if l.strip()]
    print(f"\nTotal text lines: {len(lines)}")
    print("\nLines with digits (likely dates/prices):")
    import re
    for line in lines:
        if re.search(r'\d', line) and len(line) < 120:
            print(f"  | {line}")
except Exception as e:
    print(f"get_all_text error: {e}")

# Also dump relevant-looking elements
print("\nElements with class containing 'date', 'time', 'price', 'session':")
for keyword in ['date', 'time', 'price', 'session', 'Date', 'Time', 'Price', 'Session', 'buy', 'Buy']:
    try:
        els = epage.css(f"[class*='{keyword}']") or []
        for el in els[:3]:
            print(f"  [{keyword}] <{el.tag} class='{el.attrib.get('class','')}'>  text={repr(el.text)[:80]}")
    except Exception:
        pass
