// Airline Trend Discovery - entry point.
//
// Orchestrates the read-only pipeline:
//   fetch (Reddit API) -> filter -> cluster -> summarize -> report
//
// The application is read-only by construction. It never writes to Reddit.
//
// NOTE: This project is awaiting approval of its Reddit API access request.
// Until REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET are configured, live runs
// stop early with a clear message and you can exercise the analysis stages
// with `--dry-run` against the bundled sample fixture.

import { config, hasCredentials } from './config.js';
import { RedditClient, MissingCredentialsError } from './reddit/client.js';
import { SUBREDDITS, LISTING_LIMIT } from './reddit/subreddits.js';
import { filterRelevant } from './pipeline/filter.js';
import { clusterSignals } from './pipeline/cluster.js';
import { summarizeAll } from './pipeline/summarize.js';
import { samplePosts } from './sample-data.js';

function parseArgs(argv) {
  const args = new Set(argv.slice(2));
  return {
    once: args.has('--once'),
    dryRun: args.has('--dry-run'),
    checkAuth: args.has('--check-auth'),
  };
}

// Pull recent posts from every configured subreddit. Read-only.
async function fetchAllPosts(client) {
  const all = [];
  for (const subreddit of SUBREDDITS) {
    try {
      const posts = await client.getNewPosts(subreddit, LISTING_LIMIT);
      all.push(...posts);
      console.log(`  r/${subreddit}: ${posts.length} posts`);
    } catch (err) {
      console.warn(`  r/${subreddit}: skipped (${err.message})`);
    }
  }
  return all;
}

// The analysis half of the pipeline. Pure functions, no network access, so it
// runs identically on live data or the bundled sample.
function analyze(posts) {
  const relevant = filterRelevant(posts);
  console.log(`Relevant signals: ${relevant.length} / ${posts.length} posts`);

  const clusters = clusterSignals(relevant);
  console.log(`Corroborated trends: ${clusters.length}`);

  return summarizeAll(clusters);
}

function report(trends) {
  if (trends.length === 0) {
    console.log('\nNo corroborated trends in this cycle.');
    return;
  }
  console.log('\n=== Emerging travel trends ===\n');
  for (const t of trends) {
    console.log(`- ${t.headline}`);
    console.log(
      `  ${t.corroboratingReports} reports | r/${t.subreddits.join(', r/')}`
    );
    console.log(`  top source: ${t.sources[0].permalink}`);
  }
}

async function runOnce() {
  if (!hasCredentials()) {
    throw new MissingCredentialsError();
  }
  console.log('Fetching recent posts from Reddit...');
  const client = new RedditClient();
  const posts = await fetchAllPosts(client);
  report(analyze(posts));
}

function runDryRun() {
  console.log('Dry run: analyzing bundled sample fixture (no API calls).\n');
  report(analyze(samplePosts));
}

async function main() {
  const opts = parseArgs(process.argv);

  if (opts.checkAuth) {
    if (hasCredentials()) {
      console.log('Reddit API credentials are present.');
      console.log(`User-Agent: ${config.reddit.userAgent}`);
    } else {
      console.log('Reddit API credentials are NOT configured.');
      console.log(
        'This project is awaiting approval of its API access request. '
      );
      console.log('See .env.example and docs/REDDIT_API.md.');
      process.exitCode = 1;
    }
    return;
  }

  if (opts.dryRun) {
    runDryRun();
    return;
  }

  try {
    if (opts.once) {
      await runOnce();
    } else {
      // Scheduled mode: poll on an interval. Falls through to runOnce, which
      // is where the credential check lives.
      console.log(
        `Scheduler: polling every ${config.pollIntervalMinutes} minutes. ` +
          'Ctrl+C to stop.'
      );
      await runOnce();
      setInterval(
        () => runOnce().catch((e) => console.error(e.message)),
        config.pollIntervalMinutes * 60_000
      );
    }
  } catch (err) {
    if (err instanceof MissingCredentialsError) {
      console.error(`\n${err.message}\n`);
      console.error('Try the analysis pipeline without a key:');
      console.error('  npm run discover -- --dry-run\n');
      process.exitCode = 1;
      return;
    }
    throw err;
  }
}

main();
