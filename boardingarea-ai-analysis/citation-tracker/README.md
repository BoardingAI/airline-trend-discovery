# AI Citation Share Tracker

Measures how often BoardingArea network blogs appear in AI assistant answers,
using a fixed basket of 60 reader-style prompts. Run it once as a **baseline
before** the robots.txt v2.2 change and **monthly after**, and the trend chart
shows whether blocking AI training bots moved our answer-surface visibility.

## What it measures (and does not)

- **Citation share**: of all cited/linked URLs in the assistants' answers, the
  share that point at our network domains, per engine and per prompt category.
- **Appearance rate**: share of prompts where a network blog is either cited or
  name-mentioned without a link ("uncited brand mention").
- It does **not** measure traffic, clicks, or revenue. It measures visibility
  on the answer surface only.
- Assistants are non-deterministic. Every prompt runs **3 times per engine**
  and every metric is reported as a min/median/max range across repetitions,
  never as a single count.

## One-time setup

```bash
cd boardingarea-ai-analysis/citation-tracker
pip install -r requirements.txt
cp .env.example .env        # add whichever API keys you have

# IMPORTANT: replace the starter domain list with the official roster.
# Paste the ~95 network domains (one per line, optionally
# "domain | Display Name | alias") into network-domains.txt, then:
python make_domains.py network-domains.txt
```

`domains.json` ships with an **unverified starter list** of well-known network
blogs assembled from public knowledge; the tracker warns until it is replaced.
Any `*.boardingarea.com` subdomain is always counted as ours regardless, so
hosted blogs are covered even before the official list is loaded.

## Monthly run command

```bash
python tracker.py run --yes && python tracker.py score
```

That is the whole monthly ritual. `run` prints a cost estimate first (aborts
above the $20 budget unless `--force`), queries every engine it has a key for,
and caches every raw response to `runs/<date>/raw/` so runs are resumable and
re-scorable. `score` writes `runs/<date>/citation-share-<date>.xlsx` plus
`summary.json`, and once two or more scored runs exist it also refreshes
`runs/trend.png`.

Useful variations:

```bash
python tracker.py estimate                      # cost preview, no calls
python tracker.py run --engines openai,anthropic --reps 2
python tracker.py score --date 2026-08-27       # re-score an old run
python tracker.py trend                         # redraw the trend chart
```

## Engines

| Engine | API | Citation source |
|---|---|---|
| openai | Responses API with `web_search` tool | `url_citation` annotations |
| perplexity | `chat/completions` (`sonar`) | `citations` / `search_results` URLs |
| gemini | Gemini with Google Search grounding | grounding chunk source domains |
| anthropic | Messages API with web search tool | citations attached to answer text |

Notes: Gemini grounding returns redirect URLs; the tracker uses the grounding
chunk's source domain/title instead, so Gemini citations resolve to domains,
not full article URLs. For Anthropic, only citations attached to the answer
text count; pages the model merely searched are not citations.

## Honesty constraints (bake these into any writeup)

1. Ranges, not point estimates; three reps per prompt per engine.
2. Answer-surface visibility is not traffic; do not present shares as sessions.
3. The prompt basket is fixed; never reword a prompt (retire and replace, with
   a note, if one becomes obsolete).
4. Engine model versions change under us; the model used is recorded in every
   cached response so shifts can be attributed.
5. Keep runs monthly and dated; the baseline run must predate the robots.txt
   change to mean anything.
