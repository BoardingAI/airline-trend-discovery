// Central configuration. Reads from the environment (.env) so that no
// credentials ever live in source control. See .env.example.

import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

// Minimal .env loader so the repo has no runtime dependencies. Lines are
// KEY=VALUE; blank lines and lines starting with # are ignored.
function loadDotEnv() {
  try {
    const here = dirname(fileURLToPath(import.meta.url));
    const envPath = join(here, '..', '.env');
    const raw = readFileSync(envPath, 'utf8');
    for (const line of raw.split('\n')) {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith('#')) continue;
      const eq = trimmed.indexOf('=');
      if (eq === -1) continue;
      const key = trimmed.slice(0, eq).trim();
      const value = trimmed.slice(eq + 1).trim();
      if (!(key in process.env)) process.env[key] = value;
    }
  } catch {
    // No .env file is fine; we fall back to the real environment.
  }
}

loadDotEnv();

// Reddit requires a unique, descriptive User-Agent. We build it from the
// package version and the operator's Reddit username (from .env) rather than
// hardcoding a name, so no placeholder identity ships in source.
const REDDIT_USERNAME = process.env.REDDIT_USERNAME || '';
const APP_VERSION = '0.1.0';

function buildUserAgent() {
  if (process.env.REDDIT_USER_AGENT) return process.env.REDDIT_USER_AGENT;
  const by = REDDIT_USERNAME ? ` (by /u/${REDDIT_USERNAME})` : '';
  return `web:airline-trend-discovery:${APP_VERSION}${by}`;
}

export const config = {
  reddit: {
    clientId: process.env.REDDIT_CLIENT_ID || '',
    clientSecret: process.env.REDDIT_CLIENT_SECRET || '',
    username: REDDIT_USERNAME,
    userAgent: buildUserAgent(),
    // OAuth2 client-credentials endpoint for read-only app access.
    tokenUrl: 'https://www.reddit.com/api/v1/access_token',
    apiBase: 'https://oauth.reddit.com',
  },
  pollIntervalMinutes: Number(process.env.POLL_INTERVAL_MINUTES || 30),
};

// True only when both halves of the API credential are present.
export function hasCredentials() {
  return Boolean(config.reddit.clientId && config.reddit.clientSecret);
}
