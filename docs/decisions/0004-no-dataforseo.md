# 0004: No DataForSEO

- Status: Decided by the StarsTell team, 30/11/2026
- Amends: [0001](0001-stack.md)
- Amended by: [0005](0005-fewer-keys.md): web search is now Gemini with Google Search (free tier), and OpenSEO is dropped

## Decision

DataForSEO is not used. `DATAFORSEO_API_KEY` is removed from the configuration.

| Job | Before | Now |
|---|---|---|
| Keyword ideas | OpenSEO keyword tools (DataForSEO) | Google Autocomplete, per language, free, no key |
| Competitor top results | OpenSEO SERP tools (DataForSEO) | Claude web search on the Anthropic key, about $0.01 per search |
| Studying competitor pages | Web fetch | Page reader tool (unchanged in spirit) |
| Our own rankings, clicks, impressions | OpenSEO with Search Console | Unchanged |
| Score gate authority checks | Optional DataForSEO | Not measured; they never blocked the gate |

## What we give up

- Search volume and keyword difficulty numbers: topics are chosen from autocomplete demand, competitor coverage and Search Console once pages are live.
- Competitor ranking data (which keywords AstroTalk or AstroSage rank for), backlinks and daily rank tracking for keywords we do not yet rank for.

## Revisit when

Topic choice needs volume numbers to prioritise, or the content calendar grows past what judgement plus Search Console can rank. DataForSEO is pay per call with no subscription, so adding it back is one key.
