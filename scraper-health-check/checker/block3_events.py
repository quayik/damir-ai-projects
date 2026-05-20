"""
Block 3: Specific event URL checks.
Reads event_urls.txt and for each URL verifies the page is live,
extracts the event title, and lists available sessions with date/time and price.
"""

import os
import re
import time
from .models import EventCheckResult, SessionInfo, Status
from .block1_homepage import clean_url
import config as _cfg


def load_event_urls(filepath: str) -> list[str]:
    """Read URLs from event_urls.txt, skipping comments and blank lines."""
    if not os.path.exists(filepath):
        return []
    urls = []
    with open(filepath, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                urls.append(line)
    return urls


def _page_text(page) -> str:
    """Get all visible text from the page, trying multiple approaches."""
    try:
        t = page.get_all_text(' ')
        if t and t.strip():
            return t
    except Exception:
        pass
    try:
        return page.html or ''
    except Exception:
        return ''


def _extract_title(page) -> str:
    """Get the event title from the page."""
    for sel in ['h1', "[class*='EventTitle']", "[class*='event-title']",
                "[class*='Title']", ".event-name", ".page-title"]:
        try:
            el = page.css_first(sel)
            if el:
                t = str(el.text or '').strip()
                if t and t != 'None' and len(t) > 2:
                    return t
        except Exception:
            continue
    # Fall back to <title> tag, stripping site name
    try:
        el = page.css_first('title')
        if el:
            t = str(el.text or '').strip()
            if t and t != 'None':
                t = re.sub(r'\s*[–—|]\s*.+$', '', t).strip()
                if t:
                    return t
    except Exception:
        pass
    return ''


def _extract_sessions(page) -> list[SessionInfo]:
    """
    Extract session info using the actual React DOM structure.
    The site uses components like Date_day, Date_dateText, PriceColumn, TicketsList, etc.
    Falls back to regex on page text.
    """

    # ── Strategy 1: DOM-based extraction using known React class patterns ─────
    sessions = _extract_sessions_from_dom(page)
    if sessions:
        return sessions

    # ── Strategy 2: Regex on full page text ───────────────────────────────────
    return _extract_sessions_from_text(page)


def _is_real(t) -> bool:
    """Check if text from Scrapling is real content."""
    if not t:
        return False
    s = str(t).strip()
    return s and s != 'None'


def _extract_sessions_from_dom(page) -> list[SessionInfo]:
    """
    Use the site's React component class names to extract date and price.
    Date wrappers contain children: day number, month text, weekday.
    get_all_text(' ') on the wrapper gives e.g. "17 мая вс".
    """
    WEEKDAYS = {'пн', 'вт', 'ср', 'чт', 'пт', 'сб', 'вс'}

    # ── Find date wrappers ────────────────────────────────────────────────────
    date_els = []
    for sel in ["[class*='dateWrapper']", "[class*='DateWrapper']",
                "[class*='Date_date']", "[class*='session-date']"]:
        try:
            found = page.css(sel)
            if found:
                date_els = found
                break
        except Exception:
            continue

    # ── Extract date strings from wrappers ────────────────────────────────────
    date_strings = []
    for date_el in date_els:
        try:
            raw = date_el.get_all_text(' ') or ''
            # Filter out "None" and weekday abbreviations, keep day+month
            parts = [p for p in raw.split()
                     if p.strip() and p.strip() != 'None' and p.strip().lower() not in WEEKDAYS]
            dt = ' '.join(parts).strip()
            if dt and re.search(r'\d', dt):
                date_strings.append(dt)
        except Exception:
            continue

    # Deduplicate while preserving order
    date_strings = list(dict.fromkeys(date_strings))

    # ── Find time(s) on the page ──────────────────────────────────────────────
    text = _page_text(page)
    time_matches = []
    for m in re.finditer(r'\b(\d{1,2}:\d{2})\b', text):
        t = m.group(1)
        h, mi = int(t.split(':')[0]), int(t.split(':')[1])
        if 0 <= h <= 23 and 0 <= mi <= 59:
            if t not in time_matches:
                time_matches.append(t)

    # ── Find prices ───────────────────────────────────────────────────────────
    prices = _extract_all_prices(page)

    if not date_strings:
        return []

    # ── Build sessions ────────────────────────────────────────────────────────
    sessions = []
    for i, dt in enumerate(date_strings[:10]):
        # Append time if not already in the date string
        if not re.search(r'\d{1,2}:\d{2}', dt):
            if i < len(time_matches):
                dt += f', {time_matches[i]}'
            elif time_matches:
                dt += f', {time_matches[0]}'

        price = prices[i] if i < len(prices) else (prices[0] if prices else '—')
        sessions.append(SessionInfo(date_time=dt, price=price))

    return sessions


def _extract_all_prices(page) -> list[str]:
    """Extract price strings from DOM elements."""
    prices = []
    for sel in ["[class*='TicketsList_minPrice']", "[class*='PriceColumn']",
                "[class*='priceColumn']", "[class*='minPrice']",
                "[class*='BuyButton'] [class*='price']",
                "[class*='SuperApp'] [class*='Price']"]:
        try:
            for el in page.css(sel) or []:
                try:
                    t = el.get_all_text(' ') if hasattr(el, 'get_all_text') else str(el.text or '')
                    t = t.replace('\xa0', ' ').replace('None', '').strip()
                    if t and re.search(r'\d', t):
                        prices.append(t)
                except Exception:
                    continue
            if prices:
                break
        except Exception:
            continue
    return prices


def _extract_sessions_from_text(page) -> list[SessionInfo]:
    """Fallback: extract from full page text using regex."""
    text = _page_text(page).replace('\xa0', ' ')
    if not text:
        return []

    MONTHS = (
        r'(?:января|февраля|марта|апреля|мая|июня|'
        r'июля|августа|сентября|октября|ноября|декабря|'
        r'янв|фев|мар|апр|мая|июн|июл|авг|сен|окт|ноя|дек)'
    )

    # Try combined "date + time" patterns first
    combined = re.findall(
        rf'\d{{1,2}}\s+{MONTHS}[.,]?\s*\d{{2}}:\d{{2}}',
        text, re.IGNORECASE
    )
    if not combined:
        # Try date and time separately
        date_m = re.search(rf'(\d{{1,2}}\s+{MONTHS})', text, re.IGNORECASE)
        time_m = re.search(r'\b(\d{1,2}:\d{2})\b', text)
        if date_m:
            dt = date_m.group(0).strip()
            if time_m:
                dt += f', {time_m.group(1)}'
            combined = [dt]

    # Find prices
    prices = re.findall(
        r'от\s+[\d\s\xa0]+\s*(?:KGS|₸|тенге|сом|⊆)',
        text, re.IGNORECASE
    )
    prices = [p.replace('\xa0', ' ').strip() for p in prices]

    if not combined:
        return []

    sessions = []
    for i, dt in enumerate(list(dict.fromkeys(combined))[:10]):
        price = prices[i] if i < len(prices) else (prices[0] if prices else '—')
        sessions.append(SessionInfo(date_time=dt.strip(), price=price))
    return sessions


def _is_404(page, url: str) -> bool:
    """Heuristic: detect if the page is a 404 or redirect-to-homepage."""
    final_url = str(getattr(page, 'url', url)).rstrip('/')
    if final_url in (_cfg.BASE_URL.rstrip('/'), _cfg.TARGET_URL.rstrip('/')):
        return True
    try:
        content = _page_text(page).lower()
        if any(t in content for t in ['404', 'страница не найдена', 'не существует', 'not found']):
            return True
    except Exception:
        pass
    return False


def check_event(fetcher, url: str, headless: bool) -> EventCheckResult:
    t = time.perf_counter()
    try:
        page = fetcher.fetch(url, headless=headless, network_idle=True)
    except Exception as e:
        return EventCheckResult(
            url=clean_url(url), status=Status.FAIL, title='',
            sessions=[], error=str(e),
            duration_ms=(time.perf_counter() - t) * 1000,
        )

    ms = (time.perf_counter() - t) * 1000

    if _is_404(page, url):
        return EventCheckResult(
            url=clean_url(url), status=Status.FAIL, title='',
            sessions=[], error='страница не найдена (404)',
            duration_ms=ms,
        )

    title    = _extract_title(page)
    sessions = _extract_sessions(page)

    if not sessions:
        return EventCheckResult(
            url=clean_url(url), status=Status.WARN, title=title,
            sessions=[], error='сеансы не найдены — билеты могут быть недоступны',
            duration_ms=ms,
        )

    return EventCheckResult(
        url=clean_url(url), status=Status.PASS, title=title,
        sessions=sessions, duration_ms=ms,
    )
