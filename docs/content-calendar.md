# Content calendar

The team plans which blogs go live when, a month or a quarter at a time, around:

| Source of occasions | Examples | Who dates it |
|---|---|---|
| Hindu calendar: festivals | Makar Sankranti, Holi, Navratri, Ganesh Chaturthi, Durga Puja, Diwali, Chhath | Vedic Calendar Research agent; every date **to confirm by the SME** |
| Hindu calendar: vrats | Ekadashi, Purnima, Amavasya, Pradosh, Sankashti, Karwa Chauth | Vedic Calendar Research agent; to confirm by the SME |
| Astro events | Eclipses, Mercury retrograde, Saturn, Jupiter and Rahu-Ketu transits | Vedic Calendar Research agent; to confirm by the SME |
| Western holidays | New Year, Valentine's Day, Easter, Mother's Day, Halloween, Christmas, Friday the 13th | Code (fixed rules, exact) |
| Indian national days | Republic Day, Independence Day, Gandhi Jayanti, Yoga Day, Teachers' Day, Children's Day | Code (exact) |
| Zodiac seasons | Aries season begins, Scorpio season begins | Code (approximate, can be a day off) |
| Evergreen demand | Life path numbers, tarot card meanings, Sade Sati | Content Strategist with Google Autocomplete |

## Run it

```bash
cd crew && python -m starstell_crew.run calendar --start 2027-10 --months 1 --dry-run
```

The dry run needs no key: it prints the window, every computed date and the Hindu festivals the agent must date.

```bash
cd crew && python -m starstell_crew.run calendar --start 2027-10 --months 3
```

The real run needs `ANTHROPIC_API_KEY` (and `GEMINI_API_KEY` for AI web search). It writes `crew/out/calendar-2027-10-3m.json`, `.csv` (opens in a sheet) and `.md`, with dates as DD/MM/YYYY, and stops with status **awaiting human approval**.

## Rules the code enforces

The plan goes back to the Content Strategist until all of these hold (up to 3 rounds):

1. Every publish date is inside the window.
2. A post for an event goes live at least 14 days before it, so it can be indexed in time (festival guides about 30).
3. Every event from 14 days after the window opens to 45 days after it closes has a post, or is listed in `skipped` with a reason.
4. Every Hindu festival on the checklist (in `crew/starstell_crew/content_calendar.py`) that usually falls in those months is dated, or listed as outside the window.
5. Festival, vrat and astro-event posts carry `sme_required`.
6. Cadence: at least 90% of `STARSTELL_BLOGS_PER_MONTH` (default 40) posts a month.
7. No two posts share a primary keyword (no cannibalization).
8. Vedic, Tarot and Numerology each get at least a sixth of the plan.
9. Regional festivals lead in their language (Pongal in Tamil, Durga Puja in Bengali, Gudi Padwa in Marathi, Ugadi in Telugu). Every post is still written in all 7 languages.

## After approval

The Head of SEO and a person approve the plan. Each approved row becomes one Paperclip task and one `produce` run. Dated posts still need the SME to confirm the date before publishing; no date ever comes from a competitor site.
