"""
Block 1: Homepage check.
Detects collections by grouping event links using the
item_list_id / item_list_name query parameters embedded in each link's href.
"""

import time
from urllib.parse import urlparse, parse_qs, unquote_plus
from typing import Optional
from .models import HomepageResult, Collection, EventSummary, Status
import config as _cfg


# ─── URL helpers ──────────────────────────────────────────────────────────────

def clean_url(url: str) -> str:
    """Strip tracking query params, keep only the path."""
    try:
        p = urlparse(url)
        return f"{p.scheme}://{p.netloc}{p.path}".rstrip('/')
    except Exception:
        return url


def _collection_info(url: str) -> tuple:
    """
    Parse item_list_id and item_list_name from a link URL.
    Returns (list_id, list_name, index) or ('', '', 0) if not present.
    """
    try:
        params = parse_qs(urlparse(url).query)
        list_id   = params.get('item_list_id',   [''])[0]
        list_name = params.get('item_list_name', [''])[0]
        index     = int(params.get('index', ['0'])[0])
        return list_id, list_name, index
    except Exception:
        return '', '', 0


def _name_from_url(url: str) -> str:
    """
    Best-effort event name from a URL.
    Tries promotion_name param first, then cleans up the URL slug.
    """
    try:
        params = parse_qs(urlparse(url).query)
        promo = params.get('promotion_name', [''])[0]
        if promo:
            return unquote_plus(promo)
    except Exception:
        pass
    # Fall back to slug
    try:
        slug = urlparse(url).path.rstrip('/').split('/')[-1]
        slug = slug.replace('-kg', '').replace('-kz', '')
        return slug.replace('-', ' ').title()
    except Exception:
        return url


def _is_real_text(t) -> bool:
    """Check if text is real content (not None/empty/literal 'None' from Scrapling)."""
    if not t:
        return False
    s = str(t).strip()
    return len(s) > 1 and s != 'None'


def _get_link_text(el) -> str:
    """Try to get visible event name text from a link element."""
    # Try the known React class pattern for event titles first
    for sel in ["[class*='eventTitle']", "[class*='EventTitle']",
                "[class*='event-title']", "[class*='CardTitle']",
                "[class*='card-title']", "[class*='title']"]:
        try:
            child = el.css_first(sel)
            if child:
                t = str(child.text or '').strip()
                if _is_real_text(t):
                    return t
        except Exception:
            continue
    # Try heading tags
    for sel in ["h3", "h4", "h2"]:
        try:
            child = el.css_first(sel)
            if child:
                t = str(child.text or '').strip()
                if _is_real_text(t):
                    return t
        except Exception:
            continue
    # Try get_all_text and take the first meaningful chunk
    try:
        all_text = el.get_all_text('\n')
        if all_text:
            for line in all_text.split('\n'):
                line = line.strip()
                if _is_real_text(line) and len(line) > 2:
                    # Skip lines that are just numbers, dates, or "Подробнее"/"Купить"
                    if line.isdigit() or line in ('Подробнее', 'Купить билет', 'Купить', 'None'):
                        continue
                    return line
    except Exception:
        pass
    return ''


# ─── main scrape ──────────────────────────────────────────────────────────────

def scrape_homepage(fetcher, url: str, headless: bool) -> tuple:
    t = time.perf_counter()
    try:
        page = fetcher.fetch(url, headless=headless, network_idle=True)
    except Exception as e:
        result = HomepageResult(
            status=Status.FAIL, url=url, collections=[],
            duration_ms=(time.perf_counter() - t) * 1000, error=str(e),
        )
        return result, None

    ms = (time.perf_counter() - t) * 1000

    final_url = str(getattr(page, 'url', url))
    if 'queue.' in final_url:
        result = HomepageResult(
            status=Status.FAIL, url=url, collections=[], duration_ms=ms,
            error=f"перенаправлен в очередь: {final_url}",
        )
        return result, None

    collections = _extract_collections(page)
    _apply_hidden_counts(page, collections)
    status = Status.PASS if collections else Status.WARN
    result = HomepageResult(
        status=status, url=url, collections=collections, duration_ms=ms,
        error="коллекции не обнаружены" if not collections else None,
    )
    return result, page


def _extract_collections(page) -> list[Collection]:
    """
    Group all event links on the page by their item_list_id URL parameter.
    Each unique item_list_id is one collection.
    Links without item_list_id (sliders/banners) are grouped as "Слайдер".
    """
    # Collect all event links
    try:
        all_links = page.css("a[href*='/event']") or []
    except Exception:
        return []

    # Group by item_list_id, preserving order of first appearance
    groups: dict[str, dict] = {}  # list_id → {name, events: [(index, EventSummary)]}

    for link in all_links:
        try:
            raw_href = (link.attrib.get('href') or '').strip()
            if not raw_href:
                continue
            full_url = raw_href if raw_href.startswith('http') else f"{_cfg.BASE_URL}{raw_href}"
            list_id, list_name_raw, index = _collection_info(full_url)

            # Skip links without collection info (sliders/promos go to a separate group)
            group_key = list_id if list_id else '__slider__'
            if group_key not in groups:
                if list_id:
                    name = unquote_plus(list_name_raw) if list_name_raw else list_id.replace('-', ' ').title()
                else:
                    name = 'Слайдер / Промо'
                groups[group_key] = {'name': name, 'events': []}

            clean = clean_url(full_url)
            # Deduplicate within group
            existing_urls = {e.url for _, e in groups[group_key]['events']}
            if clean in existing_urls:
                continue

            # Get event name
            ev_name = _get_link_text(link) or _name_from_url(full_url)
            groups[group_key]['events'].append((index, EventSummary(name=ev_name, url=clean)))
        except Exception:
            continue

    # Build Collection objects, sort events by index within each group
    collections = []
    for group in groups.values():
        sorted_events = [e for _, e in sorted(group['events'], key=lambda x: x[0])]
        if not sorted_events:
            continue
        collections.append(Collection(
            name=group['name'],
            visible_count=len(sorted_events),
            total_count=len(sorted_events),
            events=sorted_events,
        ))

    return collections


def _apply_hidden_counts(page, collections: list) -> None:
    """
    Find "Еще N" / "ЕЩЕ N" badges on the page and add hidden event counts
    to the matching collections. The badge text is in a <span> whose parent
    also contains the collection title (e.g. "Популярное Еще 8").
    """
    # Find all "Еще N" elements
    badges = []
    for sel in ["span", "a", "button"]:
        try:
            for el in page.css(sel) or []:
                text = str(el.text or '').strip()
                m = re.match(r'^[Ее]ще\s+(\d+)$', text, re.IGNORECASE)
                if not m:
                    continue
                hidden = int(m.group(1))
                # Get parent text to find which collection this belongs to
                try:
                    parent = el.parent
                    if parent:
                        parent_text = (parent.get_all_text(' ') or '').replace('None', '').strip()
                        badges.append((hidden, parent_text.upper()))
                except Exception:
                    pass
        except Exception:
            continue

    # Match badges to collections by name
    for hidden, parent_text in badges:
        for col in collections:
            if col.name.upper() in parent_text:
                col.total_count = col.visible_count + hidden
                break
