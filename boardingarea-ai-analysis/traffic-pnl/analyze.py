#!/usr/bin/env python3
"""BoardingArea AI Traffic P&L.

Analyzes OUR OWN analytics and server logs (dropped into ./data) to produce the
internal evidence for the robots.txt AI crawler policy decision. Industry
benchmarks are never used as findings. Where our data cannot answer something,
the output says so explicitly.

Inputs (drop into ./data, see README.md for exact shapes):
  - GA4 CSV exports per site or network wide (sessions by session source/medium,
    landing page, engagement, ideally with a date/month column)
  - server or CDN access logs (combined format, JSON lines, .gz ok)
  - optional: revenue.csv (site, month, revenue and/or rpm), affiliate.csv
  - optional: robots.txt (the network's current file, for the compliance check
    and the decision table's "what robots.txt says" column)

Outputs (./out):
  - ai-traffic-pnl.xlsx  (one sheet per section + summary)
  - charts: ai-referral-share-trend.png, crawl-to-refer.png,
    revenue-per-session.png (each only when the data supports it)
  - memo.md (plain language, one page, no em dashes)

Usage:
    python analyze.py [--data ./data] [--out ./out]
"""

import argparse
import gzip
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# reference tables
# ---------------------------------------------------------------------------

# AI assistant referral sources -> company. Matched as substrings of the GA4
# session source (lowercased).
AI_REFERRAL_SOURCES = {
    "chatgpt.com": "OpenAI",
    "chat.openai.com": "OpenAI",
    "perplexity.ai": "Perplexity",
    "gemini.google.com": "Google AI",
    "bard.google.com": "Google AI",
    "claude.ai": "Anthropic",
    "copilot.microsoft.com": "Microsoft",
    "you.com": "You.com",
}
# DuckAssist referrals are indistinguishable from ordinary DuckDuckGo search
# referrals in GA4; they are tracked separately and labeled ambiguous.
AMBIGUOUS_SOURCES = {"duckduckgo": "DuckDuckGo (DuckAssist not distinguishable)"}

# Crawler user agents of interest -> (company, purpose)
CRAWLER_UAS = {
    "GPTBot": ("OpenAI", "training"),
    "OAI-SearchBot": ("OpenAI", "search index"),
    "ChatGPT-User": ("OpenAI", "user fetch"),
    "ClaudeBot": ("Anthropic", "training"),
    "Claude-User": ("Anthropic", "user fetch"),
    "Claude-SearchBot": ("Anthropic", "search index"),
    "PerplexityBot": ("Perplexity", "search index"),
    "Perplexity-User": ("Perplexity", "user fetch"),
    "Meta-ExternalAgent": ("Meta", "training"),
    "CCBot": ("Common Crawl", "training corpus"),
    "Bytespider": ("ByteDance", "training"),
    "Amazonbot": ("Amazon", "search/training"),
    "Googlebot": ("Google", "search index"),
    "Bingbot": ("Microsoft", "search index"),
    "bingbot": ("Microsoft", "search index"),
}
# Google-Extended is a robots.txt token only; Gemini training reads via
# Googlebot, so its crawl volume cannot be separated in logs. Reported as a
# stated limitation instead of a count.

ORGANIC_SOURCES = ("google", "bing", "yahoo", "duckduckgo", "ecosia", "baidu", "yandex")

COMBINED_LOG_RE = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] "(?P<method>\S+) (?P<path>\S+)[^"]*" '
    r'(?P<status>\d{3}) \S+ "(?P<referer>[^"]*)" "(?P<ua>[^"]*)"'
)


def note(msg: str) -> None:
    print(f"  - {msg}")


# ---------------------------------------------------------------------------
# section 1: inventory
# ---------------------------------------------------------------------------

def read_csv_flexible(path: Path) -> pd.DataFrame | None:
    """Read a CSV, skipping GA4 UI export comment preamble lines."""
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return None
    lines = text.splitlines()
    start = 0
    for i, line in enumerate(lines):
        if line.strip() and not line.startswith("#"):
            start = i
            break
    try:
        return pd.read_csv(pd.io.common.StringIO("\n".join(lines[start:])))
    except Exception:
        return None


def find_col(df: pd.DataFrame, *needles: str) -> str | None:
    for col in df.columns:
        low = str(col).lower()
        if all(n in low for n in needles):
            return col
    return None


def classify_csv(path: Path, df: pd.DataFrame) -> str:
    name = path.name.lower()
    cols = " ".join(str(c).lower() for c in df.columns)
    if "affiliate" in name or "clicks" in cols and "commission" in cols:
        return "affiliate"
    if "revenue" in name or "rpm" in name or "revenue" in cols or "rpm" in cols:
        return "revenue"
    if "source" in cols and ("session" in cols or "users" in cols):
        return "ga4"
    return "unknown"


def build_inventory(data_dir: Path):
    inventory_rows = []
    ga4_frames, revenue_frames, affiliate_frames = [], [], []
    log_files = []
    robots_txt = None

    if not data_dir.exists():
        return inventory_rows, ga4_frames, revenue_frames, affiliate_frames, log_files, robots_txt

    for path in sorted(data_dir.rglob("*")):
        if not path.is_file() or path.name.startswith("."):
            continue
        suffix = path.suffix.lower()
        if path.name.lower() == "robots.txt":
            robots_txt = path.read_text(errors="replace")
            inventory_rows.append([path.name, "robots.txt", "", "", "current directives",
                                   "used for compliance check + decision table"])
        elif suffix in {".csv", ".tsv"}:
            df = read_csv_flexible(path)
            if df is None or df.empty:
                inventory_rows.append([path.name, "unreadable csv", "", "", "", "could not parse"])
                continue
            kind = classify_csv(path, df)
            date_col = find_col(df, "date") or find_col(df, "month")
            date_range = ""
            if date_col is not None:
                vals = df[date_col].astype(str)
                date_range = f"{vals.min()} .. {vals.max()}"
            site = path.stem
            row = [path.name, kind, len(df), date_range, site, ""]
            if kind == "ga4":
                df.attrs["site"] = site
                ga4_frames.append(df)
                row[5] = "sessions by source; answers referral size/quality questions"
            elif kind == "revenue":
                revenue_frames.append(df)
                row[5] = "enables revenue per session estimates"
            elif kind == "affiliate":
                affiliate_frames.append(df)
                row[5] = "enables affiliate clicks per session"
            else:
                row[5] = "columns not recognized; not used"
            inventory_rows.append(row)
        elif suffix in {".log", ".gz", ".txt", ".jsonl", ".json"} or ".log" in path.name.lower():
            log_files.append(path)
            inventory_rows.append([path.name, "server log", "", "", path.stem,
                                   "crawler load + compliance check"])
    return inventory_rows, ga4_frames, revenue_frames, affiliate_frames, log_files, robots_txt


# ---------------------------------------------------------------------------
# section 2 + 3: GA4 referral size and quality
# ---------------------------------------------------------------------------

def channel_of(source_medium: str) -> tuple[str, str | None]:
    """Return (channel, ai_company). Channels: ai_referral, ai_ambiguous,
    organic_search, direct, other."""
    s = str(source_medium).lower()
    for needle, company in AI_REFERRAL_SOURCES.items():
        if needle in s:
            return "ai_referral", company
    if "utm_source=chatgpt" in s:
        return "ai_referral", "OpenAI"
    if "(direct)" in s or s.strip() in {"direct", "(direct) / (none)"}:
        return "direct", None
    if "organic" in s or any(f"{eng} / organic" in s or s.startswith(eng) for eng in ORGANIC_SOURCES):
        for needle, label in AMBIGUOUS_SOURCES.items():
            if needle in s:
                return "ai_ambiguous", label
        return "organic_search", None
    for needle, label in AMBIGUOUS_SOURCES.items():
        if needle in s:
            return "ai_ambiguous", label
    return "other", None


def landing_mix(path: str) -> str:
    p = str(path).lower().split("?")[0]
    raw = str(path).lower()
    if p in {"/", "", "(not set)"}:
        return "homepage"
    if "/search" in p or "?s=" in raw or "/page/" in p and p.count("/") <= 3:
        return "search/listing"
    return "article"


def analyze_ga4(ga4_frames: list[pd.DataFrame]):
    """Return (referral_df, monthly_df, quality_df, landing_df, notes)."""
    notes, tidy_rows = [], []
    for df in ga4_frames:
        site = df.attrs.get("site", "unknown")
        source_col = find_col(df, "source")
        sessions_col = find_col(df, "sessions") or find_col(df, "session")
        if source_col is None or sessions_col is None:
            notes.append(f"{site}: no source/sessions columns; file skipped")
            continue
        landing_col = find_col(df, "landing")
        date_col = find_col(df, "date") or find_col(df, "month")
        eng_rate_col = find_col(df, "engagement", "rate") or find_col(df, "engaged")
        duration_col = find_col(df, "engagement", "time") or find_col(df, "duration")
        views_col = find_col(df, "views") or find_col(df, "pageviews")

        for _, row in df.iterrows():
            sessions = pd.to_numeric(row[sessions_col], errors="coerce")
            if pd.isna(sessions):
                continue
            channel, company = channel_of(row[source_col])
            tidy_rows.append({
                "site": site,
                "channel": channel,
                "company": company,
                "sessions": float(sessions),
                "month": str(row[date_col])[:6] if date_col is not None else None,
                "landing": landing_mix(row[landing_col]) if landing_col is not None else None,
                "engagement_rate": pd.to_numeric(row[eng_rate_col], errors="coerce")
                if eng_rate_col is not None else None,
                "duration": pd.to_numeric(row[duration_col], errors="coerce")
                if duration_col is not None else None,
                "views": pd.to_numeric(row[views_col], errors="coerce")
                if views_col is not None else None,
            })

    if not tidy_rows:
        return None, None, None, None, notes
    tidy = pd.DataFrame(tidy_rows)

    total_sessions = tidy["sessions"].sum()
    by_channel = tidy.groupby("channel")["sessions"].sum()

    referral = (
        tidy[tidy["channel"] == "ai_referral"]
        .groupby(["site", "company"])["sessions"].sum().reset_index()
    )
    per_site_total = tidy.groupby("site")["sessions"].sum().rename("site_sessions")
    referral = referral.merge(per_site_total, on="site")
    referral["share_of_site"] = referral["sessions"] / referral["site_sessions"]

    monthly = None
    if tidy["month"].notna().any():
        m = tidy[tidy["month"].notna()]
        monthly = (
            m.assign(is_ai=m["channel"] == "ai_referral")
            .groupby("month")
            .apply(lambda g: pd.Series({
                "ai_sessions": g.loc[g["is_ai"], "sessions"].sum(),
                "total_sessions": g["sessions"].sum(),
            }), include_groups=False)
            .reset_index()
        )
        monthly["ai_share"] = monthly["ai_sessions"] / monthly["total_sessions"]
        monthly = monthly.sort_values("month")
    else:
        notes.append("no date/month column in GA4 exports ... growth by month cannot be computed")

    def weighted(group, col):
        g = group.dropna(subset=[col])
        if g.empty:
            return None
        return (g[col] * g["sessions"]).sum() / g["sessions"].sum()

    quality_rows = []
    for channel, group in tidy.groupby("channel"):
        views = group["views"].sum() if group["views"].notna().any() else None
        quality_rows.append({
            "channel": channel,
            "sessions": group["sessions"].sum(),
            "share_of_all_sessions": group["sessions"].sum() / total_sessions,
            "engagement_rate": weighted(group, "engagement_rate"),
            "avg_duration_sec": weighted(group, "duration"),
            "pages_per_session": (views / group["sessions"].sum()) if views else None,
        })
    quality = pd.DataFrame(quality_rows).sort_values("sessions", ascending=False)

    landing = None
    ai_land = tidy[(tidy["channel"] == "ai_referral") & tidy["landing"].notna()]
    if not ai_land.empty:
        landing = ai_land.groupby("landing")["sessions"].sum().reset_index()
        landing["share"] = landing["sessions"] / landing["sessions"].sum()
    else:
        notes.append("no landing page column in GA4 exports ... landing mix cannot be computed")

    ai_total = by_channel.get("ai_referral", 0.0)
    notes.insert(0, f"AI referral sessions {ai_total:,.0f} of {total_sessions:,.0f} total "
                    f"({ai_total / total_sessions:.2%}) across the files provided")
    if by_channel.get("ai_ambiguous", 0):
        notes.append(
            f"{by_channel['ai_ambiguous']:,.0f} DuckDuckGo sessions are ambiguous "
            "(DuckAssist cannot be separated from ordinary search) and are excluded "
            "from the AI referral totals"
        )
    return referral, monthly, quality, landing, notes


def analyze_revenue(revenue_frames, quality: pd.DataFrame | None, notes: list[str]):
    """Blend a network revenue-per-session estimate into the quality table.
    Assumption, always labeled: revenue is display RPM based, so revenue per
    session scales with pages per session and engagement; affiliate revenue is
    only included when affiliate exports exist."""
    if not revenue_frames or quality is None:
        return None
    rows = []
    for df in revenue_frames:
        rev_col = find_col(df, "revenue")
        rpm_col = find_col(df, "rpm")
        site_col = find_col(df, "site") or find_col(df, "property") or df.columns[0]
        for _, row in df.iterrows():
            rows.append({
                "site": row[site_col],
                "revenue": pd.to_numeric(row[rev_col], errors="coerce") if rev_col else None,
                "rpm": pd.to_numeric(row[rpm_col], errors="coerce") if rpm_col else None,
            })
    rev = pd.DataFrame(rows)
    notes.append(
        "revenue per session assumes ad revenue distributes across channels in "
        "proportion to pageviews (pages per session x sessions); this is an "
        "estimate, not ledger data"
    )
    return rev


# ---------------------------------------------------------------------------
# section 4: crawler load
# ---------------------------------------------------------------------------

def iter_log_lines(path: Path):
    opener = gzip.open if path.suffix == ".gz" else open
    try:
        with opener(path, "rt", errors="replace") as fh:
            yield from fh
    except OSError as exc:
        print(f"  ! could not read {path}: {exc}")


def parse_log_line(line: str):
    line = line.strip()
    if not line:
        return None
    if line.startswith("{"):
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            return None
        ua = rec.get("ClientRequestUserAgent") or rec.get("userAgent") or rec.get("user_agent") or ""
        return {
            "ip": rec.get("ClientIP") or rec.get("ip") or rec.get("remote_addr") or "",
            "path": rec.get("ClientRequestPath") or rec.get("path") or rec.get("uri") or "",
            "ua": ua,
            "status": str(rec.get("EdgeResponseStatus") or rec.get("status") or ""),
        }
    match = COMBINED_LOG_RE.match(line)
    if match:
        return match.groupdict()
    return None


def robots_disallows(robots_txt: str) -> dict[str, list[str]]:
    """Very small robots.txt parser: user-agent -> disallowed path prefixes."""
    rules, current_agents, collecting = defaultdict(list), [], False
    for raw in robots_txt.splitlines():
        line = raw.split("#")[0].strip()
        if not line:
            continue
        key, _, value = line.partition(":")
        key, value = key.strip().lower(), value.strip()
        if key == "user-agent":
            if collecting:
                current_agents = []
                collecting = False
            current_agents.append(value)
        elif key == "disallow":
            collecting = True
            for agent in current_agents:
                if value:
                    rules[agent].append(value)
                else:
                    rules[agent]  # explicit allow-all still registers the agent
    return dict(rules)


def analyze_logs(log_files, robots_txt):
    if not log_files:
        return None, None, None, ["no server/CDN logs provided ... crawler load, "
                                  "crawl-to-referral ratios, and the compliance "
                                  "check cannot be computed"]
    notes = []
    total = 0
    bot_hits = defaultdict(int)
    bot_paths = defaultdict(set)
    browser_ip_hits = defaultdict(int)
    for path in log_files:
        for line in iter_log_lines(path):
            rec = parse_log_line(line)
            if rec is None:
                continue
            total += 1
            ua = rec.get("ua") or ""
            matched = None
            for bot in CRAWLER_UAS:
                if bot.lower() in ua.lower():
                    matched = bot
                    break
            if matched:
                bot_hits[matched] += 1
                if len(bot_paths[matched]) < 50000:
                    bot_paths[matched].add(rec.get("path") or "")
            elif "mozilla" in ua.lower():
                browser_ip_hits[rec.get("ip") or ""] += 1

    if total == 0:
        return None, None, None, ["log files present but no lines parsed ... check the format"]

    rows = []
    for bot, hits in sorted(bot_hits.items(), key=lambda kv: -kv[1]):
        company, purpose = CRAWLER_UAS[bot]
        rows.append({"bot": bot, "company": company, "purpose": purpose,
                     "requests": hits, "share_of_requests": hits / total})
    crawlers = pd.DataFrame(rows)
    notes.append(f"parsed {total:,} log lines across {len(log_files)} file(s)")
    notes.append("Google-Extended is a robots token only; Gemini training reads via "
                 "Googlebot, so its crawl volume cannot be separated here")

    compliance = None
    if robots_txt:
        rules = robots_disallows(robots_txt)
        comp_rows = []
        for bot, paths in bot_paths.items():
            disallowed = rules.get(bot, rules.get("*", []))
            violations = sorted(
                p for p in paths
                if any(p.startswith(prefix) for prefix in disallowed)
            )
            comp_rows.append({
                "bot": bot,
                "robots_rule": "; ".join(f"Disallow: {d}" for d in rules[bot])
                if bot in rules else ("inherits *" if "*" in rules else "no rule"),
                "disallowed_paths_requested": len(violations),
                "examples": "; ".join(violations[:5]),
            })
        compliance = pd.DataFrame(comp_rows)
    else:
        notes.append("no robots.txt in data/ ... compliance check skipped")

    # Heuristic only: browser user agents concentrated on few IPs can indicate
    # datacenter scraping, but residential NAT and office IPs look similar.
    suspicious = pd.DataFrame(
        [{"ip": ip, "browser_ua_requests": n}
         for ip, n in sorted(browser_ip_hits.items(), key=lambda kv: -kv[1])[:25]
         if n >= 500]
    )
    if not suspicious.empty:
        notes.append("suspicious IP list is a heuristic (high volume browser UA "
                     "traffic per IP); verify against an ASN database before "
                     "calling it scraping")
    return crawlers, compliance, suspicious, notes


# ---------------------------------------------------------------------------
# section 5: decision table
# ---------------------------------------------------------------------------

def decision_table(referral, crawlers, quality, robots_txt):
    if referral is None and crawlers is None:
        return pd.DataFrame()
    companies = {}
    if crawlers is not None:
        for _, row in crawlers.iterrows():
            entry = companies.setdefault(row["company"], {})
            entry["crawl_requests"] = entry.get("crawl_requests", 0) + row["requests"]
    if referral is not None:
        for _, row in referral.iterrows():
            entry = companies.setdefault(row["company"], {})
            entry["sessions"] = entry.get("sessions", 0) + row["sessions"]

    value_per_session = None
    if quality is not None:
        ai_row = quality[quality["channel"] == "ai_referral"]
        if not ai_row.empty and ai_row.iloc[0].get("pages_per_session"):
            value_per_session = "see quality sheet (relative to organic)"

    rules = robots_disallows(robots_txt) if robots_txt else {}
    bot_by_company = defaultdict(list)
    for bot, (company, _purpose) in CRAWLER_UAS.items():
        bot_by_company[company].append(bot)
    bot_by_company["Google AI"].append("Google-Extended")

    rows = []
    for company in sorted(set(companies) | set(bot_by_company)):
        data = companies.get(company, {})
        directives = []
        for bot in bot_by_company.get(company, []):
            if bot in rules:
                dis = rules[bot]
                directives.append(f"{bot}: " + ("; ".join(f"Disallow {d}" for d in dis) if dis else "allowed"))
        rows.append({
            "company": company,
            "crawl_requests": data.get("crawl_requests"),
            "ai_referral_sessions": data.get("sessions"),
            "crawl_per_session": (data["crawl_requests"] / data["sessions"])
            if data.get("crawl_requests") and data.get("sessions") else None,
            "session_value": value_per_session,
            "robots_txt_today": " | ".join(directives) if directives
            else ("inherits *" if "*" in rules else "no robots.txt provided"),
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# section 6: deliverables
# ---------------------------------------------------------------------------

def write_charts(out_dir, monthly, decision, quality):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    written = []
    if monthly is not None and len(monthly) >= 2:
        fig, ax = plt.subplots(figsize=(9, 4.5))
        ax.plot(monthly["month"], monthly["ai_share"], marker="o")
        ax.set_title("AI referral share of sessions by month")
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.2%}")
        fig.autofmt_xdate()
        p = out_dir / "ai-referral-share-trend.png"
        fig.savefig(p, dpi=150, bbox_inches="tight"); plt.close(fig)
        written.append(p)
    if decision is not None:
        d = decision.dropna(subset=["crawl_per_session"])
        if not d.empty:
            fig, ax = plt.subplots(figsize=(9, 4.5))
            ax.bar(d["company"], d["crawl_per_session"])
            ax.set_title("Crawler requests per referred session, by company")
            ax.set_ylabel("requests / session (lower = earns its crawl)")
            p = out_dir / "crawl-to-refer.png"
            fig.savefig(p, dpi=150, bbox_inches="tight"); plt.close(fig)
            written.append(p)
    if quality is not None and quality["engagement_rate"].notna().any():
        q = quality.dropna(subset=["engagement_rate"])
        fig, ax = plt.subplots(figsize=(9, 4.5))
        ax.bar(q["channel"], q["engagement_rate"])
        ax.set_title("Engagement rate by channel")
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
        p = out_dir / "engagement-by-channel.png"
        fig.savefig(p, dpi=150, bbox_inches="tight"); plt.close(fig)
        written.append(p)
    return written


def write_workbook(out_dir, sections: dict[str, pd.DataFrame | list]):
    xlsx = out_dir / "ai-traffic-pnl.xlsx"
    with pd.ExcelWriter(xlsx, engine="openpyxl") as writer:
        for sheet, content in sections.items():
            if content is None:
                df = pd.DataFrame([["not computable from the data provided"]],
                                  columns=["status"])
            elif isinstance(content, list):
                df = pd.DataFrame(content if content else [["no rows"]],
                                  columns=["file", "type", "rows", "date range",
                                           "site", "answers"][: len(content[0])]
                                  if content else ["status"])
            else:
                df = content
            df.to_excel(writer, sheet_name=sheet[:31], index=False)
    return xlsx


def write_memo(out_dir, ga4_notes, log_notes, quality, monthly, decision, have_any_data):
    """Plain language memo. Style constraint: no em dashes, use ellipses."""
    lines = ["# AI Traffic P&L ... what our own data says", ""]
    if not have_any_data:
        lines += [
            "No analytics exports or server logs were found in data/. Every number "
            "this memo could contain requires our own data, and industry benchmarks "
            "are deliberately not a substitute. Drop the GA4 exports and, if "
            "possible, a few days of access logs into data/ and re-run analyze.py.",
        ]
    else:
        lines += ["## Is the AI referral channel material?", ""]
        lines += [f"- {n}" for n in ga4_notes] or ["- not computable"]
        lines += ["", "## Which bots earn their crawl?", ""]
        lines += [f"- {n}" for n in log_notes]
        if decision is not None and not decision.empty:
            lines += ["", "See the decision sheet in the workbook: for each company, "
                          "what they take (crawl requests), what they send (sessions), "
                          "and what our robots.txt currently tells them."]
        lines += ["", "## Does this change the recommendation?", ""]
        lines += ["Every number above is computed in ai-traffic-pnl.xlsx from the "
                  "same in-memory tables this memo was generated from; the workbook "
                  "is the source of record. Where a section says not computable, "
                  "that is a data gap, not a zero."]
    (out_dir / "memo.md").write_text("\n".join(lines) + "\n")
    return out_dir / "memo.md"


# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="BoardingArea AI Traffic P&L")
    parser.add_argument("--data", default=str(Path(__file__).parent / "data"))
    parser.add_argument("--out", default=str(Path(__file__).parent / "out"))
    args = parser.parse_args()
    data_dir, out_dir = Path(args.data), Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    print("1. Inventory")
    (inventory, ga4_frames, revenue_frames, affiliate_frames,
     log_files, robots_txt) = build_inventory(data_dir)
    if not inventory:
        note(f"no data files found in {data_dir}")
    for row in inventory:
        note(f"{row[0]}: {row[1]} ({row[5]})")

    print("2 + 3. AI referral size and quality (GA4)")
    referral, monthly, quality, landing, ga4_notes = analyze_ga4(ga4_frames)
    for n in ga4_notes:
        note(n)
    if referral is None:
        note("no usable GA4 exports ... referral sizing and quality not computable")
    revenue = analyze_revenue(revenue_frames, quality, ga4_notes)
    if affiliate_frames:
        note("affiliate exports found; per-channel affiliate clicks require a "
             "channel column in the export ... see README")

    print("4. Crawler load (logs)")
    crawlers, compliance, suspicious, log_notes = analyze_logs(log_files, robots_txt)
    for n in log_notes:
        note(n)

    print("5. Decision table")
    decision = decision_table(referral, crawlers, quality, robots_txt)
    if decision.empty:
        decision = None
        note("nothing to tabulate without GA4 or log data")

    print("6. Deliverables")
    have_any = bool(ga4_frames or log_files)
    xlsx = write_workbook(out_dir, {
        "Summary": pd.DataFrame(
            [[n] for n in ga4_notes + log_notes] or [["no data provided"]],
            columns=["finding / limitation"]),
        "Inventory": inventory or None,
        "AI Referrals": referral,
        "Monthly Trend": monthly,
        "Quality": quality,
        "Landing Mix": landing,
        "Revenue Inputs": revenue,
        "Crawler Load": crawlers,
        "Compliance": compliance,
        "Suspicious IPs": suspicious,
        "Decision": decision,
    })
    note(f"workbook: {xlsx}")
    for chart in write_charts(out_dir, monthly, decision, quality):
        note(f"chart: {chart}")
    memo = write_memo(out_dir, ga4_notes, log_notes, quality, monthly, decision, have_any)
    note(f"memo: {memo}")
    if not have_any:
        print("\nNothing to analyze yet. See README.md for what to drop into data/.")
        sys.exit(0)


if __name__ == "__main__":
    main()
