"""
Block 2: Category checks.
For each category tab: event count + full list of events with names and clean links.
"""

import time
from urllib.parse import urlparse
from .models import CategoryResult, EventSummary, Status
from .block1_homepage import clean_url, _name_from_url, _get_link_text
import config as _cfg


def find_category_links(page, base_url: str) -> list[dict]:
    """Extract category tab links from the homepage navigation."""
    selectors = [
        "nav a[href*='/bishkek/']",
        ".categories a", ".category-nav a",
        "[class*='categor'] a", "[class*='Category'] a",
        "header a[href*='/bishkek/']",
        # Direct known paths as fallbacks
        "a[href*='/bishkek/cinema']",
        "a[href*='/bishkek/concert']",
        "a[href*='/bishkek/theatre']",
        "a[href*='/bishkek/sport']",
        "a[href*='/bishkek/children']",
        "a[href*='/bishkek/stand']",
        "a[href*='/bishkek/museum']",
        "a[href*='/bishkek/master']",
        "a[href*='/bishkek/entertain']",
    ]
    seen = set()
    result = []
    for sel in selectors:
        try:
            for link in page.css(sel):
                raw = (link.attrib.get('href') or '').strip()
                if not raw:
                    continue
                href = raw if raw.startswith('http') else f"{_cfg.BASE_URL}{raw}"
                href = clean_url(href)
                name = (link.text or '').strip()

                if not name or '/bishkek/' not in href:
                    continue
                if href.rstrip('/') in (base_url.rstrip('/'), _cfg.BASE_URL.rstrip('/')):
                    continue
                if href not in seen:
                    seen.add(href)
                    result.append({'name': name, 'url': href})
        except Exception:
            continue
    return result[:12]


def check_category(fetcher, category: dict, headless: bool, max_retries: int = 1) -> CategoryResult:
    """Check a category page. Retries once on timeout."""
    for attempt in range(max_retries + 1):
        result = _fetch_category(fetcher, category, headless)
        if result.status != Status.FAIL:
            return result
        # Retry only on timeout errors
        is_timeout = 'timeout' in (result.error or '').lower()
        if is_timeout and attempt < max_retries:
            print(f"      ↳ таймаут, повтор...", flush=True)
            continue
        return result
    return result


def _fetch_category(fetcher, category: dict, headless: bool) -> CategoryResult:
    t = time.perf_counter()
    try:
        page = fetcher.fetch(category['url'], headless=headless, network_idle=True)
    except Exception as e:
        return CategoryResult(
            name=category['name'], url=category['url'],
            status=Status.FAIL, event_count=0, events=[],
            duration_ms=(time.perf_counter() - t) * 1000, error=str(e),
        )

    ms = (time.perf_counter() - t) * 1000
    events = _collect_events(page)

    # Check for explicit "no events" text
    no_events = False
    try:
        content = (page.get_all_text('') or '').lower()
        no_events = any(t in content for t in [
            "нет мероприятий", "нет событий", "ничего не найдено", "no events",
        ])
    except Exception:
        pass

    if not events or no_events:
        return CategoryResult(
            name=category['name'], url=category['url'],
            status=Status.FAIL, event_count=0, events=[],
            duration_ms=ms, error="нет мероприятий в категории",
        )

    return CategoryResult(
        name=category['name'], url=category['url'],
        status=Status.PASS, event_count=len(events), events=events,
        duration_ms=ms,
    )


def _collect_events(page) -> list[EventSummary]:
    """Collect event names + clean links from a category page."""
    events = []
    seen = set()
    try:
        for link in page.css("a[href*='/event']") or []:
            raw = (link.attrib.get('href') or '').strip()
            if not raw:
                continue
            full = raw if raw.startswith('http') else f"{_cfg.BASE_URL}{raw}"
            href = clean_url(full)
            if not href or href in seen:
                continue
            seen.add(href)

            # Get name: try DOM text first, then URL-based fallback
            name = _get_link_text(link)
            if not name:
                name = _name_from_url(full)

            events.append(EventSummary(name=name, url=href))
    except Exception:
        pass
    return events
