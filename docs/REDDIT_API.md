# Reddit API usage

This document describes exactly how Airline Trend Discovery uses Reddit's
official API, and how to provision credentials once access is approved.

## Current status

The project is **awaiting approval of its Reddit API access request**. The code
path is complete and tested against a sample fixture, but no live calls are made
until `REDDIT_CLIENT_ID` and `REDDIT_CLIENT_SECRET` are configured. Running a
live command without them stops immediately with a clear message:

```
$ npm run check-auth
Reddit API credentials are NOT configured.
This project is awaiting approval of its API access request.
```

## Access model

- **Auth flow:** OAuth2 client-credentials grant against
  `https://www.reddit.com/api/v1/access_token`. This is the correct flow for an
  application that reads public content and never acts on behalf of a user.
- **API host:** all reads go to `https://oauth.reddit.com`.
- **Operations used:** `GET /r/{subreddit}/new` and
  `GET /r/{subreddit}/comments/{id}`. Read-only. No write scopes are requested
  or used.
- **User-Agent:** a unique, descriptive User-Agent is sent on every request, as
  Reddit's API rules require. Format:
  `platform:app-id:version (by /u/username)`.
- **Rate limits:** the client reads `x-ratelimit-remaining` and
  `x-ratelimit-reset` and backs off automatically when the budget is low. Poll
  cadence defaults to once every 30 minutes.

## Obtaining credentials

1. Sign in to Reddit and open <https://www.reddit.com/prefs/apps>.
2. Create an app of type **script** (or **web app** for a hosted backend).
3. Copy the client id and secret.
4. Copy `.env.example` to `.env` and fill in:

   ```
   REDDIT_CLIENT_ID=...
   REDDIT_CLIENT_SECRET=...
   REDDIT_USERNAME=your-username
   ```

   The required User-Agent is built automatically from the app version and
   `REDDIT_USERNAME` (e.g. `web:airline-trend-discovery:0.1.0 (by /u/your-username)`).
   Set `REDDIT_USER_AGENT` only if you want to override it entirely.

5. Verify with `npm run check-auth`, then run `npm run discover`.

## Compliance notes

- The application is read-only. It does not submit posts, comments, votes,
  moderator actions, or direct messages.
- It does not reproduce full threads, archive Reddit content, or present itself
  as a substitute for visiting Reddit.
- Surfaced trends link back to the original discussions to drive attribution.
- See [DATA_HANDLING.md](DATA_HANDLING.md) for what is and is not stored.
