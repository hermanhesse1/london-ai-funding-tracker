#!/usr/bin/env python3
"""
London AI Funding & Hiring Tracker: helper script.

Only uses the Python standard library, so there is nothing to install.
Run every command from the top folder of the repo.

    python scripts/tracker.py check                  # catch typos and missing fields in the CSVs
    python scripts/tracker.py stats                  # print the headline numbers
    python scripts/tracker.py readme                 # rebuild the tables in README.md
    python scripts/tracker.py post --week 2026-W52   # draft the weekly LinkedIn post
    python scripts/tracker.py post --start 2026-11-16 --end 2026-12-20

Add --week / --start / --end to `stats` too, to look at one period only.
"""

import argparse
import csv
import datetime as dt
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROUNDS_CSV = ROOT / "data" / "rounds.csv"
ROLES_CSV = ROOT / "data" / "roles.csv"
README = ROOT / "README.md"
POSTS_DIR = ROOT / "posts"
REPO_URL = "https://github.com/hermanhesse1/london-ai-funding-tracker"

ROUND_FIELDS = [
    "id", "announced", "company", "stage", "amount_usd_m", "amount_as_reported",
    "lead_investors", "other_investors", "sector", "what_they_do", "hq",
    "website", "careers_url", "careers_note", "source_url", "notes",
]
ROUND_REQUIRED = [
    "id", "announced", "company", "stage", "lead_investors", "sector",
    "what_they_do", "hq", "source_url",
]
ROLE_FIELDS = [
    "company", "title", "function", "location", "url", "source_type",
    "first_seen", "last_checked", "status", "notes",
]
ROLE_REQUIRED = [
    "company", "title", "function", "location", "url", "source_type",
    "first_seen", "last_checked", "status",
]

STAGES = [
    "Pre-seed", "Seed", "Series A", "Series B", "Series C", "Series D+",
    "Growth", "Debt", "Grant", "Undisclosed",
]
FUNCTIONS = [
    "Sales", "Business development", "Partnerships", "Marketing",
    "Growth & strategy", "Customer & delivery", "Solutions",
]
SOURCE_TYPES = ["official", "aggregator"]
STATUSES = ["open", "closed"]

START_MARK = "<!-- TRACKER:START -->"
END_MARK = "<!-- TRACKER:END -->"


# ---------------------------------------------------------------- loading

def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        return reader.fieldnames, rows


def to_date(text):
    return dt.date.fromisoformat(text)


def amount(row):
    """Round size in USD millions, or None if undisclosed."""
    text = row["amount_usd_m"].strip()
    return float(text) if text else None


def money(millions):
    if millions is None:
        return "Undisclosed"
    if millions >= 1000:
        return f"${millions / 1000:.1f}bn"
    if millions == int(millions):
        return f"${int(millions)}M"
    return f"${millions:.1f}M"


def nice_date(d):
    return f"{d.day} {d:%b %Y}"


def split_list(text):
    return [part.strip() for part in text.split(";") if part.strip()]


# ---------------------------------------------------------------- check

def check(rounds_header, rounds, roles_header, roles):
    errors = []
    today = dt.date.today()

    if rounds_header != ROUND_FIELDS:
        errors.append(f"rounds.csv columns should be: {', '.join(ROUND_FIELDS)}")
    if roles_header != ROLE_FIELDS:
        errors.append(f"roles.csv columns should be: {', '.join(ROLE_FIELDS)}")

    seen_ids = set()
    companies = set()
    for line, row in enumerate(rounds, start=2):  # line 1 is the header
        where = f"rounds.csv line {line}"
        for field in ROUND_REQUIRED:
            if not row.get(field, "").strip():
                errors.append(f"{where}: '{field}' is empty")
        if row["id"] in seen_ids:
            errors.append(f"{where}: id '{row['id']}' is used twice")
        seen_ids.add(row["id"])
        companies.add(row["company"])
        try:
            if to_date(row["announced"]) > today:
                errors.append(f"{where}: 'announced' is in the future")
        except ValueError:
            errors.append(f"{where}: 'announced' must look like 2026-12-31")
        if row["stage"] not in STAGES:
            errors.append(f"{where}: stage '{row['stage']}' should be one of: {', '.join(STAGES)}")
        try:
            value = amount(row)
            if value is not None and value <= 0:
                errors.append(f"{where}: amount_usd_m must be above 0")
            if value is None and row["stage"] != "Undisclosed":
                errors.append(f"{where}: amount_usd_m is empty (use stage 'Undisclosed' if it really is)")
        except ValueError:
            errors.append(f"{where}: amount_usd_m must be a number in millions, e.g. 6.5")
        for field in ("website", "careers_url", "source_url"):
            if row[field] and not row[field].startswith("https://"):
                errors.append(f"{where}: {field} should start with https://")

    for line, row in enumerate(roles, start=2):
        where = f"roles.csv line {line}"
        for field in ROLE_REQUIRED:
            if not row.get(field, "").strip():
                errors.append(f"{where}: '{field}' is empty")
        if row["company"] not in companies:
            errors.append(f"{where}: company '{row['company']}' is not in rounds.csv (check the spelling)")
        if row["function"] not in FUNCTIONS:
            errors.append(f"{where}: function '{row['function']}' should be one of: {', '.join(FUNCTIONS)}")
        if row["source_type"] not in SOURCE_TYPES:
            errors.append(f"{where}: source_type should be 'official' or 'aggregator'")
        if row["status"] not in STATUSES:
            errors.append(f"{where}: status should be 'open' or 'closed'")
        if row["url"] and not row["url"].startswith("https://"):
            errors.append(f"{where}: url should start with https://")
        try:
            if to_date(row["last_checked"]) < to_date(row["first_seen"]):
                errors.append(f"{where}: last_checked is before first_seen")
        except ValueError:
            errors.append(f"{where}: dates must look like 2026-12-31")

    return errors


# ---------------------------------------------------------------- numbers

def window(rounds, start, end):
    return [r for r in rounds if start <= to_date(r["announced"]) <= end]


def open_roles(roles, official_only=True):
    rows = [r for r in roles if r["status"] == "open"]
    if official_only:
        rows = [r for r in rows if r["source_type"] == "official"]
    return rows


def summarise(rounds, roles):
    amounts = [amount(r) for r in rounds if amount(r) is not None]
    roles_now = open_roles(roles)
    names = {r["company"] for r in rounds}
    hiring = {r["company"] for r in roles_now if r["company"] in names}
    stage_counts = {s: sum(1 for r in rounds if r["stage"] == s) for s in STAGES}
    return {
        "rounds": len(rounds),
        "total": sum(amounts) if amounts else 0,
        "median": statistics.median(amounts) if amounts else None,
        "largest": max(rounds, key=lambda r: amount(r) or 0) if rounds else None,
        "stages": {s: n for s, n in stage_counts.items() if n},
        "roles": sum(1 for r in roles_now if r["company"] in names),
        "hiring_companies": sorted(hiring),
    }


def resolve_window(args, rounds):
    if args.week:
        year, week = args.week.upper().split("-W")
        start = dt.date.fromisocalendar(int(year), int(week), 1)
        return start, start + dt.timedelta(days=6), f"week {int(week)}"
    if args.start or args.end:
        start = to_date(args.start) if args.start else dt.date.min
        end = to_date(args.end) if args.end else dt.date.today()
        return start, end, None
    dates = [to_date(r["announced"]) for r in rounds] or [dt.date.today()]
    return min(dates), max(dates), None


# ---------------------------------------------------------------- README

def build_readme_block(rounds, roles):
    s = summarise(rounds, roles)
    roles_now = open_roles(roles)
    last_checked = max((r["last_checked"] for r in roles), default="")
    first = min(to_date(r["announced"]) for r in rounds)
    last = max(to_date(r["announced"]) for r in rounds)

    out = []
    out.append(
        f"**{s['rounds']} rounds · {money(s['total'])} announced · "
        f"{s['roles']} open commercial roles at {len(s['hiring_companies'])} companies**  "
    )
    out.append(
        f"Rounds announced {nice_date(first)} to {nice_date(last)}. "
        f"Careers pages last checked {nice_date(to_date(last_checked)) if last_checked else 'n/a'}."
    )
    out.append("")
    out.append("### Funding rounds")
    out.append("")
    out.append("| Date | Company | Stage | Amount | Lead investor(s) | What they do | Source |")
    out.append("|---|---|---|---|---|---|---|")
    for r in sorted(rounds, key=lambda r: r["announced"], reverse=True):
        name = f"[{r['company']}]({r['website']})" if r["website"] else r["company"]
        leads = ", ".join(split_list(r["lead_investors"]))
        out.append(
            f"| {nice_date(to_date(r['announced']))} | {name} | {r['stage']} | "
            f"{money(amount(r))} | {leads} | {r['what_they_do']} | [link]({r['source_url']}) |"
        )

    out.append("")
    out.append("### Who's hiring for commercial roles")
    out.append("")
    out.append("From each company's own careers page unless marked †.")
    out.append("")
    out.append("| Company | Role | Function | Location | Checked |")
    out.append("|---|---|---|---|---|")
    listed = [r for r in roles if r["status"] == "open"]
    listed.sort(key=lambda r: (r["source_type"] != "official", r["company"], FUNCTIONS.index(r["function"]), r["title"]))
    for r in listed:
        mark = " †" if r["source_type"] == "aggregator" else ""
        out.append(
            f"| {r['company']}{mark} | [{r['title']}]({r['url']}) | {r['function']} | "
            f"{r['location']} | {nice_date(to_date(r['last_checked']))} |"
        )
    out.append("")
    out.append("† Seen only on a job aggregator, not on an official careers board. Treat as unconfirmed.")

    hiring = {r["company"] for r in roles_now}
    quiet = [r for r in rounds if r["company"] not in hiring and r["careers_note"]]
    if quiet:
        out.append("")
        out.append("**No commercial roles on an official board:**")
        out.append("")
        for r in sorted(quiet, key=lambda r: r["company"]):
            out.append(f"- {r['company']}: {r['careers_note']}")
    return "\n".join(out)


def update_readme(rounds, roles):
    text = README.read_text(encoding="utf-8")
    if START_MARK not in text or END_MARK not in text:
        sys.exit(f"README.md needs the two marker lines {START_MARK} and {END_MARK}")
    head, rest = text.split(START_MARK, 1)
    _, tail = rest.split(END_MARK, 1)
    block = build_readme_block(rounds, roles)
    README.write_text(f"{head}{START_MARK}\n{block}\n{END_MARK}{tail}", encoding="utf-8")
    print("README.md updated")


# ---------------------------------------------------------------- LinkedIn post

def build_post(rounds, roles, start, end, label):
    period = f"{start.day} {start:%b} to {end.day} {end:%b %Y}"
    heading = f"London AI funding & hiring, {label} ({period})" if label else f"London AI funding & hiring, {period}"
    these = sorted(window(rounds, start, end), key=lambda r: amount(r) or 0, reverse=True)

    lines = [heading, ""]
    if not these:
        lines += ["No London AI rounds announced this week that meet the tracker's rules.", ""]
    else:
        s = summarise(these, roles)
        median = f" Median round: {money(s['median'])}." if len(these) > 2 else ""
        lines += [f"{s['rounds']} rounds, {money(s['total'])} announced.{median}", ""]
        for r in these:
            leads = " and ".join(split_list(r["lead_investors"]))
            stage = r["stage"] if r["stage"].startswith("Series") else r["stage"].lower()
            if stage == "growth":
                stage = "growth financing"
            lines.append(f"→ {r['company']}: {money(amount(r))} {stage} led by {leads}. {r['what_they_do']}.")
        lines.append("")

        names = {r["company"] for r in these}
        hiring = [r for r in open_roles(roles) if r["company"] in names]
        if hiring:
            lines.append("Hiring for commercial roles in London right now (from their careers pages):")
            for company in sorted({r["company"] for r in hiring}):
                titles = [r["title"] for r in hiring if r["company"] == company]
                shown = ", ".join(titles[:3])
                more = f" (+{len(titles) - 3} more)" if len(titles) > 3 else ""
                lines.append(f"→ {company}: {shown}{more}")
            lines.append("")
        else:
            lines += ["None of this week's companies list a commercial role yet.", ""]

    lines += [
        "What stood out: [WRITE ONE OR TWO SENTENCES OF YOUR OWN HERE]",
        "",
        f"Full data and sources, updated weekly: {REPO_URL}",
        "Missed a London AI round? Tell me and I'll add it.",
        "",
        "#LondonTech #AI #Startups #VentureCapital",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------- main

def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["check", "stats", "readme", "post"])
    parser.add_argument("--week", help="ISO week, e.g. 2026-W52 (Monday to Sunday)")
    parser.add_argument("--start", help="first day, e.g. 2026-12-14")
    parser.add_argument("--end", help="last day, e.g. 2026-12-20")
    parser.add_argument("--out", help="file name for the post (default: posts/<end date>.txt)")
    args = parser.parse_args()

    rounds_header, rounds = load(ROUNDS_CSV)
    roles_header, roles = load(ROLES_CSV)

    errors = check(rounds_header, rounds, roles_header, roles)
    if errors:
        print(f"Found {len(errors)} problem(s):")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    if args.command == "check":
        print(f"All good: {len(rounds)} rounds, {len(roles)} roles.")
        return

    if args.command == "stats":
        start, end, _ = resolve_window(args, rounds)
        these = window(rounds, start, end)
        s = summarise(these, roles)
        print(f"Period: {start} to {end}")
        print(f"Rounds: {s['rounds']}   Total: {money(s['total'])}   Median: {money(s['median'])}")
        if s["largest"]:
            print(f"Largest: {s['largest']['company']} {money(amount(s['largest']))}")
        print("By stage:", ", ".join(f"{k} {v}" for k, v in s["stages"].items()))
        print(f"Open commercial roles (official boards): {s['roles']} at {', '.join(s['hiring_companies']) or 'none'}")
        return

    if args.command == "readme":
        update_readme(rounds, roles)
        return

    if args.command == "post":
        start, end, label = resolve_window(args, rounds)
        text = build_post(rounds, roles, start, end, label)
        POSTS_DIR.mkdir(exist_ok=True)
        out = Path(args.out) if args.out else POSTS_DIR / f"{end.isoformat()}.txt"
        out.write_text(text + "\n", encoding="utf-8")
        print(text)
        print(f"\nSaved draft to {out}")
        print(f"Length: {len(text)} characters (LinkedIn allows 3,000).")


if __name__ == "__main__":
    main()
