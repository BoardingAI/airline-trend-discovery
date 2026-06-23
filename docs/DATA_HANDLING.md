# Data handling

Airline Trend Discovery is built to be a good citizen of the Reddit ecosystem.
This document states plainly what the application stores, what it does not, and
why.

## What is stored

Only the minimum needed to detect and summarize trends:

- **Lightweight post metadata:** id, subreddit, title, score, comment count,
  creation timestamp, and the permalink back to Reddit.
- **Derived analysis:** the heuristic `signalScore`, cluster membership, and the
  aggregate trend summaries the pipeline produces.

## What is not stored

- Full Reddit threads are not archived.
- Comment bodies are not stored or reproduced at scale. Comments are read only
  to assess corroboration and are not retained verbatim.
- No user profiles, user history, or personal data are collected.

## How content is presented

- Output is a **concise trend summary**, not a reproduction of Reddit content.
- Every surfaced trend **links back to the original discussion** so users go to
  Reddit to read it in full and participate directly.
- The application never presents itself as a substitute for visiting Reddit.

## Read-only guarantee

The Reddit client (`src/reddit/client.js`) exposes only read methods. There is
no code path that can post, comment, vote, take moderator actions, or send
messages. This is enforced by omission: the write capability simply is not
implemented.

## Secrets

API credentials are read from the environment via `.env`, which is gitignored.
No secrets are committed to source control. See `.env.example` for the expected
variables.
