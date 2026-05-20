"""Fetch real SheerID Organization IDs for US universities.

This helper queries SheerID's public org-search endpoint (the same one the
verification widget uses on the browser) so we never have to guess IDs.

Usage:
    python scripts/fetch_us_schools.py                 # use built-in curated list
    python scripts/fetch_us_schools.py names.txt       # one school name per line
    python scripts/fetch_us_schools.py --program <id>  # use a different program

Output:
    Prints Python dict entries to stdout, ready to paste into the UNIVERSITIES
    list in one-verify-tool/main.py, spotify-verify-tool/main.py, etc.
    A JSON copy is also written to scripts/us_schools_fetched.json.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional, Tuple

DEFAULT_PROGRAM_ID = "67c8c14f5f17a83b745e3f82"  # Google One / Gemini (US-only)
THEME_URL = "https://services.sheerid.com/rest/v2/program/{pid}/theme"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

# Curated batch of well-known US universities + likely domains + weight hint.
# Weight reflects rough probability of selection: bigger public flagships and
# brand-name privates score higher.  All entries are TITLE4-eligible, so the
# SheerID search should return a hit for each.
CURATED_US_SCHOOLS: List[Tuple[str, str, int]] = [
    # Ivy League (already partially covered, keep for completeness)
    ("Brown University", "brown.edu", 88),
    ("Dartmouth College", "dartmouth.edu", 86),
    # Big-10 / large public flagships
    ("University of Virginia", "virginia.edu", 92),
    ("University of Iowa", "uiowa.edu", 86),
    ("University of Kansas", "ku.edu", 84),
    ("University of Kentucky", "uky.edu", 84),
    ("University of Tennessee, Knoxville", "utk.edu", 85),
    ("University of Missouri", "missouri.edu", 84),
    ("University of Nebraska-Lincoln", "unl.edu", 84),
    ("University of Oklahoma", "ou.edu", 84),
    ("University of Oregon", "uoregon.edu", 85),
    ("University of Pittsburgh", "pitt.edu", 88),
    ("University of South Carolina", "sc.edu", 85),
    ("University of Utah", "utah.edu", 86),
    ("University of Colorado Boulder", "colorado.edu", 88),
    ("University of Arizona", "arizona.edu", 88),
    ("University of Cincinnati", "uc.edu", 84),
    ("University of Connecticut", "uconn.edu", 86),
    ("University of Delaware", "udel.edu", 84),
    ("University of Houston", "uh.edu", 87),
    ("University of Massachusetts Amherst", "umass.edu", 88),
    ("University of Nevada, Las Vegas", "unlv.edu", 83),
    ("Texas A&M University", "tamu.edu", 92),
    ("Michigan State University", "msu.edu", 90),
    ("Florida State University", "fsu.edu", 88),
    ("Iowa State University", "iastate.edu", 86),
    ("Oregon State University", "oregonstate.edu", 85),
    ("Washington State University", "wsu.edu", 85),
    ("North Carolina State University", "ncsu.edu", 88),
    ("Virginia Tech", "vt.edu", 88),
    ("Rutgers, The State University of New Jersey", "rutgers.edu", 88),
    ("Stony Brook University", "stonybrook.edu", 85),
    ("Binghamton University", "binghamton.edu", 83),
    ("University at Buffalo", "buffalo.edu", 85),
    ("University of California, Santa Cruz", "ucsc.edu", 84),
    ("University of California, Riverside", "ucr.edu", 84),
    ("University of California, Merced", "ucmerced.edu", 80),
    # Strong privates
    ("Johns Hopkins University", "jhu.edu", 90),
    ("Vanderbilt University", "vanderbilt.edu", 88),
    ("Rice University", "rice.edu", 88),
    ("Emory University", "emory.edu", 87),
    ("Washington University in St. Louis", "wustl.edu", 88),
    ("University of Notre Dame", "nd.edu", 88),
    ("Tufts University", "tufts.edu", 86),
    ("Brandeis University", "brandeis.edu", 82),
    ("Wake Forest University", "wfu.edu", 82),
    ("Boston College", "bc.edu", 85),
    ("Georgetown University", "georgetown.edu", 88),
    ("George Washington University", "gwu.edu", 85),
    ("American University", "american.edu", 82),
    ("Syracuse University", "syr.edu", 84),
    ("University of Rochester", "rochester.edu", 84),
    ("Lehigh University", "lehigh.edu", 82),
    ("Villanova University", "villanova.edu", 83),
    # Strong tech / engineering
    ("Rensselaer Polytechnic Institute", "rpi.edu", 84),
    ("Stevens Institute of Technology", "stevens.edu", 82),
    ("Illinois Institute of Technology", "iit.edu", 82),
    ("Rochester Institute of Technology", "rit.edu", 84),
    ("Drexel University", "drexel.edu", 83),
    ("Northeastern University", "northeastern.edu", 88),
    ("Worcester Polytechnic Institute", "wpi.edu", 82),
    # Large CSU / regional comprehensives (often easier to verify)
    ("San Diego State University", "sdsu.edu", 86),
    ("San Francisco State University", "sfsu.edu", 84),
    ("San Jose State University", "sjsu.edu", 86),
    ("California State University, Long Beach", "csulb.edu", 84),
    ("California State University, Fullerton", "fullerton.edu", 84),
    ("California State University, Northridge", "csun.edu", 83),
    # Community colleges (auto-approval friendly)
    ("De Anza College", "deanza.edu", 80),
    ("Pasadena City College", "pasadena.edu", 80),
    ("Houston Community College", "hccs.edu", 78),
    ("Miami Dade College", "mdc.edu", 80),
    ("Tarrant County College District", "tccd.edu", 76),
    ("Lone Star College System", "lonestar.edu", 76),
    ("Valencia College", "valenciacollege.edu", 78),
    ("Broward College", "broward.edu", 76),
]


def _http_get(url: str) -> Optional[dict]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        print(f"   ! HTTP error for {url}: {exc}", file=sys.stderr)
        return None


def get_org_search_url(program_id: str) -> Optional[str]:
    theme = _http_get(THEME_URL.format(pid=program_id))
    if not theme:
        return None
    return (theme.get("config") or {}).get("orgSearchUrl")


def _normalize(text: str) -> str:
    return "".join(ch.lower() for ch in text if ch.isalnum())


def _best_match(items: List[dict], wanted: str) -> Optional[dict]:
    """Pick the item whose name best matches the requested school name."""
    if not items:
        return None
    wanted_norm = _normalize(wanted)
    scored: List[Tuple[int, dict]] = []
    for it in items:
        name = it.get("name", "")
        name_norm = _normalize(name.split(" (")[0])
        if name_norm == wanted_norm:
            return it
        score = 0
        if wanted_norm in name_norm or name_norm in wanted_norm:
            score += 10
        common = sum(1 for token in wanted.lower().split() if token in name.lower())
        score += common
        if it.get("country") == "US":
            score += 1
        scored.append((score, it))
    scored.sort(key=lambda s: s[0], reverse=True)
    best_score, best_item = scored[0]
    if best_score <= 0:
        return None
    return best_item


def search_one(base_url: str, name: str) -> Optional[dict]:
    parts = urllib.parse.urlsplit(base_url)
    query = dict(urllib.parse.parse_qsl(parts.query, keep_blank_values=True))
    query["name"] = name
    new_query = urllib.parse.urlencode(query, safe=",")
    search_url = urllib.parse.urlunsplit(parts._replace(query=new_query))
    data = _http_get(search_url)
    if not data:
        return None
    items = data if isinstance(data, list) else data.get("items", [])
    return _best_match(items, name)


def load_input_names(path: Optional[str]) -> List[Tuple[str, str, int]]:
    if not path:
        return CURATED_US_SCHOOLS
    rows: List[Tuple[str, str, int]] = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            # Accept "Name|domain|weight" or just "Name"
            parts = [p.strip() for p in line.split("|")]
            name = parts[0]
            domain = parts[1] if len(parts) > 1 and parts[1] else "edu"
            weight = int(parts[2]) if len(parts) > 2 and parts[2] else 85
            rows.append((name, domain, weight))
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", help="Optional text file with school names")
    parser.add_argument("--program", default=DEFAULT_PROGRAM_ID, help="SheerID program ID")
    parser.add_argument(
        "--output",
        default=str(Path(__file__).parent / "us_schools_fetched.json"),
        help="Where to write the JSON copy",
    )
    parser.add_argument("--delay", type=float, default=0.4, help="Delay between API calls (seconds)")
    args = parser.parse_args()

    org_search_url = get_org_search_url(args.program)
    if not org_search_url:
        print("Could not load orgSearchUrl from program theme", file=sys.stderr)
        return 1
    print(f"[INFO] orgSearchUrl = {org_search_url}", file=sys.stderr)

    schools = load_input_names(args.input)
    print(f"[INFO] Resolving {len(schools)} schools...", file=sys.stderr)

    resolved: List[Dict] = []
    misses: List[str] = []
    for name, domain, weight in schools:
        hit = search_one(org_search_url, name)
        if not hit:
            print(f"   ❌ {name}", file=sys.stderr)
            misses.append(name)
            time.sleep(args.delay)
            continue
        entry = {
            "id": hit["id"],
            "name": hit["name"],
            "domain": domain,
            "weight": weight,
        }
        resolved.append(entry)
        print(f"   ✅ {name} -> id={hit['id']} ({hit['name']})", file=sys.stderr)
        time.sleep(args.delay)

    Path(args.output).write_text(json.dumps(resolved, indent=2))
    print(f"\n[INFO] Wrote {len(resolved)} entries to {args.output}", file=sys.stderr)
    if misses:
        print(f"[WARN] {len(misses)} unresolved: {misses}", file=sys.stderr)

    # Emit Python dict block ready to paste
    print("\n# ===== paste below into UNIVERSITIES list =====")
    for e in resolved:
        print(
            f'    {{"id": {e["id"]}, "name": {json.dumps(e["name"])}, '
            f'"domain": "{e["domain"]}", "weight": {e["weight"]}}},'
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
