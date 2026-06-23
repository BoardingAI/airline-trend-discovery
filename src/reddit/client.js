// Thin, read-only client for Reddit's official API.
//
// Authentication uses the OAuth2 client-credentials grant, which is the
// appropriate flow for an application that reads public content and never
// acts on behalf of a user. The client exposes ONLY read operations. There
// is deliberately no method to submit, comment, vote, or message.

import { config, hasCredentials } from '../config.js';

export class MissingCredentialsError extends Error {
  constructor() {
    super(
      'Reddit API credentials are not configured. The application is ' +
        'awaiting approval of its API access request. Set REDDIT_CLIENT_ID ' +
        'and REDDIT_CLIENT_SECRET (see .env.example) once a key is issued.'
    );
    this.name = 'MissingCredentialsError';
  }
}

export class RedditClient {
  constructor() {
    this._token = null;
    this._tokenExpiresAt = 0;
  }

  // Exchange the app credentials for a short-lived bearer token.
  async _authenticate() {
    if (!hasCredentials()) throw new MissingCredentialsError();

    const now = Date.now();
    if (this._token && now < this._tokenExpiresAt - 60_000) {
      return this._token;
    }

    const basic = Buffer.from(
      `${config.reddit.clientId}:${config.reddit.clientSecret}`
    ).toString('base64');

    const res = await fetch(config.reddit.tokenUrl, {
      method: 'POST',
      headers: {
        Authorization: `Basic ${basic}`,
        'Content-Type': 'application/x-www-form-urlencoded',
        'User-Agent': config.reddit.userAgent,
      },
      body: 'grant_type=client_credentials',
    });

    if (!res.ok) {
      throw new Error(`Reddit auth failed: ${res.status} ${res.statusText}`);
    }

    const json = await res.json();
    this._token = json.access_token;
    this._tokenExpiresAt = now + json.expires_in * 1000;
    return this._token;
  }

  // Internal GET against the OAuth API host, with the required User-Agent and
  // basic rate-limit courtesy (honors Reddit's reset headers).
  async _get(path, params = {}) {
    const token = await this._authenticate();
    const url = new URL(path, config.reddit.apiBase);
    for (const [k, v] of Object.entries(params)) {
      url.searchParams.set(k, String(v));
    }

    const res = await fetch(url, {
      headers: {
        Authorization: `Bearer ${token}`,
        'User-Agent': config.reddit.userAgent,
      },
    });

    const remaining = Number(res.headers.get('x-ratelimit-remaining'));
    if (!Number.isNaN(remaining) && remaining < 2) {
      const resetSeconds = Number(res.headers.get('x-ratelimit-reset') || 1);
      await new Promise((r) => setTimeout(r, (resetSeconds + 1) * 1000));
    }

    if (!res.ok) {
      throw new Error(`Reddit GET ${path} failed: ${res.status}`);
    }
    return res.json();
  }

  // Fetch the most recent posts from a subreddit. Read-only.
  async getNewPosts(subreddit, limit = 50) {
    const data = await this._get(`/r/${subreddit}/new`, { limit });
    return (data?.data?.children || []).map((c) => normalizePost(c.data));
  }

  // Fetch top-level comments for a post. Read-only.
  async getComments(subreddit, postId, limit = 100) {
    const data = await this._get(`/r/${subreddit}/comments/${postId}`, {
      limit,
      depth: 1,
    });
    const listing = Array.isArray(data) ? data[1] : null;
    return (listing?.data?.children || [])
      .filter((c) => c.kind === 't1')
      .map((c) => normalizeComment(c.data));
  }
}

function normalizePost(p) {
  return {
    id: p.id,
    subreddit: p.subreddit,
    title: p.title,
    selftext: p.selftext || '',
    score: p.score,
    numComments: p.num_comments,
    createdUtc: p.created_utc,
    permalink: `https://www.reddit.com${p.permalink}`,
  };
}

function normalizeComment(c) {
  return {
    id: c.id,
    body: c.body || '',
    score: c.score,
    createdUtc: c.created_utc,
  };
}
