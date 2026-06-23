# Airline Trend Discovery

A read-only travel intelligence platform that identifies emerging trends across
public discussions in the points, miles, airline, hotel, and travel
communities. This repository documents how the application uses Reddit's
official API as one of several public data sources.

This document is the public specification referenced in our Reddit API
application. It describes what the application does, what it deliberately does
not do, and how it operates as a responsible citizen of the Reddit ecosystem.

---

## Summary

Airline Trend Discovery (operated as **Mileslink**) reads publicly available
posts and comments from selected travel-related subreddits and analyzes large
volumes of discussion to surface meaningful patterns for frequent travelers:
emerging airline policy changes, award availability trends, loyalty program
developments, airport operations, travel technology updates, and
traveler-reported experiences.

The goal is to help travelers discover important developments that would
otherwise stay buried across many individual threads. Where a discussion is
relevant, users are pointed back to the original Reddit conversation so they
can read it in full and participate directly with the community.

**The application is strictly read-only.** It does not post comments, create
submissions, vote, perform moderator actions, or send direct messages.

---

## Design principles

The application is built to align with the qualities Reddit looks for when
evaluating an API integration:

- **Respect for Reddit communities.** We summarize signals, we do not speak for
  or to communities.
- **No republishing or replacing Reddit.** We do not reproduce threads at scale
  or position ourselves as a substitute for visiting Reddit.
- **Attribution over scraping.** Relevant trends link back to the source
  discussion to drive traffic to Reddit.
- **Adding value, not spam.** Nothing is ever written back to the platform.
- **Responsible API usage.** Access is periodic, rate-limit-aware, and uses
  Reddit's official API exclusively.

---

## What benefit does the application provide to Redditors?

Mileslink uses Reddit as one of several sources to identify emerging trends,
first-hand travel experiences, and developing consensus within the points,
miles, airline, hotel, and travel communities.

The purpose is not to republish Reddit discussions or replace the Reddit
experience. Instead, Mileslink analyzes large volumes of publicly available
discussions to identify meaningful patterns that may be valuable to frequent
travelers, such as emerging airline policy changes, award availability trends,
loyalty program developments, airport operations, travel technology updates,
and traveler-reported experiences.

By identifying these signals early, Mileslink helps travelers discover important
developments that may otherwise remain buried across many individual
discussions. When appropriate, users are encouraged to visit Reddit to read the
original conversations and participate directly with the community.

The application does not post comments, create submissions, vote, message users,
or otherwise interact with Reddit communities. It is a read-only intelligence
platform that summarizes trends rather than reproducing discussions.

---

## What does the application do on the Reddit platform?

Mileslink periodically reads publicly available posts and comments from selected
travel-related subreddits using Reddit's official API.

It performs automated analysis to identify clusters of similar first-hand
reports, emerging traveler experiences, and developing consensus across multiple
independent discussions. Examples include:

- Multiple travelers independently reporting a new airline upgrade behavior.
- Several users confirming changes in award availability or pricing.
- Repeated reports of airport security or lounge operational changes.
- Emerging consensus regarding hotel elite benefits or credit card retention
  offers.
- Traveler data points indicating a possible loyalty program enhancement or
  devaluation.

The application intentionally filters out memes, jokes, political discussions,
beginner questions, duplicate posts, and opinion-only content. It focuses on
first-hand travel experiences and corroborated information rather than
individual opinions.

Mileslink does not display full Reddit threads, reproduce comments at scale,
archive Reddit content, or present Reddit as a substitute for visiting the
platform. Instead, it produces concise intelligence summaries describing
emerging travel trends, and stores only the metadata and analysis necessary to
identify patterns and generate aggregate summaries.

The application is read-only and will not submit posts, comments, votes,
moderator actions, or direct messages.

---

## Why not build on Devvit?

Mileslink is not a Reddit-native application. It is an external travel
intelligence platform that analyzes information from multiple public sources,
including Reddit, travel news sites, airline and hotel announcements, government
agencies, podcasts, and video content.

The application requires external AI processing, cross-source signal clustering,
historical trend analysis, and integration with non-Reddit data sources. These
capabilities extend beyond the scope of a Reddit-native Devvit application.

---

## Source code and platform

The application runs on our own backend. The public platform is:

- Website: https://mileslink.com
- Developer information: https://mileslink.com/developers

This repository documents how the platform accesses Reddit's API.

---

## Data handling and API usage

- **Access method:** Reddit's official API only. No scraping of rendered pages.
- **Scope:** Read-only access to public posts and comments in selected
  travel-related subreddits.
- **Cadence:** Periodic polling that respects Reddit's published rate limits.
- **Storage:** Only the metadata and derived analysis required to detect and
  summarize trends. Full threads and comments are not archived or republished.
- **Attribution:** Surfaced trends link back to the originating Reddit
  discussions.
