"""Offline checks for the StarsTell crew. No model calls.

    python crew/tests/test_offline.py

Uses the finished life path 7 example as a known-good article. If SERYVON_PYTHON points at
an interpreter with Seryvon installed, the real score gate is run on it as well.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
os.environ.setdefault("ANTHROPIC_API_KEY", "offline-test-no-calls")

from starstell_crew.guardrails import article_problems, run_score_gate  # noqa: E402
from starstell_crew.models import QA, Article, DefinedTerm  # noqa: E402

EXAMPLE = HERE.parents[1] / "examples" / "life-path-number-7" / "preview" / "blog" / "life-path-number-7" / "index.html"


def example_article() -> Article:
    html = EXAMPLE.read_text(encoding="utf-8")
    pick = lambda pat: re.search(pat, html, re.S).group(1).strip()  # noqa: E731
    body = pick(r'<figure>.*?</figure>\s*(.*?)<aside>')
    body = re.sub(r'<section class="faq".*?</section>', "", body, flags=re.S)
    faqs = [QA(question=q, answer=a) for q, a in re.findall(r"<summary>(.*?)</summary><p>(.*?)</p>", html)]
    return Article(language="en", primary_keyword="life path number 7", slug="/blog/life-path-number-7",
                   title=pick(r"<title>(.*?)</title>"), description=pick(r'<meta name="description" content="(.*?)">'),
                   h1=pick(r"<h1>(.*?)</h1>"), lead=pick(r'<p class="lead">(.*?)</p>'), body_html=body, faqs=faqs,
                   image_alt="Seven golden stars of the Saptarishi over a lit brass diya",
                   defined_terms=[DefinedTerm(name=n, description=d) for n, d in re.findall(r'"DefinedTerm", "name": "(.*?)", "description": "(.*?)"', html)])


def test_good_article_passes():
    problems = article_problems(example_article())
    assert problems == [], problems


def test_bad_article_is_sent_back():
    a = example_article().model_copy(update={
        "title": "Life path 7", "lead": "Short.", "description": "Your destiny is guaranteed.",
        "body_html": "<h2>Intro</h2><h4>Skip</h4><p>Too short.</p>"})
    problems = article_problems(a)
    joined = " ".join(problems)
    for expected in ("Meta title", "Meta description", "Lead answer", "skip", "700", "table", "outside source", "banned"):
        assert expected.lower() in joined.lower(), (expected, problems)


def test_flow_builds():
    from starstell_crew.flow import BlogFlow
    flow = BlogFlow()
    assert len(flow.team) == 17


def test_publish_refuses_without_approval():
    import subprocess
    r = subprocess.run([sys.executable, "-m", "starstell_crew.run", "publish", "--task", "NO-SUCH-TASK"],
                       cwd=HERE.parent, capture_output=True, text=True)
    assert r.returncode != 0


def test_score_gate_on_example():
    if not os.environ.get("SERYVON_PYTHON"):
        print("  (skipped: SERYVON_PYTHON not set)")
        return
    result = run_score_gate(example_article())
    print("  scores:", result.get("scores"), "passed:", result.get("passed"), result.get("error", ""))
    assert result.get("passed"), result


def test_calendar_dates():
    import datetime as dt

    from starstell_crew import content_calendar as cc
    assert cc.easter(2027) == dt.date(2027, 3, 28)
    assert cc.easter(2026) == dt.date(2026, 4, 5)
    names = {e.name: e.date for e in cc.fixed_events(2027)}
    assert names["Mother's Day"] == dt.date(2027, 5, 9)
    assert names["Father's Day"] == dt.date(2027, 6, 20)
    assert names["Good Friday"] == dt.date(2027, 3, 26)
    first, end, last = cc.window(dt.date(2027, 1, 1), 1)
    assert (end, last) == (dt.date(2027, 1, 31), dt.date(2027, 3, 17))
    expected = [n for n, _ in cc.expected_festivals(first, last)]
    assert "Makar Sankranti" in expected and "Maha Shivratri" in expected and "Diwali" not in expected


def _calendar_case():
    import datetime as dt

    from starstell_crew import content_calendar as cc
    from starstell_crew.models import CalendarEntry, CalendarEvent, ContentCalendar
    start, end = dt.date(2027, 2, 1), dt.date(2027, 2, 28)
    events = [CalendarEvent(name="Maha Shivratri", date=dt.date(2027, 3, 6), kind="hindu_festival",
                            date_source="model knowledge, to confirm")]
    events += [e for e in cc.events_between(start, end + dt.timedelta(days=cc.HORIZON_DAYS))]
    entries = [CalendarEntry(publish_date=dt.date(2027, 2, 1 + i), working_title=f"Post {i}", vertical=v, format="explainer",
                             primary_keyword_en=f"keyword {i}", sme_required=False, priority="medium", why="evergreen")
               for i, v in enumerate(["vedic", "tarot", "numerology"] * 3)]
    entries.append(CalendarEntry(publish_date=dt.date(2027, 2, 10), working_title="Maha Shivratri guide", vertical="vedic",
                                 format="festival_guide", event="Maha Shivratri", event_kind="hindu_festival",
                                 event_date=dt.date(2027, 3, 6), primary_keyword_en="maha shivratri 2027",
                                 sme_required=True, priority="high", why="festival"))
    skipped = [f"{e.name}: test" for e in events if e.name != "Maha Shivratri"]
    return cc, ContentCalendar(entries=entries, skipped=skipped), events, start, end


def test_good_calendar_passes():
    cc, cal, events, start, end = _calendar_case()
    problems = cc.calendar_problems(cal, events, start, end, per_month=10)
    assert problems == [], problems


def test_bad_calendar_is_sent_back():
    import datetime as dt
    cc, cal, events, start, end = _calendar_case()
    guide = cal.entries[-1]
    cal.entries[-1] = guide.model_copy(update={"publish_date": dt.date(2027, 3, 1), "sme_required": False})
    cal.entries[0] = cal.entries[0].model_copy(update={"primary_keyword_en": "keyword 1"})
    cal.skipped = []
    joined = " ".join(cc.calendar_problems(cal, events, start, end, per_month=40)).lower()
    for expected in ("cadence", "outside", "go live by", "sme", "cannibalization", "has no post"):
        assert expected in joined, (expected, joined)


def test_calendar_dry_run():
    import subprocess
    r = subprocess.run([sys.executable, "-m", "starstell_crew.run", "calendar", "--start", "2027-10", "--dry-run"],
                       cwd=HERE.parent, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "Diwali" in r.stdout and "Halloween" in r.stdout and "Content Strategist" in r.stdout, r.stdout


if __name__ == "__main__":
    failed = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            try:
                fn()
                print(f"PASS {name}")
            except AssertionError as exc:
                failed += 1
                print(f"FAIL {name}: {exc}")
    sys.exit(1 if failed else 0)
