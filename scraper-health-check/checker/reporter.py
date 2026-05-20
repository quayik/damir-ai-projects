"""
Generates the detailed text report file.
Saved to reports/YYYY-MM-DD_HH-MM-SS.txt
"""

import os
from .models import RunReport, Status
from .block1_homepage import clean_url

ICON = {Status.PASS: "✓", Status.FAIL: "✗", Status.WARN: "⚠", Status.SKIPPED: "–"}
W = 64  # line width


def _line(char="─") -> str:
    return char * W


def generate_report(report: RunReport, reports_dir: str) -> str:
    os.makedirs(reports_dir, exist_ok=True)
    filename = report.timestamp.strftime("%Y-%m-%d_%H-%M-%S") + ".txt"
    filepath = os.path.join(reports_dir, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(_build(report)))
    return filepath


def _build(report: RunReport) -> list[str]:
    ts = report.timestamp.strftime("%Y-%m-%d %H:%M:%S UTC")
    total = f"{report.duration_ms / 1000:.1f} сек"
    overall = "ВСЁ В ПОРЯДКЕ ✓" if report.overall_status == Status.PASS else "ОБНАРУЖЕНЫ ПРОБЛЕМЫ ✗"

    lines = [
        "=" * W,
        "   ОТЧЁТ ПРОВЕРКИ РАБОТОСПОСОБНОСТИ",
        "=" * W,
        f"   Дата:  {ts}",
        f"   Время: {total}",
        f"   Итог:  {overall}",
        "",
    ]

    lines += _block1(report)
    lines += _block2(report)
    lines += _block3(report)
    lines += _summary(report)

    return lines


# ─── Block 1 ──────────────────────────────────────────────────────────────────

def _block1(report: RunReport) -> list[str]:
    h = report.homepage
    icon = ICON[h.status]
    lines = [
        "━" * W,
        f"  БЛОК 1 — ГЛАВНАЯ СТРАНИЦА                 {icon}",
        "━" * W,
        f"  {h.url}  ({h.duration_ms:.0f} мс)",
    ]

    if h.status == Status.FAIL:
        lines.append(f"  Ошибка: {h.error}")
        lines.append("")
        return lines

    if not h.collections:
        lines += ["  ⚠  Коллекции не обнаружены на странице", ""]
        return lines

    lines.append(f"  Коллекций найдено: {len(h.collections)}")
    lines.append("")

    for i, col in enumerate(h.collections, 1):
        if col.total_count > col.visible_count:
            hidden = col.total_count - col.visible_count
            count_str = f"{col.visible_count} показано, +{hidden} скрыто ({col.total_count} всего)"
        else:
            count_str = f"{col.visible_count} мероприятий"
        lines.append(f"  [{i}] {col.name}  —  {count_str}")
        lines.append(f"       Показаны:")
        for ev in col.events:
            name = (ev.name[:45] + "…") if len(ev.name) > 45 else ev.name
            lines.append(f"       • {name:<47}  {clean_url(ev.url)}")
        if col.total_count > col.visible_count:
            hidden = col.total_count - col.visible_count
            lines.append(f"       (+ ещё {hidden} за кнопкой «Ещё»)")
        lines.append("")

    return lines


# ─── Block 2 ──────────────────────────────────────────────────────────────────

def _block2(report: RunReport) -> list[str]:
    if not report.categories:
        return [
            "━" * W,
            "  БЛОК 2 — КАТЕГОРИИ                       –",
            "━" * W,
            "  Категории не найдены",
            "",
        ]

    failures = sum(1 for c in report.categories if c.status == Status.FAIL)
    block_icon = "✓" if failures == 0 else "✗"

    lines = [
        "━" * W,
        f"  БЛОК 2 — КАТЕГОРИИ                        {block_icon}",
        "━" * W,
    ]

    for cat in report.categories:
        icon = ICON[cat.status]
        count = f"{cat.event_count} меропр." if cat.event_count >= 0 else "?"
        lines.append(f"  {icon}  {cat.name:<28}  {count}")
        lines.append(f"     {cat.url}")

        if cat.status == Status.FAIL and cat.error:
            lines.append(f"     Ошибка: {cat.error}")
        elif cat.events:
            for ev in cat.events:
                name = (ev.name[:42] + "…") if len(ev.name) > 42 else ev.name
                lines.append(f"      • {name:<44}  {clean_url(ev.url)}")
        lines.append("")

    return lines


# ─── Block 3 ──────────────────────────────────────────────────────────────────

def _block3(report: RunReport) -> list[str]:
    if not report.events:
        return [
            "━" * W,
            "  БЛОК 3 — КОНКРЕТНЫЕ МЕРОПРИЯТИЯ          –",
            "━" * W,
            "  event_urls.txt пуст или не найден — блок пропущен",
            "",
        ]

    failures = sum(1 for e in report.events if e.status in (Status.FAIL, Status.WARN))
    block_icon = "✓" if failures == 0 else "✗"

    lines = [
        "━" * W,
        f"  БЛОК 3 — КОНКРЕТНЫЕ МЕРОПРИЯТИЯ           {block_icon}",
        "━" * W,
        f"  Проверено URL: {len(report.events)}",
        "",
    ]

    for i, ev in enumerate(report.events, 1):
        icon = ICON[ev.status]
        lines.append(f"  [{i}] {icon}  {ev.url}")

        if ev.status == Status.FAIL:
            lines.append(f"       Ошибка: {ev.error}")
        else:
            if ev.title:
                lines.append(f"       Название: {ev.title}")
            if ev.status == Status.WARN:
                lines.append(f"       ⚠ {ev.error}")
            elif ev.sessions:
                lines.append(f"       Сеансов: {len(ev.sessions)}")
                for s in ev.sessions:
                    lines.append(f"         • {s.date_time:<35}  {s.price}")
        lines.append("")

    return lines


# ─── Summary ──────────────────────────────────────────────────────────────────

def _summary(report: RunReport) -> list[str]:
    h = report.homepage
    cat_fails = sum(1 for c in report.categories if c.status == Status.FAIL)
    ev_fails  = sum(1 for e in report.events if e.status in (Status.FAIL, Status.WARN))

    b1 = "✓" if h.status == Status.PASS else "✗"
    b2_detail = (f"{cat_fails} из {len(report.categories)} без мероприятий"
                 if cat_fails else f"все {len(report.categories)} в порядке") if report.categories else "нет данных"
    b2 = "✓" if cat_fails == 0 and report.categories else ("✗" if cat_fails else "–")
    b3_detail = (f"{ev_fails} из {len(report.events)} с проблемами"
                 if ev_fails else f"все {len(report.events)} в порядке") if report.events else "пропущен"
    b3 = "✓" if (report.events and ev_fails == 0) else ("✗" if ev_fails else "–")

    return [
        "=" * W,
        "  ИТОГ",
        "=" * W,
        f"  Блок 1 — Главная:       {b1}  {len(h.collections)} коллекций",
        f"  Блок 2 — Категории:     {b2}  {b2_detail}",
        f"  Блок 3 — Мероприятия:   {b3}  {b3_detail}",
        "=" * W,
    ]
