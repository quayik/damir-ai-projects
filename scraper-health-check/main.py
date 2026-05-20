"""
Scraper Health Check Bot
------------------------
Run with:  python3 main.py

Three independent checks:
  Block 1 — Homepage collections (named sections of events)
  Block 2 — Category pages (event counts + full event lists)
  Block 3 — Specific event URLs from event_urls.txt

Results are printed to the terminal, saved to reports/, and sent to Telegram.
"""

import os
import sys
import time
from datetime import datetime

import config
from checker.block1_homepage import scrape_homepage
from checker.block2_categories import find_category_links, check_category
from checker.block3_events import load_event_urls, check_event
from checker.models import RunReport, Status
from checker.reporter import generate_report
from checker.alert import send_report

REPORTS_DIR    = os.path.join(os.path.dirname(__file__), "reports")
EVENT_URLS_FILE = os.path.join(os.path.dirname(__file__), "event_urls.txt")

# ─── terminal colors ──────────────────────────────────────────────────────────

RESET = "\033[0m";  BOLD = "\033[1m"
GREEN = "\033[32m"; RED = "\033[31m"; YELLOW = "\033[33m"
ICON = {Status.PASS: "✓", Status.FAIL: "✗", Status.WARN: "⚠", Status.SKIPPED: "–"}
COLOR = {Status.PASS: GREEN, Status.FAIL: RED, Status.WARN: YELLOW, Status.SKIPPED: ""}


def _c(status: Status, text: str) -> str:
    return f"{COLOR[status]}{text}{RESET}"


def _print_block(num: int, title: str, status: Status) -> None:
    print(f"\n  {BOLD}━━━ Блок {num}: {title} {_c(status, ICON[status])}{RESET}")


# ─── main ─────────────────────────────────────────────────────────────────────

def run() -> RunReport:
    from scrapling.fetchers import StealthyFetcher
    fetcher = StealthyFetcher(auto_match=False)
    t_start = time.perf_counter()

    print(f"\n  {BOLD}Scraper Health Check{RESET}  —  {config.TARGET_URL}")
    print(f"  {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}")

    # ── Block 1: Homepage ─────────────────────────────────────────────────────
    print(f"\n  → Блок 1: загрузка главной страницы...", flush=True)
    homepage, homepage_page = scrape_homepage(fetcher, config.TARGET_URL, config.HEADLESS)
    _print_block(1, "Главная страница", homepage.status)

    if homepage.status == Status.FAIL:
        print(f"  {_c(Status.FAIL, 'Ошибка:')} {homepage.error}")
    else:
        print(f"  Коллекций: {len(homepage.collections)}", end="")
        total_events = sum(c.visible_count for c in homepage.collections)
        print(f"  |  Мероприятий: {total_events}")
        for col in homepage.collections:
            if col.total_count > col.visible_count:
                hidden = col.total_count - col.visible_count
                print(f"    • {col.name} — {col.visible_count} показано (+{hidden} скрыто)")
            else:
                print(f"    • {col.name} — {col.visible_count} меропр.")

    # ── Block 2: Categories ───────────────────────────────────────────────────
    categories = []
    if homepage.status != Status.FAIL and homepage_page is not None:
        print(f"\n  → Блок 2: поиск категорий...", flush=True)
        cat_links = find_category_links(homepage_page, config.TARGET_URL)

        if cat_links:
            print(f"  Найдено категорий: {len(cat_links)}")
            for cat in cat_links:
                print(f"    → {cat['name']}...", flush=True)
                result = check_category(fetcher, cat, config.HEADLESS)
                categories.append(result)
                icon = _c(result.status, ICON[result.status])
                print(f"    {icon}  {result.name}: {result.event_count} меропр.")
        else:
            print("  Категории не найдены на странице")

    block2_status = (
        Status.FAIL if any(c.status == Status.FAIL for c in categories)
        else Status.PASS if categories else Status.SKIPPED
    )
    _print_block(2, "Категории", block2_status)

    # ── Block 3: Specific events ──────────────────────────────────────────────
    event_results = []
    event_urls = load_event_urls(EVENT_URLS_FILE)

    if event_urls:
        print(f"\n  → Блок 3: проверка {len(event_urls)} мероприятий...", flush=True)
        for url in event_urls:
            slug = url.split('/')[-1]
            print(f"    → {slug}...", flush=True)
            result = check_event(fetcher, url, config.HEADLESS)
            event_results.append(result)
            icon = _c(result.status, ICON[result.status])
            detail = f"{len(result.sessions)} сеансов" if result.sessions else (result.error or "")
            print(f"    {icon}  {slug}: {detail}")
    else:
        print(f"\n  → Блок 3: event_urls.txt пуст — пропущен")

    block3_status = (
        Status.FAIL if any(e.status in (Status.FAIL, Status.WARN) for e in event_results)
        else Status.PASS if event_results else Status.SKIPPED
    )
    _print_block(3, "Конкретные мероприятия", block3_status)

    # ── Finalize ──────────────────────────────────────────────────────────────
    all_statuses = [homepage.status] + [c.status for c in categories] + [e.status for e in event_results]
    overall = Status.FAIL if Status.FAIL in all_statuses else (
        Status.WARN if Status.WARN in all_statuses else Status.PASS
    )

    report = RunReport(
        homepage=homepage,
        categories=categories,
        events=event_results,
        overall_status=overall,
        duration_ms=(time.perf_counter() - t_start) * 1000,
        timestamp=datetime.utcnow(),
    )

    # Save report file
    report_file = generate_report(report, REPORTS_DIR)
    report.report_file = report_file

    total_s = report.duration_ms / 1000
    print(f"\n  {'─' * 50}")
    if overall == Status.PASS:
        print(f"  {GREEN}{BOLD}ИТОГ: ВСЁ В ПОРЯДКЕ{RESET}  ({total_s:.1f} сек)")
    elif overall == Status.WARN:
        print(f"  {YELLOW}{BOLD}ИТОГ: ПРЕДУПРЕЖДЕНИЯ{RESET}  ({total_s:.1f} сек)")
    else:
        print(f"  {RED}{BOLD}ИТОГ: ОБНАРУЖЕНЫ ПРОБЛЕМЫ{RESET}  ({total_s:.1f} сек)")
    print(f"  Отчёт: {report_file}\n")

    # Send Telegram (always)
    send_report(config.TELEGRAM_BOT_TOKEN, config.TELEGRAM_CHAT_ID, report, report_file)

    return report


if __name__ == "__main__":
    report = run()
    sys.exit(0 if report.overall_status == Status.PASS else 1)
