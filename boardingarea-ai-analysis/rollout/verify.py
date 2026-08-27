#!/usr/bin/env python3
"""BA-3.1 Phase 3 post-rollout verification, batchable.

Fetches https://<host>/robots.txt live and compares it to the intended policy
file from BoardingArea_POLICY_BA-3.1_files.zip, ignoring ONLY the two
"Issued ... <date>" / "issued <date>" lines. Keeps a running tally across
batches in verification_state.json and regenerates verification_report.md
from the full state on every run.

Usage:
    python verify.py host1 host2 ...      # verify just these sites
    python verify.py --all                # every non-SKIP/non-HOLD runbook site
    python verify.py host1 --no-save      # mechanics test; state not updated

Statuses:
    MATCH        live file == intended policy file (dates ignored)
    MISMATCH     live differs; unified diff recorded. A 200 serving HTML is a
                 MISMATCH, never a success. If the live file matches neither
                 the intended file nor the pre-rollout .current.txt snapshot,
                 it is flagged loudly as a possible third-party edit.
    UNREACHABLE  fetch failed twice (second attempt 60s after the first)
"""

import csv
import difflib
import json
import re
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
ZIP_PATH = HERE / "BoardingArea_POLICY_BA-3.1_files.zip"
RUNBOOK = HERE / "runbook.csv"
STATE = HERE / "verification_state.json"
REPORT = HERE / "verification_report.md"

IGNORE_LINE = re.compile(r"(?i)\bissued\b.*\d{4}-\d{2}-\d{2}")
UA = "BoardingArea-BA3.1-verifier/1.0 (rollout verification; contact: network ops)"


def load_runbook() -> dict[str, dict]:
    rows = {}
    with open(RUNBOOK, newline="") as f:
        for row in csv.DictReader(f):
            rows[row["site"]] = row
    return rows


def resolve_host(arg: str, runbook: dict[str, dict]) -> str | None:
    arg = arg.strip().rstrip(",").lower().removeprefix("https://").removeprefix("http://").rstrip("/")
    for candidate in (arg, f"www.{arg}", arg.removeprefix("www.")):
        if candidate in runbook:
            return candidate
    return None


def normalize(text: str) -> list[str]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    kept = [line.rstrip() for line in lines if not IGNORE_LINE.search(line)]
    while kept and kept[-1] == "":
        kept.pop()
    return kept


def zip_file(name: str) -> str | None:
    with zipfile.ZipFile(ZIP_PATH) as z:
        try:
            return z.read(f"proposed_robots/{name}").decode("utf-8", errors="replace")
        except KeyError:
            return None


def fetch(host: str) -> tuple[str | None, str]:
    try:
        resp = requests.get(
            f"https://{host}/robots.txt", timeout=30, headers={"User-Agent": UA},
            allow_redirects=True,
        )
    except requests.RequestException as exc:
        return None, f"fetch error: {type(exc).__name__}: {exc}"
    if resp.status_code != 200:
        return None, f"HTTP {resp.status_code}"
    return resp.text, f"HTTP 200, {len(resp.text)} bytes, content-type {resp.headers.get('content-type', '?')}"


def looks_like_html(text: str) -> bool:
    head = text.lstrip()[:200].lower()
    return head.startswith("<!doctype") or head.startswith("<html") or "<head" in head


def verify_host(host: str) -> dict:
    intended = zip_file(f"{host}.txt")
    if intended is None:
        return {"status": "ERROR", "note": "no intended file in zip for this host"}
    live, note = fetch(host)
    if live is None:
        return {"status": "UNREACHABLE", "note": note}
    if looks_like_html(live):
        return {"status": "MISMATCH", "note": f"200 but response is an HTML page, not a robots file ({note})",
                "diff": "", "third_party": False}
    live_n, intended_n = normalize(live), normalize(intended)
    if live_n == intended_n:
        return {"status": "MATCH", "note": note}
    diff = "\n".join(difflib.unified_diff(
        intended_n, live_n, fromfile=f"intended/{host}.txt", tofile=f"live/{host}/robots.txt", lineterm=""))
    old = zip_file(f"{host}.current.txt")
    third_party = old is not None and live_n != normalize(old)
    return {"status": "MISMATCH", "note": note, "diff": diff, "third_party": third_party}


def write_report(runbook: dict[str, dict], state: dict) -> None:
    held = [h for h, r in runbook.items() if r["method"] in ("HOLD",) or "HOLD-pending" in r["notes"]]
    skipped = [h for h, r in runbook.items() if r["method"] == "SKIP"]
    verifiable = [h for h in runbook if h not in held and h not in skipped]
    by = lambda s: [h for h in verifiable if state.get(h, {}).get("status") == s]
    matched, mismatched, unreachable = by("MATCH"), by("MISMATCH"), by("UNREACHABLE")
    pending = [h for h in verifiable if h not in state]

    lines = [
        "# BA-3.1 Verification Report",
        "",
        f"Last updated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        "| Category | Count |",
        "|---|---|",
        f"| Deployed and verified (MATCH) | {len(matched)} |",
        f"| MISMATCHED | {len(mismatched)} |",
        f"| UNREACHABLE | {len(unreachable)} |",
        f"| Not yet verified | {len(pending)} |",
        f"| Held | {len(held)} |",
        f"| Skipped | {len(skipped)} |",
        "",
    ]
    flagged = [h for h in mismatched if state[h].get("third_party")]
    if flagged:
        lines += ["## *** THIRD-PARTY EDIT SUSPECTED ***", "",
                  "These sites serve a file that is NEITHER the old nor the new version ... "
                  "someone or something else edited robots.txt during the rollout window:", ""]
        lines += [f"- **{h}**" for h in flagged] + [""]
    if matched:
        lines += ["## Verified (MATCH)", ""] + [
            f"- {h} ({state[h]['note']}; checked {state[h]['checked_at']})" for h in sorted(matched)] + [""]
    if unreachable:
        lines += ["## Unreachable (after one 60s retry)", ""] + [
            f"- {h}: {state[h]['note']}" for h in sorted(unreachable)] + [""]
    if mismatched:
        lines += ["## Mismatches", ""]
        for h in sorted(mismatched):
            entry = state[h]
            tp = " *** matches NEITHER old nor new version ***" if entry.get("third_party") else ""
            lines += [f"### {h}{tp}", "", entry["note"], ""]
            if entry.get("diff"):
                lines += ["```diff", entry["diff"], "```", ""]
    if held:
        lines += ["## Held", ""] + [f"- {h}: {runbook[h]['notes']}" for h in held] + [""]
    if skipped:
        lines += ["## Skipped", ""] + [f"- {h}: {runbook[h]['notes']}" for h in skipped] + [""]
    REPORT.write_text("\n".join(lines) + "\n")


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    runbook = load_runbook()
    state = json.loads(STATE.read_text()) if STATE.exists() else {}

    if "--all" in flags:
        hosts = [h for h, r in runbook.items()
                 if r["method"] != "SKIP" and r["method"] != "HOLD" and "HOLD-pending" not in r["notes"]]
    else:
        hosts, unknown = [], []
        for arg in args:
            host = resolve_host(arg, runbook)
            (hosts if host else unknown).append(host or arg)
        if unknown:
            sys.exit(f"Not in the runbook: {', '.join(unknown)}. Nothing verified.")
        if not hosts:
            sys.exit("No hosts given. Usage: python verify.py host1 host2 ... | --all")

    for host in hosts:
        row = runbook[host]
        if row["method"] == "SKIP" or row["method"] == "HOLD" or "HOLD-pending" in row["notes"]:
            print(f"  {host}: on the {row['method']} pile ... refusing to verify a held/skipped site")
            continue
        result = verify_host(host)
        print(f"  {host}: {result['status']} ({result['note']})")
        result["checked_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        state[host] = result

    retry = [h for h in hosts if state.get(h, {}).get("status") == "UNREACHABLE"]
    if retry:
        print(f"Retrying {len(retry)} unreachable site(s) in 60s...")
        time.sleep(60)
        for host in retry:
            result = verify_host(host)
            print(f"  {host}: {result['status']} ({result['note']}) [retry]")
            result["checked_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            result["note"] = result["note"] + (" (confirmed on retry)" if result["status"] == "UNREACHABLE" else "")
            state[host] = result

    if "--no-save" in flags:
        print("--no-save: state and report NOT updated")
        return
    STATE.write_text(json.dumps(state, indent=2))
    write_report(runbook, state)
    counts = {}
    for host in state:
        counts[state[host]["status"]] = counts.get(state[host]["status"], 0) + 1
    print(f"\nRunning tally: {counts} ... report: {REPORT.name}")


if __name__ == "__main__":
    main()
