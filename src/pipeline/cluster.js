// Signal clustering.
//
// A single post is an anecdote; many independent posts saying the same thing
// are a trend. This stage groups related posts so the summarizer can report
// "several travelers independently observed X" rather than echoing one thread.
//
// The implementation here is a lightweight token-overlap clustering pass. In
// production this is where cross-source AI embedding similarity plugs in, but
// the overlap heuristic keeps the repo dependency-free and inspectable.

const STOPWORDS = new Set([
  'the', 'a', 'an', 'and', 'or', 'but', 'to', 'of', 'in', 'on', 'for', 'with',
  'is', 'are', 'was', 'were', 'i', 'my', 'me', 'you', 'it', 'this', 'that',
  'just', 'now', 'today', 'has', 'have', 'had', 'at', 'as', 'be', 'by', 'from',
]);

function tokenize(text) {
  return new Set(
    text
      .toLowerCase()
      .replace(/[^a-z0-9\s]/g, ' ')
      .split(/\s+/)
      .filter((w) => w.length > 2 && !STOPWORDS.has(w))
  );
}

function jaccard(a, b) {
  let intersection = 0;
  for (const t of a) if (b.has(t)) intersection++;
  const union = a.size + b.size - intersection;
  return union === 0 ? 0 : intersection / union;
}

// Groups posts whose token sets are similar above `threshold`. Returns an
// array of clusters, each { posts, subreddits, size }.
export function clusterSignals(posts, threshold = 0.18) {
  const tokenized = posts.map((p) => ({
    post: p,
    tokens: tokenize(`${p.title} ${p.selftext}`),
  }));

  const clusters = [];
  for (const item of tokenized) {
    let placed = false;
    for (const cluster of clusters) {
      const sim = jaccard(item.tokens, cluster.centroid);
      if (sim >= threshold) {
        cluster.members.push(item);
        // Merge tokens into the running centroid set.
        for (const t of item.tokens) cluster.centroid.add(t);
        placed = true;
        break;
      }
    }
    if (!placed) {
      clusters.push({ centroid: new Set(item.tokens), members: [item] });
    }
  }

  return clusters
    .map((c) => {
      const posts = c.members.map((m) => m.post);
      const subreddits = [...new Set(posts.map((p) => p.subreddit))];
      return { posts, subreddits, size: posts.length };
    })
    // A trend needs corroboration: at least two independent posts.
    .filter((c) => c.size >= 2)
    .sort((a, b) => b.size - a.size);
}
