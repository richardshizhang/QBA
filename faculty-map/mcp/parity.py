"""Checks that search_faculty in server.py ranks people exactly as the map does.

parity-cases.json holds what the page showed for each query, captured by typing the query
into the map in a browser with every group shown. Recapture it after changing the matcher in
index.html or rebuilding the match tables, then run:

    python3 mcp/parity.py          # against this checkout
    python3 mcp/parity.py --site   # against the published files
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import server  # noqa: E402

server._local = "--site" not in sys.argv
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "parity-cases.json"), encoding="utf-8") as f:
    cases = json.load(f)["cases"]

bad = 0
for c in cases:
    res = server.search_faculty(c["query"], scope=c["scope"])
    got = [r["name"] for r in res["results"]]
    weak = "chance" if "close to chance" in res.get("warning", "") else ""
    if got != c["names"] or ("weak" in c and weak != c["weak"]):
        bad += 1
        print(f"DIFFERS [{c['scope']}] {c['query']!r}\n  page:   {c['names']}\n  python: {got}")
print(f"{len(cases) - bad} of {len(cases)} queries rank the same as the page.")
sys.exit(1 if bad else 0)
