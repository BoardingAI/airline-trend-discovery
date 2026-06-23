# Airline Trend Discovery

A read-only travel intelligence pipeline that surfaces emerging trends from
public discussions in the points, miles, airline, hotel, and travel
communities. Reddit is one of several public sources it analyzes.

It reads recent public posts from a curated set of travel subreddits, filters
out low-signal content, clusters corroborating first-hand reports, and produces
concise trend summaries that link back to the original discussions.

> **Status: awaiting Reddit API access.** The integration is complete but the
> project is pending approval of its Reddit API request. Until credentials are
> issued, live runs stop early with a clear message and the analysis stages can
> be exercised with `--dry-run`. See [docs/REDDIT_API.md](docs/REDDIT_API.md).

## What it does

- **Reads** public posts and comments from selected travel subreddits via
  Reddit's official API. Read-only, OAuth2 client-credentials flow.
- **Filters** out memes, jokes, politics, beginner questions, and pure opinion.
- **Clusters** independent posts that report the same thing, because a trend
  needs corroboration, not a single anecdote.
- **Summarizes** each cluster into an aggregate, attribution-first summary that
  links back to Reddit.

## What it deliberately does not do

This application is read-only by construction. There is no code path that posts,
comments, votes, takes moderator actions, or sends messages. It does not
reproduce full threads, archive content at scale, or position itself as a
substitute for visiting Reddit. See [docs/DATA_HANDLING.md](docs/DATA_HANDLING.md).

## Quick start

```bash
npm install              # no runtime dependencies; sets up scripts
cp .env.example .env     # then fill in credentials once issued

# Exercise the analysis pipeline on the bundled sample (no API key needed):
npm run discover -- --dry-run

# Check whether credentials are configured:
npm run check-auth
```

Once a Reddit API key is issued and placed in `.env`:

```bash
npm run discover         # one read-only discovery cycle against live data
npm start                # scheduled mode: poll on an interval
```

## Project layout

```
src/
  main.js              entry point + orchestration (fetch -> filter -> cluster -> summarize)
  config.js            env loading and credential detection
  sample-data.js       synthetic fixture for --dry-run
  reddit/
    client.js          read-only Reddit API client (OAuth2 client-credentials)
    subreddits.js      curated list of travel subreddits + listing limits
  pipeline/
    filter.js          relevance filtering (drops noise, keeps signals)
    cluster.js         token-overlap clustering of corroborating reports
    summarize.js       aggregate, attribution-first trend summaries
docs/
  ARCHITECTURE.md      how the pipeline fits together
  REDDIT_API.md        how the app uses the Reddit API + how to obtain a key
  DATA_HANDLING.md     what is stored, what is not, and why
spec.md                public specification referenced in the API application
```

## Why an external app and not Devvit

Airline Trend Discovery is not a Reddit-native application. It analyzes multiple
public sources (Reddit, travel news, airline and hotel announcements, government
agencies, podcasts, video) with external AI processing and cross-source
clustering, which is beyond the scope of a Reddit-native Devvit app. See
[spec.md](spec.md).

## License

MIT
