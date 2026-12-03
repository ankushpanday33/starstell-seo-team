# 0005: Fewer keys, free web search, no OpenSEO

- Status: Proposed, 03/12/2026
- Amends: [0001](0001-stack.md), [0004](0004-no-dataforseo.md)

## Decision

Every API the system can do without is removed. Research runs on free sources only.

| Removed | Why it is not needed | What does the job now |
|---|---|---|
| OpenSEO (self-hosted) with `AUTH_MODE`, `BETTER_AUTH_SECRET`, `BETTER_AUTH_URL`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `OPENSEO_MCP_URL`, `OPENSEO_MCP_TOKEN` | After 0004 it only read Search Console and GA4: a whole service, its sign-in and an OAuth client for one data feed | Search Console through `GSC_SERVICE_ACCOUNT`, which the score gate's site run already uses. GA4 is read in the GA4 web app |
| Claude web search on the Anthropic key (about $0.01 a search) | Paid per search | DuckDuckGo through the [ddgs](https://pypi.org/project/ddgs/) library: free, no key, India region |
| `PSI_API_KEY` | Core Web Vitals is skipped when absent; the example passed the gate without it | Nothing |
| `GEMINI_API_KEY`, `PERPLEXITY_API_KEY` | Paid AI citation tracking; GEO coverage stays about 54%, above the 45% minimum | Nothing |

## Keys that stay

| Key | Why it stays |
|---|---|
| `ANTHROPIC_API_KEY` | Runs every agent |
| `DATABASE_URL` | Content Service store: articles, claims, approvals |
| `STARSTELL_*_API_URL` / `_KEY` (bots, CMS) | StarsTell's own knowledge and publishing |
| `GOOGLE_AI_API_KEY`, `OPENAI_API_KEY` | Image model test in Phase 2; only the winner stays |
| `GSC_SERVICE_ACCOUNT` | Search Console: the one Google credential |
| `INDEXNOW_KEY` | A string we generate, not an account |

## What we give up

- ddgs reads public search pages without an official API. It can be rate limited or break when a search engine changes its page; the tool then tells the agent to retry or work from what it has. Results are DuckDuckGo's, which differ somewhat from Google's top 10.
- GA4 data is not in the agents' hands; the analyst works from Search Console clicks and impressions.
- No Core Web Vitals or AI citation rates in the score.

## Revisit when

Free search is blocked often enough to stall research (add a free-tier search API such as Brave Search, one key), or the analyst needs GA4 conversions inside the pipeline.
