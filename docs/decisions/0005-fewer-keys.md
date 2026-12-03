# 0005: Fewer keys, free AI web search, no OpenSEO

- Status: Proposed, 03/12/2026
- Amends: [0001](0001-stack.md), [0004](0004-no-dataforseo.md)

## Decision

Every API the system can do without is removed. Web search is done by AI on a free tier.

| Removed | Why it is not needed | What does the job now |
|---|---|---|
| OpenSEO (self-hosted) with `AUTH_MODE`, `BETTER_AUTH_SECRET`, `BETTER_AUTH_URL`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `OPENSEO_MCP_URL`, `OPENSEO_MCP_TOKEN` | After 0004 it only read Search Console and GA4: a whole service, its sign-in and an OAuth client for one data feed | Search Console through `GSC_SERVICE_ACCOUNT`, which the score gate's site run already uses. GA4 is read in the GA4 web app |
| Claude web search on the Anthropic key (about $0.01 a search) | Paid per search | Gemini with Google Search grounding on `GEMINI_API_KEY` (free tier, see below), falling back to DuckDuckGo through [ddgs](https://pypi.org/project/ddgs/) (free, no key) |
| `GOOGLE_AI_API_KEY` | Same kind of key as `GEMINI_API_KEY` | `GEMINI_API_KEY` also covers the Google image model test |
| `PSI_API_KEY` | Core Web Vitals is skipped when absent; the example passed the gate without it | Nothing |
| `PERPLEXITY_API_KEY` | Paid AI citation tracking; Seryvon uses `GEMINI_API_KEY` for this instead | `GEMINI_API_KEY` |

## AI web search

The `web_search` tool asks Gemini (`gemini-2.5-flash` by default, `STARSTELL_GEMINI_SEARCH_MODEL` to change) to search Google for India and returns a short summary plus the source pages. Agents then read the sources with `read_page` before relying on them.

- Free tier: grounding with Google Search on Gemini 2.5 Flash is free up to a daily limit (about 500 requests a day on Google's pricing page in December 2026; Google's own pages give different figures, so check before relying on it). Gemini 3 models need the paid tier for search.
- If the key is missing, the quota is used up or Gemini fails, the tool falls back to DuckDuckGo and says so in its answer.

## Keys that stay

| Key | Why it stays |
|---|---|
| `ANTHROPIC_API_KEY` | Runs every agent |
| `GEMINI_API_KEY` | AI web search, Google image model test, Seryvon AI citation check |
| `DATABASE_URL` | Content Service store: articles, claims, approvals |
| `STARSTELL_*_API_URL` / `_KEY` (bots, CMS) | StarsTell's own knowledge and publishing |
| `OPENAI_API_KEY` | OpenAI image model in the Phase 2 test; dropped if Google's wins |
| `GSC_SERVICE_ACCOUNT` | Search Console |
| `INDEXNOW_KEY` | A string we generate, not an account |

## What we give up

- Gemini search links are Google redirect links; `read_page` follows them to the real page.
- DuckDuckGo fallback reads public search pages without an official API and can be rate limited; its results differ somewhat from Google's.
- GA4 data is not in the agents' hands; the analyst works from Search Console clicks and impressions.
- No Core Web Vitals in the score.

## Revisit when

Research needs more than the free daily search limit, or the analyst needs GA4 conversions inside the pipeline.
