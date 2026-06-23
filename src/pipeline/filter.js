// Relevance filtering.
//
// The pipeline intentionally discards low-signal content: memes, jokes,
// political threads, beginner questions, and pure opinion. We keep posts that
// read like first-hand, corroborable travel reports. This is a coarse
// heuristic pass; the clustering stage does the heavier lifting.

const NOISE_PATTERNS = [
  /\bmeme\b/i,
  /\bshitpost\b/i,
  /\b(politics|political|election)\b/i,
  /\b(eli5|noob|newbie|beginner|first time flyer)\b/i,
  /^(what|which|should i|can i|is it worth)\b.*\?$/i, // basic Q&A
];

// Words that suggest a concrete, reportable travel data point.
const SIGNAL_PATTERNS = [
  /\b(upgrade|award|availability|devaluation|enhancement)\b/i,
  /\b(retention offer|elite|status match|companion)\b/i,
  /\b(lounge|security|tsa|customs|gate|delay|irrops)\b/i,
  /\b(points|miles|transfer bonus|redemption|saver)\b/i,
  /\b(now|just|today|this week|as of)\b/i, // recency / first-hand framing
];

function looksLikeNoise(text) {
  return NOISE_PATTERNS.some((re) => re.test(text));
}

function signalScore(text) {
  return SIGNAL_PATTERNS.reduce((n, re) => n + (re.test(text) ? 1 : 0), 0);
}

// Returns the subset of posts that look like genuine travel signals, each
// annotated with a heuristic signalScore used downstream.
export function filterRelevant(posts) {
  const kept = [];
  for (const post of posts) {
    const text = `${post.title}\n${post.selftext}`;
    if (looksLikeNoise(text)) continue;
    const score = signalScore(text);
    if (score === 0) continue;
    kept.push({ ...post, signalScore: score });
  }
  return kept;
}
