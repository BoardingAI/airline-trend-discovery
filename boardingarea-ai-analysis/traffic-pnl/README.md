# AI Traffic P&L

Produces the network's internal evidence for the robots.txt AI crawler policy
decision from **our own** GA4 exports and server logs. Industry benchmarks are
never used as findings; where our data cannot answer something, the workbook
and memo say so explicitly instead of estimating around the gap.

## Status

The analyzer is complete and runnable; **no data has been dropped in yet**, so
it currently reports an empty inventory. It produces real numbers the moment
the files below land in `data/`.

## What to drop into `data/`

| File | Shape | Unlocks |
|---|---|---|
| GA4 exports, one CSV per site (filename = site) or network-wide | rows by **session source / medium**, with **sessions**; optionally date/month, landing page, engagement rate, average engagement time, views | AI referral channel size, monthly growth, landing mix, quality vs organic/direct |
| Server/CDN access logs (`*.log`, `*.log.gz`, Cloudflare JSON lines) | combined log format or JSON with user agent + path + IP | crawler load per bot, crawl-to-referral ratios, compliance check, suspicious-IP heuristic |
| `robots.txt` | the network's current file | compliance check + the "what robots.txt says today" column of the decision table |
| `revenue.csv` (optional) | site, month, revenue and/or rpm | revenue-per-session estimates by channel (labeled assumption) |
| `affiliate*.csv` (optional) | clicks/conversions, ideally with a channel column | affiliate clicks per session by channel |

GA4 UI exports with `#`-comment preambles are handled; column names are matched
fuzzily (e.g. "Session source / medium", "sessionSourceMedium" both work).

## Run

```bash
pip install -r requirements.txt
python analyze.py            # reads ./data, writes ./out
```

Outputs in `out/`:

- `ai-traffic-pnl.xlsx` ... one sheet per section plus Summary; the source of
  record every memo number traces back to
- `ai-referral-share-trend.png`, `crawl-to-refer.png`,
  `engagement-by-channel.png` ... each written only when the data supports it
- `memo.md` ... one page, plain language, no em dashes

## Built-in honesty rules

- AI referral sources counted: chatgpt.com, chat.openai.com, perplexity.ai,
  gemini.google.com, bard.google.com, claude.ai, copilot.microsoft.com,
  you.com, plus `utm_source=chatgpt.com`. DuckDuckGo is reported separately as
  ambiguous because DuckAssist cannot be separated from ordinary search.
- Crawler UAs counted: GPTBot, ClaudeBot, OAI-SearchBot, ChatGPT-User,
  Claude-User, Claude-SearchBot, PerplexityBot, Perplexity-User,
  Meta-ExternalAgent, CCBot, Bytespider, Amazonbot, Googlebot, Bingbot.
  Google-Extended is reported as a stated limitation: Gemini training reads
  via Googlebot and cannot be separated in logs.
- Revenue per session is an allocation estimate (ad revenue distributed in
  proportion to pageviews), not ledger data, and is labeled as such.
- The suspicious-IP list is a volume heuristic; verify against an ASN database
  before calling anything scraping.
