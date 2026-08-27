#!/usr/bin/env python3
"""BoardingArea AI citation share tracker.

Measures how often BoardingArea network blogs are cited (linked) or mentioned
(named without a link) in the answers of AI assistants, using a fixed basket of
reader-style prompts. Run once as a baseline before the robots.txt change and
monthly afterwards; comparing runs shows whether the change moved our
answer-surface visibility.

What this measures and does not measure: it measures visibility on the answer
surface of each assistant (citation share and brand mention share). It does NOT
measure traffic, clicks, or revenue. Assistants are non-deterministic, so each
prompt is run 3 times per engine and results are reported as ranges across
repetitions, never as single counts.

Subcommands:
    python tracker.py estimate                 # cost estimate for a full run
    python tracker.py run [--yes] [--date D] [--engines a,b] [--reps N]
    python tracker.py score [--date D]         # score cached raw responses -> xlsx
    python tracker.py trend                    # trend chart once 2+ runs exist

Engines are auto-detected from API keys in .env / the environment:
    OPENAI_API_KEY      -> OpenAI Responses API with web_search
    PERPLEXITY_API_KEY  -> Perplexity API (sonar)
    GEMINI_API_KEY      -> Google Gemini with Google Search grounding
    ANTHROPIC_API_KEY   -> Anthropic API with web search

Raw responses are cached to runs/<date>/raw/<engine>/<prompt>_rep<n>.json, so
an interrupted run resumes where it left off and scoring can always be re-run
against the exact responses of a past run.
"""

import argparse
import json
import os
import re
import statistics
import sys
import time
import urllib.parse
from datetime import date, datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS_DIR = HERE / "runs"
PROMPTS_PATH = HERE / "prompts.json"
DOMAINS_PATH = HERE / "domains.json"

ENGINES = ["openai", "perplexity", "gemini", "anthropic"]
DEFAULT_REPS = 3
DEFAULT_BUDGET_USD = 20.0

# Rough per-call cost estimates in USD (model tokens + provider search fees).
# These are planning numbers, not billing data; adjust as pricing changes.
EST_COST_PER_CALL = {
    "openai": 0.015,
    "perplexity": 0.010,
    "gemini": 0.020,
    "anthropic": 0.030,
}

ENGINE_KEY_VARS = {
    "openai": "OPENAI_API_KEY",
    "perplexity": "PERPLEXITY_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
}

# Model defaults, overridable from the environment so the tracker can follow
# what a typical consumer of each assistant actually gets.
OPENAI_MODEL = os.environ.get("TRACKER_OPENAI_MODEL", "gpt-5")
PERPLEXITY_MODEL = os.environ.get("TRACKER_PERPLEXITY_MODEL", "sonar")
GEMINI_MODEL = os.environ.get("TRACKER_GEMINI_MODEL", "gemini-2.5-flash")
ANTHROPIC_MODEL = os.environ.get("TRACKER_ANTHROPIC_MODEL", "claude-opus-5")
ANTHROPIC_WEB_SEARCH_TYPE = os.environ.get(
    "TRACKER_ANTHROPIC_WEB_SEARCH_TYPE", "web_search_20260209"
)

SECONDS_BETWEEN_CALLS = float(os.environ.get("TRACKER_CALL_INTERVAL", "1.0"))
MAX_ATTEMPTS = 4

# Second-level registries where the registrable domain has three labels.
CC_SLD = {
    "co.uk", "org.uk", "me.uk", "ac.uk", "com.au", "net.au", "org.au",
    "co.nz", "co.jp", "or.jp", "ne.jp", "com.br", "com.mx", "co.in",
    "com.sg", "com.hk", "co.za", "com.tr", "com.ar",
}


# ---------------------------------------------------------------------------
# config loading
# ---------------------------------------------------------------------------

def load_env() -> None:
    """Minimal .env loader; real environment variables win over the file."""
    env_path = HERE / ".env"
    if not env_path.exists():
        return
    for raw in env_path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip("'\"")
        if key and key not in os.environ:
            os.environ[key] = value


def load_prompts() -> list[dict]:
    data = json.loads(PROMPTS_PATH.read_text())
    return [p for p in data["prompts"] if not p.get("retired")]


def load_domains() -> dict:
    data = json.loads(DOMAINS_PATH.read_text())
    if data.get("_meta", {}).get("ours_is_placeholder"):
        print(
            "WARNING: domains.json still contains the unverified STARTER list of "
            "network domains. Replace it with the official roster via "
            "make_domains.py before treating a run as the baseline.",
            file=sys.stderr,
        )
    return data


def available_engines(requested: list[str] | None = None) -> list[str]:
    engines = []
    for engine in requested or ENGINES:
        if engine not in ENGINES:
            sys.exit(f"Unknown engine '{engine}'. Valid: {', '.join(ENGINES)}")
        if os.environ.get(ENGINE_KEY_VARS[engine]):
            engines.append(engine)
    return engines


# ---------------------------------------------------------------------------
# engine calls
# ---------------------------------------------------------------------------

def call_openai(prompt: str) -> dict:
    from openai import OpenAI

    client = OpenAI()
    response = client.responses.create(
        model=OPENAI_MODEL,
        input=prompt,
        tools=[{"type": "web_search"}],
    )
    return response.model_dump(mode="json")


def call_perplexity(prompt: str) -> dict:
    import requests

    response = requests.post(
        "https://api.perplexity.ai/chat/completions",
        headers={
            "Authorization": f"Bearer {os.environ['PERPLEXITY_API_KEY']}",
            "Content-Type": "application/json",
        },
        json={
            "model": PERPLEXITY_MODEL,
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=120,
    )
    response.raise_for_status()
    return response.json()


def call_gemini(prompt: str) -> dict:
    from google import genai
    from google.genai import types

    client = genai.Client()
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())]
        ),
    )
    return response.model_dump(mode="json")


def call_anthropic(prompt: str) -> dict:
    import anthropic

    client = anthropic.Anthropic()
    response = client.messages.create(
        model=ANTHROPIC_MODEL,
        max_tokens=2048,
        tools=[
            {
                "type": ANTHROPIC_WEB_SEARCH_TYPE,
                "name": "web_search",
                "max_uses": 4,
            }
        ],
        messages=[{"role": "user", "content": prompt}],
    )
    return response.to_dict()


CALLERS = {
    "openai": call_openai,
    "perplexity": call_perplexity,
    "gemini": call_gemini,
    "anthropic": call_anthropic,
}


def call_with_retry(engine: str, prompt: str) -> dict:
    last_error: Exception | None = None
    for attempt in range(MAX_ATTEMPTS):
        try:
            return CALLERS[engine](prompt)
        except Exception as exc:  # noqa: BLE001 - engine SDKs raise varied types
            last_error = exc
            delay = 2 ** (attempt + 1)
            print(f"    {engine}: attempt {attempt + 1} failed ({exc}); retrying in {delay}s")
            time.sleep(delay)
    raise RuntimeError(f"{engine} failed after {MAX_ATTEMPTS} attempts") from last_error


# ---------------------------------------------------------------------------
# extraction: raw engine response -> (answer text, cited urls)
# ---------------------------------------------------------------------------

def extract_openai(raw: dict) -> tuple[str, list[str]]:
    text, urls = [], []
    for item in raw.get("output") or []:
        if item.get("type") != "message":
            continue
        for part in item.get("content") or []:
            if part.get("type") == "output_text":
                text.append(part.get("text") or "")
                for ann in part.get("annotations") or []:
                    if ann.get("type") == "url_citation" and ann.get("url"):
                        urls.append(ann["url"])
    return "\n".join(text), urls


def extract_perplexity(raw: dict) -> tuple[str, list[str]]:
    text = ""
    choices = raw.get("choices") or []
    if choices:
        text = (choices[0].get("message") or {}).get("content") or ""
    urls = list(raw.get("citations") or [])
    for result in raw.get("search_results") or []:
        if result.get("url"):
            urls.append(result["url"])
    return text, urls


def extract_gemini(raw: dict) -> tuple[str, list[str]]:
    text, urls = [], []
    for candidate in raw.get("candidates") or []:
        for part in ((candidate.get("content") or {}).get("parts") or []):
            if part.get("text"):
                text.append(part["text"])
        grounding = candidate.get("grounding_metadata") or {}
        for chunk in grounding.get("grounding_chunks") or []:
            web = chunk.get("web") or {}
            # Gemini grounding URIs are vertexaisearch redirect links; the
            # source site usually lives in `domain` (newer SDKs) or `title`.
            source = web.get("domain") or ""
            title = web.get("title") or ""
            if not source and re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", title.lower()):
                source = title.lower()
            urls.append(f"https://{source}" if source else (web.get("uri") or ""))
    return "\n".join(text), [u for u in urls if u]


def extract_anthropic(raw: dict) -> tuple[str, list[str]]:
    # Only citations attached to answer text count; web_search_tool_result
    # blocks are search results the model looked at, not links it cited.
    text, urls = [], []
    for block in raw.get("content") or []:
        if block.get("type") == "text":
            text.append(block.get("text") or "")
            for citation in block.get("citations") or []:
                if citation.get("url"):
                    urls.append(citation["url"])
    return "\n".join(text), urls


EXTRACTORS = {
    "openai": extract_openai,
    "perplexity": extract_perplexity,
    "gemini": extract_gemini,
    "anthropic": extract_anthropic,
}


# ---------------------------------------------------------------------------
# domain bucketing
# ---------------------------------------------------------------------------

def registrable_domain(url: str) -> str:
    host = urllib.parse.urlsplit(url if "//" in url else f"https://{url}").hostname or ""
    host = host.lower().removeprefix("www.")
    labels = host.split(".")
    if len(labels) >= 3 and ".".join(labels[-2:]) in CC_SLD:
        return ".".join(labels[-3:])
    if len(labels) >= 2:
        return ".".join(labels[-2:])
    return host


def full_host(url: str) -> str:
    host = urllib.parse.urlsplit(url if "//" in url else f"https://{url}").hostname or ""
    return host.lower().removeprefix("www.")


class Bucketer:
    def __init__(self, domains: dict):
        self.ours = {d.lower() for d in domains.get("ours", {})}
        self.wildcards = [w.lower() for w in domains.get("_meta", {}).get("wildcard_ours", [])]
        self.competitors = {
            d.lower(): info["bucket"] for d, info in domains.get("competitors", {}).items()
        }
        self.other = domains.get("other_bucket", "other")
        # alias -> domain, for uncited brand mention detection
        self.our_aliases = {
            alias.lower(): d.lower()
            for d, info in domains.get("ours", {}).items()
            for alias in info.get("aliases", [])
        }

    def bucket(self, url: str) -> tuple[str, str]:
        """Return (bucket, identity). Ours keeps the full host as identity so
        hosted *.boardingarea.com blogs stay distinguishable. Roster entries
        may themselves be subdomains (blog.wandr.me), so match the full host,
        the registrable domain, and parent-domain suffixes."""
        host, reg = full_host(url), registrable_domain(url)
        if host in self.ours:
            return "ours", host
        if reg in self.ours:
            return "ours", reg
        for domain in self.ours:
            if host.endswith("." + domain):
                return "ours", domain
        if any(host == w or host.endswith("." + w) for w in self.wildcards):
            return "ours", host
        if reg in self.competitors:
            return self.competitors[reg], reg
        return self.other, reg

    # Aliases too generic to be evidence of a brand mention.
    GENERIC_ALIASES = {"blog", "travel", "miles", "points", "the"}

    def uncited_mentions(self, text: str, cited_domains: set[str]) -> set[str]:
        found = set()
        lowered = text.lower()
        for alias, domain in self.our_aliases.items():
            if len(alias) < 4 or alias in self.GENERIC_ALIASES:
                continue
            if domain in cited_domains:
                continue
            if re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", lowered):
                found.add(domain)
        return found


# ---------------------------------------------------------------------------
# run
# ---------------------------------------------------------------------------

def raw_path(run_date: str, engine: str, prompt_id: str, rep: int) -> Path:
    return RUNS_DIR / run_date / "raw" / engine / f"{prompt_id}_rep{rep}.json"


def print_estimate(engines: list[str], n_prompts: int, reps: int) -> float:
    total = 0.0
    print(f"\nCost estimate ({n_prompts} prompts x {reps} reps per engine):")
    for engine in engines:
        calls = n_prompts * reps
        cost = calls * EST_COST_PER_CALL[engine]
        total += cost
        print(f"  {engine:<11} {calls:>4} calls  ~${cost:6.2f}")
    print(f"  {'total':<11} {'':>4}        ~${total:6.2f}")
    print("  (planning estimate only; see EST_COST_PER_CALL in tracker.py)\n")
    return total


def cmd_estimate(args: argparse.Namespace) -> None:
    engines = available_engines(args.engines)
    if not engines:
        print("No API keys found in .env / environment; nothing to run.")
        print("Keys checked: " + ", ".join(ENGINE_KEY_VARS.values()))
        return
    print_estimate(engines, len(load_prompts()), args.reps)


def cmd_run(args: argparse.Namespace) -> None:
    engines = available_engines(args.engines)
    if not engines:
        sys.exit(
            "No API keys found. Put at least one of "
            + ", ".join(ENGINE_KEY_VARS.values())
            + " in .env (see .env.example)."
        )
    prompts = load_prompts()
    load_domains()  # emits the placeholder warning early

    total = print_estimate(engines, len(prompts), args.reps)
    if total > args.budget and not args.force:
        sys.exit(
            f"Estimated cost ${total:.2f} exceeds the ${args.budget:.2f} budget. "
            "Trim --engines/--reps, or pass --force."
        )
    if not args.yes:
        answer = input("Proceed with the run? [y/N] ").strip().lower()
        if answer not in {"y", "yes"}:
            sys.exit("Aborted.")

    run_date = args.date
    models = {
        "openai": OPENAI_MODEL,
        "perplexity": PERPLEXITY_MODEL,
        "gemini": GEMINI_MODEL,
        "anthropic": ANTHROPIC_MODEL,
    }
    jobs, skipped = [], 0
    for engine in engines:
        for prompt in prompts:
            for rep in range(1, args.reps + 1):
                path = raw_path(run_date, engine, prompt["id"], rep)
                if path.exists():
                    skipped += 1
                else:
                    jobs.append((engine, prompt, rep, path))

    def do_one(job):
        engine, prompt, rep, path = job
        raw = call_with_retry(engine, prompt["text"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(
                {
                    "run_date": run_date,
                    "engine": engine,
                    "model": models[engine],
                    "prompt_id": prompt["id"],
                    "prompt_text": prompt["text"],
                    "category": prompt["category"],
                    "rep": rep,
                    "fetched_at": datetime.now(timezone.utc).isoformat(),
                    "raw": raw,
                },
                indent=2,
                default=str,
            )
        )

    workers = max(1, int(os.environ.get("TRACKER_CONCURRENCY", "6")))
    done = failed = 0
    from concurrent.futures import ThreadPoolExecutor, as_completed

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(do_one, job): job for job in jobs}
        for future in as_completed(futures):
            engine, prompt, rep, _path = futures[future]
            try:
                future.result()
                done += 1
                print(f"  [{done + failed}/{len(jobs)}] [{engine}] {prompt['id']} rep {rep} ok")
            except Exception as exc:  # noqa: BLE001
                failed += 1
                print(f"  [{done + failed}/{len(jobs)}] [{engine}] {prompt['id']} rep {rep} FAILED: {exc}")

    print(f"\nRun {run_date}: {done} new responses, {skipped} cached, {failed} failed.")
    if done or skipped:
        print(f"Now score it: python tracker.py score --date {run_date}")


# ---------------------------------------------------------------------------
# score
# ---------------------------------------------------------------------------

def load_run(run_date: str) -> list[dict]:
    records = []
    raw_dir = RUNS_DIR / run_date / "raw"
    if not raw_dir.exists():
        sys.exit(f"No cached responses under {raw_dir}. Run `python tracker.py run` first.")
    for path in sorted(raw_dir.rglob("*.json")):
        records.append(json.loads(path.read_text()))
    return records


def score_run(run_date: str) -> dict:
    bucketer = Bucketer(load_domains())
    prompts = {p["id"]: p for p in load_prompts()}
    records = load_run(run_date)

    # rows: one per (engine, prompt, rep)
    rows = []
    for record in records:
        extractor = EXTRACTORS[record["engine"]]
        text, urls = extractor(record["raw"])
        cited = {}  # identity -> bucket, deduped within one response
        for url in urls:
            bucket, identity = bucketer.bucket(url)
            cited[identity] = bucket
        our_cited = {i for i, b in cited.items() if b == "ours"}
        our_reg_domains = {registrable_domain(i) for i in our_cited} | our_cited
        mentions = bucketer.uncited_mentions(text, our_reg_domains)
        rows.append(
            {
                "engine": record["engine"],
                "prompt_id": record["prompt_id"],
                "category": record.get("category")
                or prompts.get(record["prompt_id"], {}).get("category", "unknown"),
                "rep": record["rep"],
                "cited": cited,
                "our_cited": sorted(our_cited),
                "uncited_mentions": sorted(mentions),
            }
        )

    engines = sorted({r["engine"] for r in rows})
    categories = sorted({r["category"] for r in rows})
    reps = sorted({r["rep"] for r in rows})

    def share_stats(subset: list[dict]) -> dict:
        """Citation/mention shares per rep basket -> min/median/max ranges."""
        per_rep_share, per_rep_mention = [], []
        for rep in reps:
            rep_rows = [r for r in subset if r["rep"] == rep]
            total_citations = sum(len(r["cited"]) for r in rep_rows)
            ours = sum(len(r["our_cited"]) for r in rep_rows)
            mention_prompts = sum(
                1 for r in rep_rows if r["our_cited"] or r["uncited_mentions"]
            )
            per_rep_share.append(ours / total_citations if total_citations else 0.0)
            per_rep_mention.append(mention_prompts / len(rep_rows) if rep_rows else 0.0)
        return {
            "citation_share": _rng(per_rep_share),
            "appearance_rate": _rng(per_rep_mention),
        }

    def _rng(values: list[float]) -> dict:
        return {
            "min": round(min(values), 4) if values else 0.0,
            "median": round(statistics.median(values), 4) if values else 0.0,
            "max": round(max(values), 4) if values else 0.0,
        }

    by_engine = {e: share_stats([r for r in rows if r["engine"] == e]) for e in engines}
    by_engine_category = {
        e: {
            c: share_stats([r for r in rows if r["engine"] == e and r["category"] == c])
            for c in categories
        }
        for e in engines
    }

    bucket_counts: dict[str, dict[str, int]] = {}
    for row in rows:
        counts = bucket_counts.setdefault(row["engine"], {})
        for bucket in row["cited"].values():
            counts[bucket] = counts.get(bucket, 0) + 1

    our_blog_counts: dict[str, int] = {}
    for row in rows:
        for identity in row["our_cited"]:
            our_blog_counts[identity] = our_blog_counts.get(identity, 0) + 1

    ran_prompts = {r["prompt_id"] for r in rows}
    seen_prompts = {
        r["prompt_id"] for r in rows if r["our_cited"] or r["uncited_mentions"]
    }
    never_appear = sorted(ran_prompts - seen_prompts)

    domain_counts: dict[str, int] = {}
    for row in rows:
        for identity in row["cited"]:
            domain_counts[identity] = domain_counts.get(identity, 0) + 1

    summary = {
        "run_date": run_date,
        "scored_at": datetime.now(timezone.utc).isoformat(),
        "engines": engines,
        "responses": len(rows),
        "network_overall": share_stats(rows),
        "by_engine": by_engine,
        "by_engine_category": by_engine_category,
        "bucket_citation_counts": bucket_counts,
        "our_blogs_cited": dict(sorted(our_blog_counts.items(), key=lambda kv: -kv[1])),
        "prompts_never_appearing": never_appear,
    }
    (RUNS_DIR / run_date / "summary.json").write_text(json.dumps(summary, indent=2))
    write_workbook(run_date, summary, rows, domain_counts, prompts)
    return summary


def write_workbook(run_date, summary, rows, domain_counts, prompts) -> None:
    from openpyxl import Workbook

    wb = Workbook()

    ws = wb.active
    ws.title = "Summary"
    ws.append(["BoardingArea AI citation share", run_date])
    ws.append([])
    ws.append(["Metric definitions"])
    ws.append(["citation_share", "our citations / all citations, computed per repetition; min/median/max across reps"])
    ws.append(["appearance_rate", "share of prompts where we are cited or name-mentioned, per repetition"])
    ws.append(["Scope", "answer-surface visibility only; this is not traffic measurement"])
    ws.append([])
    ws.append(["Engine", "citation_share min", "median", "max", "appearance min", "median", "max"])
    for engine, stats in summary["by_engine"].items():
        cs, ar = stats["citation_share"], stats["appearance_rate"]
        ws.append([engine, cs["min"], cs["median"], cs["max"], ar["min"], ar["median"], ar["max"]])
    overall = summary["network_overall"]
    ws.append(["ALL", overall["citation_share"]["min"], overall["citation_share"]["median"],
               overall["citation_share"]["max"], overall["appearance_rate"]["min"],
               overall["appearance_rate"]["median"], overall["appearance_rate"]["max"]])

    ws = wb.create_sheet("ByCategory")
    ws.append(["Engine", "Category", "citation_share min", "median", "max",
               "appearance min", "median", "max"])
    for engine, cats in summary["by_engine_category"].items():
        for category, stats in cats.items():
            cs, ar = stats["citation_share"], stats["appearance_rate"]
            ws.append([engine, category, cs["min"], cs["median"], cs["max"],
                       ar["min"], ar["median"], ar["max"]])

    ws = wb.create_sheet("Buckets")
    buckets = sorted({b for counts in summary["bucket_citation_counts"].values() for b in counts})
    ws.append(["Engine"] + buckets)
    for engine, counts in summary["bucket_citation_counts"].items():
        ws.append([engine] + [counts.get(b, 0) for b in buckets])

    ws = wb.create_sheet("OurBlogs")
    ws.append(["Blog domain", "Citations across run"])
    for domain, count in summary["our_blogs_cited"].items():
        ws.append([domain, count])
    if not summary["our_blogs_cited"]:
        ws.append(["(no network blog was cited in this run)", 0])

    ws = wb.create_sheet("MissingPrompts")
    ws.append(["Prompt id", "Category", "Prompt", "Status"])
    for prompt_id in summary["prompts_never_appearing"]:
        prompt = prompts.get(prompt_id, {})
        ws.append([prompt_id, prompt.get("category", ""), prompt.get("text", ""),
                   "never cited or mentioned in any engine/rep"])

    ws = wb.create_sheet("AllDomains")
    ws.append(["Domain / host", "Citations across run"])
    for domain, count in sorted(domain_counts.items(), key=lambda kv: -kv[1]):
        ws.append([domain, count])

    ws = wb.create_sheet("PerResponse")
    ws.append(["Engine", "Prompt", "Category", "Rep", "Total citations",
               "Our citations", "Uncited mentions of ours"])
    for row in rows:
        ws.append([row["engine"], row["prompt_id"], row["category"], row["rep"],
                   len(row["cited"]), "; ".join(row["our_cited"]),
                   "; ".join(row["uncited_mentions"])])

    out = RUNS_DIR / run_date / f"citation-share-{run_date}.xlsx"
    wb.save(out)
    print(f"Workbook written: {out}")


def cmd_score(args: argparse.Namespace) -> None:
    summary = score_run(args.date)
    overall = summary["network_overall"]["citation_share"]
    print(
        f"Run {args.date}: network citation share "
        f"{overall['min']:.1%} - {overall['max']:.1%} (median {overall['median']:.1%}) "
        f"across {summary['responses']} responses."
    )
    if summary["prompts_never_appearing"]:
        print(f"Prompts where we never appear: {len(summary['prompts_never_appearing'])}")
    maybe_trend()


# ---------------------------------------------------------------------------
# trend
# ---------------------------------------------------------------------------

def maybe_trend() -> None:
    summaries = []
    if RUNS_DIR.exists():
        for path in sorted(RUNS_DIR.glob("*/summary.json")):
            summaries.append(json.loads(path.read_text()))
    if len(summaries) < 2:
        print("Trend chart appears automatically once 2+ scored runs exist.")
        return

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9, 5))
    dates = [s["run_date"] for s in summaries]
    engines = sorted({e for s in summaries for e in s["engines"]})
    for engine in engines:
        points = [
            (d, s["by_engine"][engine]["citation_share"])
            for d, s in zip(dates, summaries)
            if engine in s.get("by_engine", {})
        ]
        if not points:
            continue
        xs = [p[0] for p in points]
        ax.plot(xs, [p[1]["median"] for p in points], marker="o", label=engine)
        ax.fill_between(xs, [p[1]["min"] for p in points],
                        [p[1]["max"] for p in points], alpha=0.15)
    ax.set_title("BoardingArea network citation share by engine (median, min-max band)")
    ax.set_ylabel("Share of all citations")
    ax.set_ylim(bottom=0)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.legend()
    fig.autofmt_xdate()
    out = RUNS_DIR / "trend.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Trend chart written: {out}")


def cmd_trend(_args: argparse.Namespace) -> None:
    maybe_trend()


# ---------------------------------------------------------------------------
# cli
# ---------------------------------------------------------------------------

def main() -> None:
    load_env()
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p_est = sub.add_parser("estimate", help="print the cost estimate for a run")
    p_run = sub.add_parser("run", help="query engines and cache raw responses")
    p_score = sub.add_parser("score", help="score a cached run into an xlsx workbook")
    p_trend = sub.add_parser("trend", help="draw the trend chart across runs")

    for p in (p_est, p_run):
        p.add_argument("--engines", type=lambda s: s.split(","), default=None,
                       help="comma-separated subset of: " + ",".join(ENGINES))
        p.add_argument("--reps", type=int, default=DEFAULT_REPS,
                       help=f"repetitions per prompt per engine (default {DEFAULT_REPS})")
    p_run.add_argument("--date", default=date.today().isoformat(),
                       help="run date label (default today)")
    p_run.add_argument("--yes", action="store_true", help="skip the confirmation prompt")
    p_run.add_argument("--budget", type=float, default=DEFAULT_BUDGET_USD,
                       help=f"abort if the estimate exceeds this (default ${DEFAULT_BUDGET_USD:.0f})")
    p_run.add_argument("--force", action="store_true",
                       help="run even if the estimate exceeds the budget")
    p_score.add_argument("--date", default=date.today().isoformat())

    args = parser.parse_args()
    {"estimate": cmd_estimate, "run": cmd_run, "score": cmd_score, "trend": cmd_trend}[
        args.command
    ](args)


if __name__ == "__main__":
    main()
