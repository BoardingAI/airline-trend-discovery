# Architecture

Airline Trend Discovery is a linear, read-only pipeline. Each stage is a small,
inspectable module with a single responsibility. The network half (fetch) is
isolated from the analysis half (filter, cluster, summarize) so the analysis can
run identically on live API data or the bundled sample fixture.

```
                 Reddit API (read-only, OAuth2)
                          |
                          v
   +--------+      +-----------+      +-----------+      +-------------+
   | fetch  | ---> |  filter   | ---> |  cluster  | ---> |  summarize  |
   +--------+      +-----------+      +-----------+      +-------------+
   recent posts    drop noise,        group           aggregate,
   per subreddit   keep signals       corroborating    attribution-first
                                      reports          trend summaries
                          |
                          v
                       report
```

## Stages

### 1. Fetch - `src/reddit/client.js`, `src/reddit/subreddits.js`

A thin Reddit client authenticates with the OAuth2 client-credentials grant
(appropriate for an app that reads public content and never acts as a user) and
pulls recent posts from each subreddit in the curated list. The client exposes
only `getNewPosts` and `getComments`. There is intentionally no write method.

Rate limiting is respected by reading Reddit's `x-ratelimit-remaining` and
`x-ratelimit-reset` response headers and backing off when the remaining budget
is low.

### 2. Filter - `src/pipeline/filter.js`

A coarse heuristic pass discards memes, jokes, political threads, beginner
questions, and pure opinion, then keeps posts that contain concrete,
reportable travel signals (upgrades, award availability, retention offers,
operational changes, recency cues). Each kept post is annotated with a
`signalScore`.

### 3. Cluster - `src/pipeline/cluster.js`

A single post is an anecdote; many independent posts saying the same thing are a
trend. This stage groups posts by token-overlap similarity (Jaccard over a
stopword-filtered token set) and keeps only clusters with at least two
independent reports. This is the seam where production swaps in cross-source AI
embedding similarity; the overlap heuristic keeps the repo dependency-free and
auditable.

### 4. Summarize - `src/pipeline/summarize.js`

Each cluster becomes an aggregate summary: a headline, how many independent
reports corroborate it, which communities they came from, and links back to the
source discussions. Only aggregate metadata and links are retained; full threads
and comment bodies are never stored or reproduced at scale.

## Operating modes

`src/main.js` supports:

- `--dry-run` - run the analysis stages against the bundled sample fixture with
  no network access. Useful while the API request is pending.
- `--check-auth` - report whether credentials are configured.
- `--once` - perform exactly one live discovery cycle.
- default - scheduled mode, polling on `POLL_INTERVAL_MINUTES`.

## Design constraints

- **Read-only by construction.** No module can write to Reddit; the capability
  simply does not exist in the client.
- **No runtime dependencies.** The pipeline runs on stock Node 18+ so a reviewer
  can read every line that touches the API.
- **Credentials never in source.** All secrets come from the environment via
  `.env`, which is gitignored.
