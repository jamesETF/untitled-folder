#!/usr/bin/env python3
"""
Move a page's modified date everywhere at once.

Sets `last_modified_at:` in the page's front matter (jekyll-seo-tag prints it as JSON-LD
dateModified, head.html as article:modified_time, posts show it as "Updated ...") and the same
date as that URL's <lastmod> in sitemap.xml. One step, so the two can't drift apart.

Usage (from the repo root):
    python3 scripts/bump-modified.py _french-bulldog-puppies/01-remy.md puppies.md
    python3 scripts/bump-modified.py --date 2026-12-08 Frenchie-Colors/merle-frenchie.md
    python3 scripts/bump-modified.py --refresh _posts/2019-08-20-post16.md

Rules:
- Only for a real content change (copy, title, description, status, photos). Not for a typo,
  a schema-only fix or a link swap.
- A blog post that has no `last_modified_at` yet has not had its refresh. It gets its first
  modified date only in its refresh week, with --refresh (James, Dec 13, 2026).
"""
import argparse, datetime, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://ethicalfrenchie.com"


def set_front_matter(path, date, refresh):
    raw = path.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw[:2000] else "\n"
    m = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", raw, re.S)
    if not m:
        sys.exit(f"{path}: no front matter")
    fm = m.group(1)
    has = re.search(r"^last_modified_at:.*$", fm, re.M)
    if not has and path.parent.name == "_posts" and not refresh:
        sys.exit(f"{path}: post has no last_modified_at (not refreshed yet). "
                 "Leave its dates alone, or pass --refresh in its refresh week.")
    line = f"last_modified_at: {date}"
    new = re.sub(r"^last_modified_at:.*$", line, fm, count=1, flags=re.M) if has else fm.rstrip("\r\n") + nl + line
    path.write_bytes((raw[:m.start(1)] + new + raw[m.end(1):]).encode("utf-8"))
    pm = re.search(r"^permalink:\s*['\"]?([^'\"\r\n#]+)", fm, re.M)
    if pm:
        return "/" + pm.group(1).strip().lstrip("/")
    return "/" if path.name == "index.md" and path.parent == ROOT else None


def set_sitemap(url_path, date):
    sm = ROOT / "sitemap.xml"
    raw = sm.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw[:2000] else "\n"
    for cand in dict.fromkeys([url_path, url_path.rstrip("/") or "/", url_path.rstrip("/") + "/"]):
        loc = f"<loc>{SITE}{cand}</loc>"
        if loc not in raw:
            continue
        pat = re.compile(re.escape(loc) + r"(\s*)<lastmod>[^<]*</lastmod>")
        if pat.search(raw):
            raw = pat.sub(lambda mm: f"{loc}{mm.group(1)}<lastmod>{date}</lastmod>", raw, count=1)
        else:
            raw = raw.replace(loc, f"{loc}{nl}    <lastmod>{date}</lastmod>", 1)
        sm.write_bytes(raw.encode("utf-8"))
        return cand
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", help="source files, relative to the repo root")
    ap.add_argument("--date", default=datetime.date.today().isoformat(), help="YYYY-MM-DD (default: today)")
    ap.add_argument("--refresh", action="store_true", help="allow a post's first last_modified_at (refresh week only)")
    a = ap.parse_args()
    datetime.date.fromisoformat(a.date)
    for f in a.files:
        path = (ROOT / f).resolve()
        url = set_front_matter(path, a.date, a.refresh)
        hit = set_sitemap(url, a.date) if url else None
        where = f"sitemap {hit}" if hit else "NOT in sitemap.xml (front matter only)"
        print(f"{f}: last_modified_at {a.date}; {where}")


if __name__ == "__main__":
    main()
