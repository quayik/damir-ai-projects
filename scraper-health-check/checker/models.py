from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class Status(str, Enum):
    PASS    = "PASS"
    FAIL    = "FAIL"
    WARN    = "WARN"     # page exists but something is missing (e.g. no sessions)
    SKIPPED = "SKIPPED"


# ─── shared ───────────────────────────────────────────────────────────────────

@dataclass
class EventSummary:
    name: str
    url: str


# ─── block 1: homepage / collections ─────────────────────────────────────────

@dataclass
class Collection:
    name: str
    visible_count: int          # events shown on page
    total_count: int            # including hidden ("ЕЩЕ N")
    events: list[EventSummary]


@dataclass
class HomepageResult:
    status: Status
    url: str
    collections: list[Collection]
    duration_ms: float
    error: Optional[str] = None


# ─── block 2: categories ──────────────────────────────────────────────────────

@dataclass
class CategoryResult:
    name: str
    url: str
    status: Status
    event_count: int
    events: list[EventSummary]
    duration_ms: float
    error: Optional[str] = None


# ─── block 3: specific event URLs ─────────────────────────────────────────────

@dataclass
class SessionInfo:
    date_time: str      # e.g. "17 мая 2026, 19:00"
    price: str          # e.g. "от 3 000 KGS"


@dataclass
class EventCheckResult:
    url: str
    status: Status      # PASS = ok+sessions, WARN = ok but no sessions, FAIL = 404/error
    title: str
    sessions: list[SessionInfo]
    error: Optional[str] = None
    duration_ms: float = 0.0


# ─── full run report ──────────────────────────────────────────────────────────

@dataclass
class RunReport:
    homepage: HomepageResult
    categories: list[CategoryResult]
    events: list[EventCheckResult]
    overall_status: Status
    duration_ms: float
    timestamp: datetime = field(default_factory=datetime.utcnow)
    report_file: str = ""

    @property
    def category_failures(self) -> list[CategoryResult]:
        return [c for c in self.categories if c.status == Status.FAIL]

    @property
    def event_failures(self) -> list[EventCheckResult]:
        return [e for e in self.events if e.status in (Status.FAIL, Status.WARN)]
