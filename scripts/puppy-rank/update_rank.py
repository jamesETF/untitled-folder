#!/usr/bin/env python3
"""Order the puppy grid by popularity, from GA4.

Reads views and engagement time per puppy page (/french-bulldog-puppies/<slug>) from the GA4
Data API, scores every available pup, and writes _data/puppy_rank.yml, which
_includes/puppies.html uses to order the grid (most popular first; pups without enough data yet,
i.e. new listings, go first in file order). Prints a table with the bottom pups marked, so a
person can decide whether to lower or take one down. It never removes a listing itself.

Score = views per day live in the window x (1 + average engagement seconds per view / 60).
Views measure interest from the grid and search; engagement time measures lingering.

Setup (once): enable the "Google Analytics Data API" in Google Cloud project ethical-frenchie-seo,
add gsc-reader@ethical-frenchie-seo.iam.gserviceaccount.com as a Viewer on the GA4 property, and
pass the numeric property id (GA Admin > Property details) with --property or EF_GA4_PROPERTY.

Usage:
  python3 scripts/puppy-rank/update_rank.py --property 123456789 [--days 28] [--min-views 15] [--dry-run]
Then commit _data/puppy_rank.yml on master and push (routine grid re-order).
"""
import argparse, datetime, os, re, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CREDS = REPO / "gsc-credentials.json"
PUPS = REPO / "_french-bulldog-puppies"
OUT = REPO / "_data" / "puppy_rank.yml"
PREFIX = "/french-bulldog-puppies/"


def available_pups():
    pups = {}
    for f in sorted(PUPS.glob("*.md")):
        fm = f.read_text().split("---", 2)[1]
        get = lambda k: (re.search(rf"^{k}:\s*(.+?)\s*$", fm, re.M) or [None, ""])[1].strip("\"'")
        if get("status") != "available":
            continue
        slug = get("permalink").rstrip("/").split("/")[-1]
        pups[slug] = {"name": get("title"), "file": f.name, "held": get("held") == "true"}
    return pups


def ga_rows(prop, days):
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    creds = service_account.Credentials.from_service_account_file(
        str(CREDS), scopes=["https://www.googleapis.com/auth/analytics.readonly"])
    api = build("analyticsdata", "v1beta", credentials=creds, cache_discovery=False)
    body = {
        "dateRanges": [{"startDate": f"{days}daysAgo", "endDate": "today"}],
        "dimensions": [{"name": "pagePath"}, {"name": "date"}],
        "metrics": [{"name": "screenPageViews"}, {"name": "userEngagementDuration"}, {"name": "activeUsers"}],
        "dimensionFilter": {"filter": {"fieldName": "pagePath", "stringFilter": {"matchType": "BEGINS_WITH", "value": PREFIX}}},
        "limit": 100000,
    }
    return api.properties().runReport(property=f"properties/{prop}", body=body).execute().get("rows", [])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--property", default=os.environ.get("EF_GA4_PROPERTY"))
    ap.add_argument("--days", type=int, default=28)
    ap.add_argument("--min-views", type=int, default=15, help="pups with fewer views stay unranked (shown first)")
    ap.add_argument("--bottom", type=int, default=3, help="how many low scorers to flag")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not a.property:
        sys.exit("Need the GA4 numeric property id: --property or EF_GA4_PROPERTY")

    pups = available_pups()
    stats = {s: {"views": 0, "eng": 0.0, "users": 0, "days": set()} for s in pups}
    for r in ga_rows(a.property, a.days):
        path, date = r["dimensionValues"][0]["value"], r["dimensionValues"][1]["value"]
        slug = path.split("?")[0].rstrip("/").split("/")[-1].lower()
        if slug not in stats:
            continue
        views, eng, users = (float(m["value"]) for m in r["metricValues"])
        s = stats[slug]
        s["views"] += int(views); s["eng"] += eng; s["users"] += int(users)
        if views:
            s["days"].add(date)

    ranked, unranked = [], []
    for slug, s in stats.items():
        avg = s["eng"] / s["views"] if s["views"] else 0
        s["avg_eng"] = avg
        s["score"] = (s["views"] / max(len(s["days"]), 1)) * (1 + avg / 60)
        (ranked if s["views"] >= a.min_views else unranked).append(slug)
    ranked.sort(key=lambda x: stats[x]["score"], reverse=True)

    print(f"{'#':>3} {'pup':<14} {'views':>6} {'days':>4} {'avg eng s':>9} {'score':>7}")
    for i, slug in enumerate(ranked, 1):
        s = stats[slug]
        flag = "  <- low" if i > len(ranked) - a.bottom else ""
        print(f"{i:>3} {pups[slug]['name']:<14} {s['views']:>6} {len(s['days']):>4} {s['avg_eng']:>9.0f} {s['score']:>7.1f}{flag}")
    for slug in unranked:
        print(f"  - {pups[slug]['name']:<14} {stats[slug]['views']:>6} views: not enough data yet, shown first")

    today = datetime.date.today().isoformat()
    text = OUT.read_text().split("\nupdated:")[0] + f"\nupdated: {today}  # last {a.days} days, min {a.min_views} views\norder:\n"
    text += "".join(f"  - {s}  # {pups[s]['name']}: {stats[s]['views']} views, {stats[s]['avg_eng']:.0f}s avg\n" for s in ranked)
    if not ranked:
        text = text.replace("order:\n", "order: []\n")
    if a.dry_run:
        print("\n" + text)
    else:
        OUT.write_text(text)
        print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
