"""Content calendar: which blogs to publish when, planned around the Hindu calendar,
Western and Indian holidays, astrological events and evergreen demand.

    python -m starstell_crew.run calendar --start 2027-01 --months 1
    python -m starstell_crew.run calendar --start 2027-01 --months 3 --dry-run

Split of work:
- Code computes every date that follows a fixed Gregorian rule (New Year, Easter, Mother's Day,
  Republic Day, zodiac seasons) and holds the checklist of Hindu festivals that must not be missed.
- The Vedic Research agent dates the Hindu festivals, vrats and astro events in the window.
  Tithi-based dates move every year, so every one of them is marked "to confirm" and needs SME
  sign-off before a dated post goes live (context/brand-voice.md).
- The Content Strategist turns the events plus evergreen topics into a dated plan.
- Code checks the plan (window, lead time, coverage, cadence, cannibalization, SME flags) and
  sends it back until it passes. The plan then waits for the Head of SEO and a person to approve.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os

from .config import OUT_DIR
from .models import CalendarEvent, ContentCalendar, EventList

LANG_CODES = {"en", "hi", "hi-Latn", "mr", "ta", "te", "bn"}
MIN_LEAD_DAYS = 14          # a dated post goes live at least this long before its day, so it can be indexed
HORIZON_DAYS = 45           # posts published in the window can target events up to this long after it
BLOGS_PER_MONTH = int(os.environ.get("STARSTELL_BLOGS_PER_MONTH", 40))   # docs/architecture.md cost section
SME_KINDS = {"hindu_festival", "vrat", "astro_event"}

# Hindu festivals the plan must cover or explicitly skip. Months are the Gregorian months they
# usually fall in (lunar dates move), and the language that leads for regional ones.
HINDU_FESTIVALS: list[tuple[str, tuple[int, ...], str]] = [
    ("Lohri", (1,), "hi"), ("Makar Sankranti", (1,), "hi"), ("Pongal", (1,), "ta"),
    ("Vasant Panchami", (1, 2), "hi"), ("Maha Shivratri", (2, 3), "hi"), ("Holi", (3,), "hi"),
    ("Gudi Padwa", (3, 4), "mr"), ("Ugadi", (3, 4), "te"), ("Chaitra Navratri", (3, 4), "hi"),
    ("Ram Navami", (3, 4), "hi"), ("Hanuman Jayanti", (3, 4), "hi"),
    ("Baisakhi", (4,), "hi-Latn"), ("Puthandu", (4,), "ta"), ("Pohela Boishakh", (4,), "bn"),
    ("Akshaya Tritiya", (4, 5), "hi"), ("Buddha Purnima", (4, 5), "hi"), ("Vat Savitri", (5, 6), "hi"),
    ("Rath Yatra", (6, 7), "hi"), ("Guru Purnima", (7,), "hi"), ("Sawan", (7, 8), "hi"),
    ("Nag Panchami", (7, 8), "hi"), ("Raksha Bandhan", (8,), "hi"), ("Janmashtami", (8, 9), "hi"),
    ("Ganesh Chaturthi", (8, 9), "mr"), ("Onam", (8, 9), "en"), ("Pitru Paksha", (9, 10), "hi"),
    ("Sharad Navratri", (9, 10), "hi"), ("Durga Puja", (9, 10), "bn"), ("Dussehra", (10,), "hi"),
    ("Karwa Chauth", (10, 11), "hi"), ("Dhanteras", (10, 11), "hi"), ("Diwali", (10, 11), "hi"),
    ("Bhai Dooj", (10, 11), "hi"), ("Chhath Puja", (10, 11), "hi"), ("Tulsi Vivah", (11,), "hi"),
    ("Kartik Purnima", (11,), "hi"), ("Vivah Panchami", (11, 12), "hi"), ("Gita Jayanti", (12,), "hi"),
]

# Western astrology sun-sign seasons (tropical). Ingress moves by a day between years: approximate.
ZODIAC_STARTS = [(1, 20, "Aquarius"), (2, 19, "Pisces"), (3, 21, "Aries"), (4, 20, "Taurus"), (5, 21, "Gemini"),
                 (6, 21, "Cancer"), (7, 23, "Leo"), (8, 23, "Virgo"), (9, 23, "Libra"), (10, 23, "Scorpio"),
                 (11, 22, "Sagittarius"), (12, 22, "Capricorn")]


# ---------------------------------------------------------------- dates code can compute
def easter(year: int) -> dt.date:
    """Western (Gregorian) Easter Sunday, anonymous Gregorian algorithm."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    month, day = divmod(h + l_ - 7 * m + 114, 31)
    return dt.date(year, month, day + 1)


def nth_weekday(year: int, month: int, weekday: int, n: int) -> dt.date:
    """n-th weekday (Mon=0 .. Sun=6) of a month."""
    first = dt.date(year, month, 1)
    return first + dt.timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))


def fixed_events(year: int) -> list[CalendarEvent]:
    rule = "computed (fixed Gregorian rule)"
    ev = lambda name, d, kind, region="pan-India": CalendarEvent(  # noqa: E731
        name=name, date=d, kind=kind, region=region, date_source=rule, date_confirmed=True)
    y = year
    out = [
        ev("New Year's Day", dt.date(y, 1, 1), "western_holiday"),
        ev("Republic Day", dt.date(y, 1, 26), "indian_national"),
        ev("Valentine's Day", dt.date(y, 2, 14), "western_holiday"),
        ev("International Women's Day", dt.date(y, 3, 8), "western_holiday"),
        ev("Good Friday", easter(y) - dt.timedelta(days=2), "western_holiday"),
        ev("Easter", easter(y), "western_holiday"),
        ev("Mother's Day", nth_weekday(y, 5, 6, 2), "western_holiday"),
        ev("Father's Day", nth_weekday(y, 6, 6, 3), "western_holiday"),
        ev("International Yoga Day", dt.date(y, 6, 21), "indian_national"),
        ev("Friendship Day", nth_weekday(y, 8, 6, 1), "western_holiday", "India (first Sunday of August)"),
        ev("Independence Day", dt.date(y, 8, 15), "indian_national"),
        ev("Teachers' Day", dt.date(y, 9, 5), "indian_national"),
        ev("Gandhi Jayanti", dt.date(y, 10, 2), "indian_national"),
        ev("Halloween", dt.date(y, 10, 31), "western_holiday"),
        ev("Children's Day", dt.date(y, 11, 14), "indian_national"),
        ev("Christmas", dt.date(y, 12, 25), "western_holiday"),
        ev("New Year's Eve", dt.date(y, 12, 31), "western_holiday"),
    ]
    out += [ev("Friday the 13th", dt.date(y, m, 13), "western_holiday") for m in range(1, 13)
            if dt.date(y, m, 13).weekday() == 4]
    out += [CalendarEvent(name=f"{sign} season begins", date=dt.date(y, m, d), kind="zodiac_season",
                          date_source="approximate sun ingress, may be a day off", date_confirmed=False)
            for m, d, sign in ZODIAC_STARTS]
    return out


def events_between(start: dt.date, end: dt.date) -> list[CalendarEvent]:
    """Every code-computed event from start to end, inclusive, sorted by date."""
    found = [e for y in range(start.year, end.year + 1) for e in fixed_events(y) if start <= e.date <= end]
    return sorted(found, key=lambda e: e.date)


def window(start: dt.date, months: int) -> tuple[dt.date, dt.date, dt.date]:
    """(first publish day, last publish day, last event day a post in the window can target)."""
    y, m = divmod(start.month - 1 + months, 12)
    end = dt.date(start.year + y, m + 1, 1) - dt.timedelta(days=1)
    return start, end, end + dt.timedelta(days=HORIZON_DAYS)


def expected_festivals(first_event: dt.date, last_event: dt.date) -> list[tuple[str, str]]:
    """Checklist festivals that usually fall between two dates: (name, lead language)."""
    months, d = set(), first_event.replace(day=1)
    while d <= last_event:
        months.add(d.month)
        d = (d + dt.timedelta(days=32)).replace(day=1)
    return [(name, lang) for name, ms, lang in HINDU_FESTIVALS if months & set(ms)]


def fmt(d: dt.date | None) -> str:
    return d.strftime("%d/%m/%Y") if d else ""


# ---------------------------------------------------------------- checks
def _mentions(name: str, texts: list[str]) -> bool:
    n = name.lower()
    return any(n in t.lower() for t in texts)


def event_list_problems(ev: EventList, first_event: dt.date, last_event: dt.date) -> list[str]:
    p = []
    for e in ev.events:
        if not first_event <= e.date <= last_event:
            p.append(f"'{e.name}' is dated {fmt(e.date)}, outside {fmt(first_event)} to {fmt(last_event)}; move it to not_in_window.")
        if e.kind in ("western_holiday", "indian_national", "zodiac_season"):
            p.append(f"'{e.name}': list only Hindu festivals, vrats and astro events; code adds the rest.")
    listed = [e.name for e in ev.events] + ev.not_in_window
    for name, _ in expected_festivals(first_event, last_event):
        if not _mentions(name, listed):
            p.append(f"'{name}' usually falls in these months: list it with its date, or put it in not_in_window as 'name: DD/MM/YYYY'.")
    return p


def calendar_problems(cal: ContentCalendar, events: list[CalendarEvent], start: dt.date, end: dt.date,
                      per_month: int = BLOGS_PER_MONTH) -> list[str]:
    """Every rule of the plan that can be checked in code. Empty list = pass."""
    p = []
    by_name = {e.name.lower(): e for e in events}
    days = (end - start).days + 1
    need = int(per_month * days / 30.4 * 0.9)
    if len(cal.entries) < need:
        p.append(f"The plan has {len(cal.entries)} posts; the cadence ({per_month} a month) needs at least {need} from {fmt(start)} to {fmt(end)}.")
    seen: dict[str, str] = {}
    for x in cal.entries:
        tag = f"'{x.working_title}'"
        if not start <= x.publish_date <= end:
            p.append(f"{tag} publishes {fmt(x.publish_date)}, outside {fmt(start)} to {fmt(end)}.")
        if x.lead_language not in LANG_CODES:
            p.append(f"{tag}: lead_language '{x.lead_language}' must be one of {', '.join(sorted(LANG_CODES))}.")
        kw = x.primary_keyword_en.strip().lower()
        if kw in seen:
            p.append(f"{tag} and '{seen[kw]}' share the keyword '{kw}': pick one, or a different keyword (cannibalization).")
        seen[kw] = x.working_title
        if x.event_kind == "evergreen":
            continue
        event = by_name.get(x.event.lower())
        if event is None:
            p.append(f"{tag}: event '{x.event}' is not in the event list; use its exact name, or make the post evergreen.")
            continue
        if x.event_date != event.date:
            p.append(f"{tag}: event_date must be {fmt(event.date)}, the date in the event list.")
        if x.publish_date > event.date - dt.timedelta(days=MIN_LEAD_DAYS):
            p.append(f"{tag} publishes {fmt(x.publish_date)}; for '{event.name}' on {fmt(event.date)} it must go live by "
                     f"{fmt(event.date - dt.timedelta(days=MIN_LEAD_DAYS))} so it can be indexed in time.")
        if event.kind in SME_KINDS and not x.sme_required:
            p.append(f"{tag}: posts about '{event.name}' need SME sign-off (sme_required true).")
    first_target, last_target = start + dt.timedelta(days=MIN_LEAD_DAYS), end + dt.timedelta(days=HORIZON_DAYS)
    covered = [x.event for x in cal.entries] + cal.skipped
    for e in events:
        if first_target <= e.date <= last_target and not _mentions(e.name, covered):
            p.append(f"'{e.name}' ({fmt(e.date)}) has no post: plan one, or add it to skipped with a reason.")
    counts = {v: sum(x.vertical == v for x in cal.entries) for v in ("vedic", "tarot", "numerology")}
    for v, n in counts.items():
        if cal.entries and n < len(cal.entries) / 6:
            p.append(f"Only {n} {v} posts of {len(cal.entries)}; each vertical needs at least a sixth of the plan.")
    return p


# ---------------------------------------------------------------- the crew run
def plan(start: dt.date, months: int) -> tuple[ContentCalendar, list[CalendarEvent]]:
    from crewai import Crew, Process, Task

    from .agents import build_calendar_team

    first, end, last_event = window(start, months)
    computed = events_between(first, last_event)
    festivals = expected_festivals(first, last_event)
    team = build_calendar_team()

    def events_guardrail(output):
        ev = output.pydantic
        if ev is None:
            return False, "Return the events in the required structured format."
        problems = event_list_problems(ev, first, last_event)
        return (True, output) if not problems else (False, "Fix these and return the full list again:\n- " + "\n- ".join(problems))

    dates = Task(
        description=(f"List every Hindu festival, vrat (Ekadashi, Purnima, Amavasya, Pradosh, Sankashti) and astrological event "
                     f"(eclipses, Mercury retrograde, Saturn, Jupiter and Rahu-Ketu transits) from {fmt(first)} to {fmt(last_event)}, "
                     f"with its date for India. Ask the StarsTell Vedic bot first. If it is not connected, use your knowledge and web "
                     f"search only to place each festival in the window; never cite a competitor site as the source of a date. "
                     f"Mark date_source honestly and date_confirmed false: an SME confirms every date. Checklist that must be listed "
                     f"or put in not_in_window: {', '.join(n for n, _ in festivals)}."),
        expected_output="An EventList", agent=team["vedic"], output_pydantic=EventList,
        guardrail=events_guardrail, guardrail_max_retries=3)

    def calendar_guardrail(output):
        cal = output.pydantic
        if cal is None:
            return False, "Return the calendar in the required structured format."
        events = computed + [e.model_copy(update={"date_confirmed": False}) for e in dates.output.pydantic.events]
        problems = calendar_problems(cal, events, first, end)
        return (True, output) if not problems else (False, "Fix these and return the full calendar again:\n- " + "\n- ".join(problems))

    computed_json = json.dumps([e.model_dump(mode="json") for e in computed], ensure_ascii=False)
    regional = ", ".join(f"{n} ({lang})" for n, lang in festivals if lang not in ("hi", "en"))
    plan_task = Task(
        description=(f"Plan StarsTell's blog calendar: publish dates from {fmt(first)} to {fmt(end)}, about {BLOGS_PER_MONTH} posts a month, "
                     f"spread evenly across the weeks, mixing Vedic, Tarot and Numerology.\n"
                     f"Events: the Hindu and astro events from the previous task, plus these computed Western, Indian and zodiac dates: "
                     f"{computed_json}\n"
                     f"Rules: a post for an event goes live {MIN_LEAD_DAYS} to 45 days before it (festival guides about 30). Use the event's "
                     f"exact name and date. Big festivals can have more than one post (guide, puja vidhi, wishes, regional angle). Western "
                     f"holidays get an astrology angle (Valentine's Day: zodiac compatibility; New Year: yearly horoscope and numerology "
                     f"of the year; Halloween: tarot). Fill the rest with evergreen topics people search all year, checked with Google "
                     f"Autocomplete. Regional festivals lead in their language: {regional or 'none in this window'}. Every post is still "
                     f"written in all 7 languages. One primary keyword per post, never repeated. sme_required true for festival, vrat, "
                     f"panchang, muhurat, remedy and astro-event posts. Anything in the window you leave out goes in skipped with a reason."),
        expected_output="A ContentCalendar", agent=team["strategist"], output_pydantic=ContentCalendar, context=[dates],
        guardrail=calendar_guardrail, guardrail_max_retries=3)

    Crew(agents=[team["vedic"], team["strategist"]], tasks=[dates, plan_task], process=Process.sequential).kickoff()
    events = computed + [e.model_copy(update={"date_confirmed": False}) for e in dates.output.pydantic.events]
    cal = plan_task.output.pydantic
    cal.entries.sort(key=lambda x: x.publish_date)
    return cal, sorted(events, key=lambda e: e.date)


def save(cal: ContentCalendar, events: list[CalendarEvent], start: dt.date, months: int) -> list[str]:
    """Write the plan as JSON (for the Content Service), CSV (for a sheet) and Markdown (to read)."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stem = OUT_DIR / f"calendar-{start:%Y-%m}-{months}m"
    data = {"status": "awaiting_human_approval", "start": start.isoformat(), "months": months,
            "events": [e.model_dump(mode="json") for e in events], **cal.model_dump(mode="json")}
    stem.with_suffix(".json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    cols = ["publish_date", "working_title", "vertical", "format", "event", "event_date", "date_status",
            "primary_keyword_en", "lead_language", "sme_required", "priority", "why"]
    kinds = {e.name.lower(): e for e in events}

    def row(x):
        e = kinds.get(x.event.lower())
        status = "" if e is None else ("fixed" if e.date_confirmed else "to confirm (SME)")
        return [fmt(x.publish_date), x.working_title, x.vertical, x.format, x.event, fmt(x.event_date), status,
                x.primary_keyword_en, x.lead_language, "yes" if x.sme_required else "no", x.priority, x.why]

    with stem.with_suffix(".csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(row(x) for x in cal.entries)
    md = [f"# StarsTell content calendar: {fmt(start)}, {months} month(s)", "",
          "Status: awaiting approval by the Head of SEO and a person. Dates marked 'to confirm (SME)' are not final.", "",
          "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    md += ["| " + " | ".join(str(c).replace("|", "/") for c in row(x)) + " |" for x in cal.entries]
    if cal.skipped:
        md += ["", "## Skipped", ""] + [f"- {s}" for s in cal.skipped]
    stem.with_suffix(".md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return [str(stem.with_suffix(s)) for s in (".json", ".csv", ".md")]
