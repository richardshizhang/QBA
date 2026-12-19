# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=2.3,<3"]
# ///
"""MCP server for the QCB Research Map: lets an AI agent search USC Quantitative and
Computational Biology faculty (and related USC departments) by research interests, and
look people up.

It reads the map's published data (api/*.json and the match tables), so it needs no clone
of the repository:

    uv run https://richardshizhang.github.io/QBA/faculty-map/mcp/server.py

With --local it reads the files next to it in a checkout instead (for testing a build
before it's published).

search_faculty is a line-for-line port of the matcher in index.html (readText, splitRun,
textDot, rankLinks, weakness), so an agent gets the same ranking the map shows. Keep the
two in step: mcp/parity.py checks them against each other.
"""

import argparse
import base64
import json
import os
import re
import sys
import urllib.request

SITE = "https://richardshizhang.github.io/QBA/faculty-map/"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MATCH_FILES = {"qcb": "match-data.js", "all": "match-data-extended.js"}

INSTRUCTIONS = """Data about USC faculty in Quantitative and Computational Biology (QCB, 48 people) and
113 more in related USC departments (biological sciences, biomedical engineering, biostatistics,
neuroscience and others), built by QBA, USC's Quantitative Biology student association, from
their papers in OpenAlex. Use it to help a student find labs to contact.

Caveats to pass on: it is unofficial; it knows nothing about who is taking students, funding or
fit; research areas come from published papers, so new directions don't show; match scores are
relative, so the best match comes first even when nothing fits well (search_faculty flags weak
matches). Suggest the student read a recent paper and check the lab website before emailing."""

# ---------- Data ----------

_cache = {}
_local = False


def _read(path):
    """A published file's text, from the site or (with --local) from this checkout."""
    if path not in _cache:
        if _local:
            with open(os.path.join(HERE, path), encoding="utf-8") as f:
                _cache[path] = f.read()
        else:
            req = urllib.request.Request(SITE + path, headers={"User-Agent": "qcb-map-mcp"})
            with urllib.request.urlopen(req, timeout=60) as r:
                _cache[path] = r.read().decode("utf-8")
    return _cache[path]


def _json(path):
    key = ("json", path)
    if key not in _cache:
        _cache[key] = json.loads(_read(path))
    return _cache[key]


def _js(path):
    """The object inside a generated `window.X = {...};` file."""
    key = ("js", path)
    if key not in _cache:
        text = _read(path)
        _cache[key] = json.loads(text[text.index("=", text.index("window.")) + 1:].strip().rstrip(";"))
    return _cache[key]


def index():
    return _json("api/index.json")


def person(pid):
    return _json(f"api/people/{pid}.json")


# ---------- The matcher, ported from index.html ----------

OPINION_WORDS = ["avoid", "avoiding", "hate", "dislike", "instead", "prefer", "rather", "dont"]
CONTRACTION = re.compile(r"\b(do|does|did|is|are|was|were|ca|wo|could|would|should|have|has|had)n['’]?t\b", re.ASCII)
POSSESSIVE = re.compile(r"['’]s\b", re.ASCII)
SPLIT = re.compile(r"[^a-z0-9\s]+")
WORD = re.compile(r"[a-z0-9-]+")
NO_S = re.compile(r"(ss|us|is)$")


def stem(w):
    return w[:-1] if len(w) > 3 and w.endswith("s") and not NO_S.search(w) else w


class Table:
    def __init__(self, raw):
        b = lambda s: base64.b64decode(s)  # noqa: E731
        signed = lambda s: [x - 256 if x > 127 else x for x in b(s)]  # noqa: E731
        self.terms = raw["terms"].split("|")
        self.n, self.top, self.longest = raw["n"], raw["top"], raw["longest"]
        self.unit = raw["range"] / 127
        self.aliases = raw["aliases"]
        self.breaks = set(raw["breaks"])
        self.skip = set(raw["skip"]) | set(OPINION_WORDS)
        self.index = {}
        for k, t in enumerate(self.terms):
            self.index[" ".join(stem(w) for w in t.replace("-", " ").split(" "))] = k
        self.rarity = list(b(raw["rarity"]))
        self.people = list(b(raw["people"]))
        self.scores = signed(raw["scores"])
        self.floor = signed(raw["floor"])

    def row(self, k):
        """termRow: how strongly term k points at each person."""
        row = [self.floor[k] * self.unit] * self.n
        for c in range(k * self.top, (k + 1) * self.top):
            row[self.people[c]] = self.scores[c] * self.unit
        return row


def table(scope):
    key = ("table", scope)
    if key not in _cache:
        _cache[key] = Table(_js(MATCH_FILES[scope]))
    return _cache[key]


def runs_of(M, text):
    runs = []
    text = POSSESSIVE.sub("", text).replace("'", "").replace("’", "").replace("-", " ")
    for part in SPLIT.split(text):
        run = []
        for word in part.split():
            if len(word) >= 3 and not word[0].isdigit() and word not in M.breaks:
                run.append(word)
                continue
            if run:
                runs.append(run)
            run = []
        if run:
            runs.append(run)
    return runs


def split_run(M, words):
    keys = [stem(w) for w in words]
    inf = float("inf")
    best = [0.0] + [inf] * len(keys)
    back = [None] * (len(keys) + 1)

    def single(i, k):
        if k is not None:
            return 1.2
        return 0 if keys[i] in M.skip or words[i] in M.skip else 2

    for i in range(len(keys)):
        for n in range(1, M.longest + 1):
            if i + n > len(keys):
                break
            k = M.index.get(" ".join(keys[i:i + n]))
            if n > 1 and k is None:
                continue
            cost = best[i] + (1 - M.rarity[k] / 25500 if n > 1 else single(i, k))
            if cost < best[i + n]:
                best[i + n] = cost
                back[i + n] = {"from": i, "k": k, "n": n}
    pieces = []
    i = len(keys)
    while i > 0:
        b = back[i]
        pieces.insert(0, {**b, "word": words[b["from"]]})
        i = b["from"]
    return pieces


def read_text(M, text):
    clean = CONTRACTION.sub(lambda m: m.group(1) + " not", text.lower()[:4000])
    clean = WORD.sub(lambda m: M.aliases.get(m.group(0), m.group(0)), clean)
    found, missing, apart, skipped = {}, {}, {}, {}
    for run in runs_of(M, clean):
        words = []
        for piece in split_run(M, run):
            if piece["n"] == 1 and (piece["word"] in M.skip or stem(piece["word"]) in M.skip):
                skipped[piece["word"]] = 1
            else:
                words.append(piece)
        for at, p in enumerate(words):
            if p["k"] is None:
                missing[p["word"]] = 1
            else:
                found.setdefault(M.terms[p["k"]], p["k"])
            nxt = words[at + 1] if at + 1 < len(words) else None
            if (nxt and p["n"] == 1 and nxt["n"] == 1 and nxt["from"] == p["from"] + 1
                    and p["k"] is not None and nxt["k"] is not None):
                apart[f"{p['word']} {nxt['word']}"] = 1
    return {"found": list(found.items()), "missing": list(missing), "apart": list(apart),
            "skipped": [w for w in skipped if w not in OPINION_WORDS]}


def match(M, text, leave_out=(), shown=None, top=8):
    """textDot + rankLinks + weakness. `shown` limits who can be ranked, like the map's filters."""
    reading = read_text(M, text)
    found = reading["found"]
    out = set(leave_out)
    used = [(t, k) for t, k in found if t not in out]
    left = [(t, k) for t, k in found if t in out]
    if not used:
        used, left = found, []
    if not used:
        return {"reading": reading, "links": [], "weak": "nothing", "used": [], "left": []}
    rows = {k: M.row(k) for _, k in used + left}
    value = [0.0] * M.n
    total = 0
    for _, k in used:
        total += M.rarity[k]
        r = rows[k]
        for i in range(M.n):
            value[i] += M.rarity[k] * r[i]
    for i in range(M.n):
        value[i] /= total
    for _, k in left:
        r, base = rows[k], M.floor[k] * M.unit
        for i in range(M.n):
            value[i] -= max(0, r[i] - base)

    def why(j):
        scored = [(t, rows[k][j] * M.rarity[k]) for t, k in used]
        scored = [s for s in scored if s[1] > 0]
        scored.sort(key=lambda s: -s[1])
        return [t for t, _ in scored[:3]]

    order = sorted((i for i in range(M.n) if shown is None or shown(i)), key=lambda i: -value[i])
    if not order:
        return {"reading": reading, "links": [], "weak": "nobody", "used": used, "left": left}
    best = max(value[order[0]], 1e-6)
    links = [{"j": j, "rel": max(0, value[j]) / best, "terms": why(j)} for j in order[:max(top, 8)]]

    def strongest(j):
        return max(rows[k][j] for _, k in used)

    # Judged on the top 8, as the map does, however many are returned.
    if max(strongest(link["j"]) for link in links[:8]) < 1.5:
        weak = "chance"
    else:
        words = sum(len(re.split(r"[ -]", t)) for t, _ in found)
        weak = "part" if len(reading["missing"]) >= words else ""
    return {"reading": reading, "links": links[:top], "weak": weak, "used": used, "left": left}


WEAK_NOTES = {
    "chance": "Weak match: none of these people's papers stand out on these topics, so the order is close to chance. "
              "These words may be outside what these faculty publish on.",
    "part": "Partial match: many of the words weren't found in these faculty's papers, so the ranking rests on the few that were.",
    "nothing": "None of the words were found in these faculty's papers. Try naming research topics or methods.",
    "nobody": "No one is left to rank with these filters.",
}


# ---------- Tools ----------

def _find(name_or_id):
    """People whose id or name matches, best first."""
    q = name_or_id.strip().lower()
    people = index()["people"]
    exact = [p for p in people if p["id"] == q or p["name"].lower() == q]
    if exact:
        return exact
    words = q.replace(",", " ").split()
    return [p for p in people if all(w in p["name"].lower() for w in words)]


def _brief(p):
    return {"id": p["id"], "name": p["name"], "department": p["department"], "group": p["group"]}


def search_faculty(interests: str, scope: str = "all", leave_out: list[str] | None = None, top: int = 8,
                   include_emeritus: bool = True) -> dict:
    """Rank faculty by how strongly their papers use the topics and methods in `interests`.

    interests: free text, like a student would type: "protein design and machine learning,
        some Python". Phrases are kept whole when the papers use them.
    scope: "qcb" for the 48 QCB faculty only, "all" (default) to add 113 faculty from related
        USC departments.
    leave_out: topics (as returned in `topics_read`) to rank down, such as ["cancer"].
    top: how many people to return, at most 20.
    include_emeritus: false to leave emeritus faculty out.

    Returns the ranked people with the topics that tie them to the query, the topics read,
    words not found, and a `warning` when the match is weak. Scores are relative to the best
    match (1.0), not absolute fit.
    """
    if scope not in MATCH_FILES:
        return {"error": 'scope must be "qcb" or "all"'}
    M = table(scope)
    people = index()["people"]
    top = max(1, min(int(top), 20))
    shown = None if include_emeritus else (lambda i: people[i]["group"] != "emeritus")
    res = match(M, interests, leave_out or [], shown, top)
    out = {
        "topics_read": [t for t, _ in res["reading"]["found"]],
        "left_out": [t for t, _ in res["left"]],
        "not_found": res["reading"]["missing"],
        "ignored": res["reading"]["skipped"],
        "results": [
            {**_brief(people[link["j"]]), "relative_score": round(link["rel"], 3), "shared_topics": link["terms"],
             "research_areas": people[link["j"]]["areas"], "email": people[link["j"]]["email"],
             "details": f"{SITE}directory/{people[link['j']]['id']}.html"}
            for link in res["links"] if link["rel"] > 0
        ],
        "caveat": "Ranked by how strongly their papers use these topics. It knows nothing about openings, mentoring or fit.",
    }
    if res["reading"]["apart"]:
        out["matched_separately"] = res["reading"]["apart"]
    if res["weak"]:
        out["warning"] = WEAK_NOTES[res["weak"]]
    return out


def get_faculty(name_or_id: str) -> dict:
    """Everything the map knows about one faculty member: title, department, research areas,
    topics, methods (with how they're known), lab size, number of QCB PhD students, papers,
    grants (QCB faculty only), USC co-authors, most similar colleagues, email and links.

    name_or_id: a person id from another tool, or a name or part of one ("Rohs", "remo rohs").
    """
    hits = _find(name_or_id)
    if not hits:
        return {"error": f"No one matches {name_or_id!r}. Use search_faculty or list_research_areas to find people."}
    if len(hits) > 1:
        return {"matches": [_brief(p) for p in hits[:20]], "note": "Several people match; call again with an id."}
    rec = dict(person(hits[0]["id"]))
    rec.pop("photo", None)
    return rec


def similar_faculty(name_or_id: str, by: str = "field") -> dict:
    """The five faculty whose research is most similar to one person's.

    by: "field" (what their papers are about) or "technique" (which methods they use).
    Returns one list per map the person is on: the QCB-only map and the map with related departments.
    """
    if by not in ("field", "technique"):
        return {"error": 'by must be "field" or "technique"'}
    hits = _find(name_or_id)
    if len(hits) != 1:
        return get_faculty(name_or_id) if hits else {"error": f"No one matches {name_or_id!r}."}
    rec = person(hits[0]["id"])
    return {"person": rec["name"],
            "most_similar": {k: v for k, v in rec["most_similar"].items() if k.endswith("/" + by)}}


def list_research_areas(scope: str = "qcb", by: str = "field") -> dict:
    """The map's research clusters and who is in each: a quick overview of what these faculty work on.

    scope: "qcb" (48 QCB faculty) or "all" (with 113 from related departments).
    by: "field" (topics) or "technique" (methods).
    """
    key = f"{scope}/{by}"
    clusters = _json("api/clusters.json")
    if key not in clusters:
        return {"error": 'scope must be "qcb" or "all", and by "field" or "technique"'}
    names = {p["id"]: p["name"] for p in index()["people"]}
    return {"map": clusters[key]["description"],
            "areas": [{"name": c["name"], "key_terms": c["terms"][:8], "people": [names[m] for m in c["members"]]}
                      for c in clusters[key]["clusters"]]}


def faculty_by_method(method: str = "", level: str = "") -> dict:
    """Who works with a quantitative or computational method, such as "single-cell",
    "molecular simulation", "deep learning" or "neuroimaging". Leave `method` empty to list all 37.

    level: "demonstrated" (their papers or website show it), "firsthand" (reported by someone who
    worked there), "potential" (the lab generates data this method could use), or empty for all.
    """
    data = _json("api/methods.json")
    if not method.strip():
        return {"methods": [{"method": m["method"], "family": m["family"]} for m in data["methods"]],
                "levels": data["levels"]}
    q = method.strip().lower()
    hits = [m for m in data["methods"] if q in m["method"].lower() or q in m["family"].lower()]
    if not hits:
        words = q.split()
        hits = [m for m in data["methods"] if any(w in m["method"].lower() for w in words)]
    if not hits:
        return {"error": f"No method matches {method!r}.", "methods": [m["method"] for m in data["methods"]]}
    levels = [level] if level else ["demonstrated", "firsthand", "potential"]
    return {"levels": {lv: data["levels"][lv] for lv in levels if lv in data["levels"]},
            "methods": [{"method": m["method"], "family": m["family"],
                         **{lv: m[lv] for lv in levels if lv in m}} for m in hits]}


TOOLS = [search_faculty, get_faculty, similar_faculty, list_research_areas, faculty_by_method]


def main():
    global _local
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--local", action="store_true", help="read the files in this checkout instead of the site")
    _local = ap.parse_args().local
    from mcp.server.mcpserver import MCPServer
    from mcp.types import ToolAnnotations

    server = MCPServer("qcb-research-map", instructions=INSTRUCTIONS, website_url=SITE)
    for fn in TOOLS:
        server.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))(fn)
    server.run("stdio")


if __name__ == "__main__":
    sys.exit(main())
