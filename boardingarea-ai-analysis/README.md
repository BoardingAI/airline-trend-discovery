# BoardingArea AI Analysis

Two tools that put BoardingArea's **own numbers** behind the robots.txt
AI-crawler policy decision (block AI training bots vs stay open), replacing
industry proxies (Raptive, Chartbeat, Similarweb) with our GA4, our logs, and a
measurable before/after experiment around the v2.2 rollout.

## 1. `traffic-pnl/` ... the AI Traffic P&L

Analyzes our GA4 exports and server/CDN logs to answer, from our data only:

- how big the AI-assistant referral channel actually is, per site and
  network-wide, and how it is growing
- whether AI referrals are worth anything (engagement, pages/session, and
  labeled revenue-per-session estimates vs organic and direct)
- what each AI company's crawlers take from us, whether they respect our
  robots.txt, and each company's crawl-to-referral ratio
- a single decision table per AI company: what they take, what they send, what
  it is worth, and what our robots.txt currently says to them

**Status: tooling complete, awaiting data.** Drop GA4 exports (and logs, if
available) into `traffic-pnl/data/` and run `python analyze.py`; see its
README for exact file shapes. No data was available in this repository, so no
findings exist yet ... and per the ground rules, no industry benchmark stands
in for them.

## 2. `citation-tracker/` ... the AI citation share experiment

Turns the v2.2 rollout into a measured experiment: a fixed basket of 60
reader-style prompts is run against ChatGPT, Perplexity, Gemini, and Claude
(whichever keys exist), three repetitions each, and scored for how often our
~95 domains are cited or name-mentioned vs thepointsguy.com, nerdwallet.com,
bankrate.com, upgradedpoints.com, reddit.com, and everything else.

Baseline before flipping v2.2, re-run monthly after:

```bash
cd citation-tracker
python tracker.py run --yes && python tracker.py score
```

**Status: complete and runnable.** Two inputs are still needed before the
baseline run: API keys in `.env`, and the official network domain list
(`domains.json` ships with a clearly-flagged starter list; replace it with
`python make_domains.py network-domains.txt` once the roster is pasted in).

## Why both

The P&L ends the "industry data says" debate with "our GA4 says". The tracker
converts the block-training / keep-search-open decision from a bet into an
experiment with a monthly scoreboard: whichever way citation share moves after
v2.2, we will be measuring it, which no public study has done.
