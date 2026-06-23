// A small, synthetic fixture so the analysis pipeline can be demonstrated
// end-to-end without live Reddit access. These are NOT real Reddit posts;
// they are hand-written examples shaped like the data the API returns, so the
// filter/cluster/summarize stages can be exercised while the API request is
// pending approval.

export const samplePosts = [
  {
    id: 's1',
    subreddit: 'delta',
    title: 'Delta now clearing complimentary upgrades 72h out as of today',
    selftext:
      'Just got upgraded three days before departure on a domestic fare. ' +
      'Never used to clear this early for me.',
    score: 142,
    numComments: 53,
    createdUtc: 1_700_000_000,
    permalink: 'https://www.reddit.com/r/delta/comments/s1/example',
  },
  {
    id: 's2',
    subreddit: 'awardtravel',
    title: 'Anyone else seeing Delta upgrades clear earlier this week?',
    selftext:
      'My upgrade cleared 72 hours out, which is new. Several friends ' +
      'reported the same on recent flights.',
    score: 88,
    numComments: 31,
    createdUtc: 1_700_001_000,
    permalink: 'https://www.reddit.com/r/awardtravel/comments/s2/example',
  },
  {
    id: 's3',
    subreddit: 'churning',
    title: 'Chase retention offer data point: 20k points to keep Sapphire',
    selftext:
      'Called retention today and got 20,000 points to keep the card. ' +
      'Posting as a data point for the trend.',
    score: 64,
    numComments: 22,
    createdUtc: 1_700_002_000,
    permalink: 'https://www.reddit.com/r/churning/comments/s3/example',
  },
  {
    id: 's4',
    subreddit: 'CreditCards',
    title: 'Got a 20k retention offer on Sapphire Preferred this week',
    selftext:
      'Another retention offer data point. They offered 20,000 points now ' +
      'when I called about the annual fee.',
    score: 51,
    numComments: 18,
    createdUtc: 1_700_003_000,
    permalink: 'https://www.reddit.com/r/CreditCards/comments/s4/example',
  },
  {
    id: 's5',
    subreddit: 'travel',
    title: 'Funniest airport meme I have seen all year',
    selftext: 'This meme about layovers is too real lol',
    score: 999,
    numComments: 200,
    createdUtc: 1_700_004_000,
    permalink: 'https://www.reddit.com/r/travel/comments/s5/example',
  },
  {
    id: 's6',
    subreddit: 'Flights',
    title: 'Should I book a basic economy fare for my first trip?',
    selftext: 'Beginner question, never flown before, what do you think?',
    score: 12,
    numComments: 40,
    createdUtc: 1_700_005_000,
    permalink: 'https://www.reddit.com/r/Flights/comments/s6/example',
  },
];
