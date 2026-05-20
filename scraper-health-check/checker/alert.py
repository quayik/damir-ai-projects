"""
Telegram notifications.
Always sends after every run:
  - Short summary as message text
  - Full report attached as a .txt file
"""

import os
import httpx
from .models import RunReport, Status

ICON = {Status.PASS: "✓", Status.FAIL: "✗", Status.WARN: "⚠", Status.SKIPPED: "–"}


def send_report(token: str, chat_id: str, report: RunReport, report_file: str) -> None:
    """Send summary message + report file to Telegram. Never raises."""
    if not token or not chat_id:
        print("  [telegram] Не настроен — уведомление пропущено")
        return

    caption = _build_caption(report, report_file)

    try:
        if report_file and os.path.exists(report_file):
            # Send as document (file attachment) with caption
            with open(report_file, 'rb') as f:
                response = httpx.post(
                    f"https://api.telegram.org/bot{token}/sendDocument",
                    data={
                        "chat_id": chat_id,
                        "caption": caption,
                        "parse_mode": "HTML",
                    },
                    files={"document": (os.path.basename(report_file), f, "text/plain")},
                    timeout=30,
                )
            response.raise_for_status()
        else:
            # Fallback: text-only message if no file
            response = httpx.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                json={"chat_id": chat_id, "text": caption, "parse_mode": "HTML"},
                timeout=10,
            )
            response.raise_for_status()

        print("  [telegram] Отчёт отправлен ✓")
    except Exception as e:
        print(f"  [telegram] Ошибка отправки: {e}")


def _build_caption(report: RunReport, report_file: str) -> str:
    from urllib.parse import urlparse
    ts = report.timestamp.strftime("%d.%m.%Y %H:%M UTC")
    domain = urlparse(report.homepage.url).netloc or report.homepage.url

    if report.overall_status == Status.PASS:
        header = f"✅ <b>{domain} — всё в порядке</b>"
    else:
        header = f"🔴 <b>{domain} — ОБНАРУЖЕНЫ ПРОБЛЕМЫ</b>"

    lines = [header, f"Время: {ts}", ""]

    # Block 1 summary
    h = report.homepage
    col_count = len(h.collections)
    ev_count  = sum(c.visible_count for c in h.collections)
    if h.status == Status.PASS:
        lines.append(f"📋 Главная: {col_count} коллекций, {ev_count} мероприятий")
    else:
        lines.append(f"📋 Главная: ✗ {h.error or 'ошибка загрузки'}")

    # Block 2 summary
    if report.categories:
        cat_fails = [c for c in report.categories if c.status == Status.FAIL]
        if cat_fails:
            lines.append(f"📂 Категории: ✗ пустые — " + ", ".join(c.name for c in cat_fails))
        else:
            lines.append(f"📂 Категории: все {len(report.categories)} в порядке")
    else:
        lines.append("📂 Категории: не найдены")

    # Block 3 summary
    if report.events:
        ev_fails = [e for e in report.events if e.status in (Status.FAIL, Status.WARN)]
        if ev_fails:
            lines.append(f"🎟 Мероприятия: ✗ проблемы ({len(ev_fails)} из {len(report.events)}):")
            for e in ev_fails:
                slug = e.url.split('/')[-1]
                detail = "404" if e.status == Status.FAIL else "нет сеансов"
                lines.append(f"   • {slug} — {detail}")
        else:
            lines.append(f"🎟 Мероприятия: все {len(report.events)} в порядке")
    else:
        lines.append("🎟 Мероприятия: список пуст")

    return "\n".join(lines)
