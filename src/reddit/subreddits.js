// The curated set of public, travel-related subreddits the pipeline reads.
// These are communities where first-hand award-travel, loyalty-program, and
// operational reports tend to surface. The list is intentionally small and
// topic-focused; we do not crawl Reddit broadly.

export const SUBREDDITS = [
  'awardtravel',
  'churning',
  'CreditCards',
  'Flights',
  'travel',
  'JapanTravel',
  'delta',
  'unitedairlines',
  'AmericanAirlines',
  'PointsAndMiles',
  'hotels',
  'Marriott',
  'hyatt',
  'TravelHacks',
];

// How many listings to pull per subreddit per cycle. Kept small to stay well
// within Reddit's rate limits and because we only need recent activity.
export const LISTING_LIMIT = 50;
