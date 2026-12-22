"""Builds the copies of the map that AI agents and chat assistants can read.

The map itself draws everything with JavaScript from map-data.js, and most chat assistants
read a page without running its scripts. Students paste the map's own link, so the facts have
to be in that page. This writes:

- index.html, between the faculty:start and faculty:end comments: everyone on the map in
  words, as the section below the map.
- directory/: plain HTML pages with more on each person. index.html has everyone, and
  directory/<id>.html has one person each.
- api/: JSON. index.json has everyone's main facts in one file, people/<id>.json has one
  person's full record, clusters.json and methods.json group them.
- llms.txt here and at the site's root: what the site is, what it can't tell you, and where
  the files are.
- sitemap.xml at the site's root: every public page's address, for search engines.

Everything comes from map-data.js and map-data-extended.js, so it can't drift from the
page. PhD students appear only as a count per lab: their names stay on the map page and
out of these bulk files. Faculty emails are kept, as reaching out is the point.

Runs at the end of build_map_data.py, or on its own:
    python3 scripts/build_api.py
"""

import datetime
import html
import json
import os
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = os.path.join(ROOT, "api")
DIRECTORY = os.path.join(ROOT, "directory")
PAGE = os.path.join(ROOT, "index.html")
HOME = "https://qbausc.org/"
SITE = HOME + "faculty-map/"

# When fetch_papers.py last downloaded each roster's papers. Change these when you rerun it.
PAPERS_FETCHED = {"qcb": "2026-10-23", "related": "2026-11-05"}
SOURCES = [
    {"what": "Papers, topics and citations", "from": "OpenAlex", "url": "https://openalex.org"},
    {"what": "QCB roster", "from": "USC QCB faculty page", "url": "https://www.qcb-dornsife.usc.edu/faculty"},
    {"what": "Related faculty, lab sizes and some methods", "from": "USC department and lab websites", "url": None},
    {"what": "Grants (QCB faculty only)", "from": "NIH RePORTER and NSF award search", "url": "https://reporter.nih.gov"},
]

WORLD_NAMES = {
    "qcb/field": "QCB faculty by research field",
    "qcb/technique": "QCB faculty by technique",
    "all/field": "QCB and related USC departments by research field",
    "all/technique": "QCB and related USC departments by technique",
}
GROUP_NAMES = {"core": "Core QCB faculty", "joint": "Joint QCB faculty", "emeritus": "Emeritus QCB faculty",
               "related": "Related USC department"}
LEVELS = ("demonstrated", "firsthand", "potential")
LEVEL_WORDS = {
    "demonstrated": "shown in their papers or lab website",
    "firsthand": "reported by someone who worked in the lab",
    "potential": "the lab generates data this kind of work could use",
}
CAVEATS = [
    "Unofficial: made by QBA, USC's Quantitative Biology student association, not by USC or QCB.",
    "It knows nothing about who is taking students, funding, or fit. Check with the lab.",
    "Research areas come from each person's papers in OpenAlex, so new directions and unpublished work don't show.",
    "Similarity and match scores are relative: the best match is always first, even when nothing fits well.",
    "Lab sizes count everyone a lab's website lists, PI and undergraduates included; some are estimates from co-authors.",
]


def load_js(name):
    """The JSON inside a generated `window.X = {...};` file."""
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        text = f.read()
    start = text.index("=", text.index("window.")) + 1
    return json.loads(text[start:].strip().rstrip(";"))


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


def write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def fresh_dir(path):
    """Empty a generated folder so people who left the map don't keep a page."""
    if os.path.isdir(path):
        shutil.rmtree(path)
    os.makedirs(path)


# ---------- Records ----------

def worlds_of(person_index, n_qcb, worlds):
    """The worlds a person is on: QCB people are on all four, everyone else on the 'all' two."""
    return [k for k in WORLD_NAMES if k in worlds and person_index < worlds[k]["n"]]


def paper(p):
    return {"title": p["t"], "year": p["y"], "venue": p.get("v"), "url": p.get("u")}


def grant(g, fetched):
    end = g.get("e")
    return {
        "source": g["s"], "funder": g.get("f"), "kind": g.get("k"), "title": g.get("t"), "role": g.get("r"),
        "institution": g.get("o") or "USC", "start_year": g.get("a"), "end_date": end, "url": g.get("u"),
        "active": bool(end and end >= fetched),
    }


def build(verbose=True):
    core = load_js("map-data.js")
    extra = load_js("map-data-extended.js")
    people = core["people"] + extra["people"]
    n_qcb = len(core["people"])
    worlds = {**core["worlds"], **extra["worlds"]}
    methods = core["methods"]
    meta = core["meta"]
    fetched = meta["grants"]["fetched"]
    through = meta["through"]

    # Collaborations: QCB edges index the QCB list, extended edges the combined list,
    # which numbers QCB people first, so both index `people`.
    collab = {i: [] for i in range(len(people))}
    for e in core["edges"] + extra["edges"]:
        for a, b in ((e["a"], e["b"]), (e["b"], e["a"])):
            collab[a].append({"id": people[b]["id"], "name": people[b]["name"], "shared_papers": e["n"],
                              "strength": e["s"], "years": [e["y0"], e["y1"]]})
    for rows in collab.values():
        rows.sort(key=lambda r: (-r["strength"], r["name"]))

    records = []
    for i, p in enumerate(people):
        on = worlds_of(i, n_qcb, worlds)
        first, counts = p["years"]
        recent = {str(first + k): c for k, c in enumerate(counts) if first + k > through - 10}
        lab = p.get("lab") or {}
        grants = p.get("grants")
        rec = {
            "id": p["id"],
            "name": p["name"],
            "title": p.get("title"),
            "department": p.get("dept"),
            "group": p["group"],
            "group_name": GROUP_NAMES[p["group"]],
            "institution": "University of Southern California",
            "email": p.get("email"),
            "website": p.get("website"),
            "profile": p.get("profile"),
            "photo": p.get("photo"),
            "page": f"{SITE}directory/{p['id']}.html",
            "research": {
                "areas": {k: worlds[k]["clusters"][worlds[k]["cluster"][i]]["name"] for k in on},
                "topics": [{"topic": t, "share": s} for t, s in p["topics"]],
                "terms": p["terms"][:20],
            },
            "methods": [
                {"method": methods[m["m"]]["name"], "family": methods[m["m"]]["family"], "level": m["l"],
                 "share_of_papers": m["s"], "papers": m["n"], "of_papers": m["of"],
                 "lab_website_says_so": m["w"], "firsthand_note": m.get("f"),
                 "example_paper": paper(m["x"]) if m.get("x") else None}
                for m in sorted(p["methods"], key=lambda m: (LEVELS.index(m["l"]), -m["s"]))
            ],
            "lab": {
                "members": lab.get("size") or None,
                "members_source": lab.get("source"),
                "members_page": lab.get("url"),
                "note": lab.get("note"),
                "qcb_phd_students": len(p.get("students") or []) if i < n_qcb else None,
            },
            "stats": {"papers": p["n"], "h_index": p.get("h"), "citations": p.get("cites"),
                      "first_paper_year": first, "papers_per_year": recent},
            "recent_papers": [paper(x) for x in p.get("papers", [])],
            "grants": None if grants is None else [grant(g, fetched) for g in grants],
            "collaborators_at_usc": collab[i],
            "most_similar": {k: [{"id": people[j]["id"], "name": people[j]["name"]} for j in worlds[k]["similar"][i]]
                             for k in on},
        }
        records.append(rec)

    fresh_dir(os.path.join(API, "people"))
    for rec in records:
        write_json(os.path.join(API, "people", f"{rec['id']}.json"), rec)

    world_info = {}
    clusters_out = {}
    for k, name in WORLD_NAMES.items():
        w = worlds[k]
        members = [[] for _ in w["clusters"]]
        for i in range(w["n"]):
            members[w["cluster"][i]].append(people[i]["id"])
        clusters_out[k] = {
            "description": name,
            "clusters": [{"name": c["name"], "terms": c.get("terms", []), "members": members[c_i]}
                         for c_i, c in enumerate(w["clusters"])],
        }
        world_info[k] = {"description": name, "people": w["n"], "papers": w["papers"], "collaborations": w["edges"],
                         "clusters": [c["name"] for c in w["clusters"]]}
    write_json(os.path.join(API, "clusters.json"), clusters_out)

    by_method = []
    for m_i, m in enumerate(methods):
        row = {"method": m["name"], "family": m["family"], **{lv: [] for lv in LEVELS}}
        for p in people:
            for pm in p["methods"]:
                if pm["m"] == m_i:
                    row[pm["l"]].append({"id": p["id"], "name": p["name"], "share_of_papers": pm["s"]})
        for lv in LEVELS:
            row[lv].sort(key=lambda r: -r["share_of_papers"])
        by_method.append(row)
    write_json(os.path.join(API, "methods.json"), {"levels": LEVEL_WORDS, "methods": by_method})

    index = {
        "name": "QCB Research Map",
        "about": "USC Quantitative and Computational Biology faculty, and faculty in related USC departments, "
                 "described from their published papers: research areas, techniques, labs, grants and co-authors.",
        "map": SITE,
        "directory": SITE + "directory/",
        "papers_through": through,
        "papers_downloaded": PAPERS_FETCHED,
        "grants_checked": fetched,
        "sources": SOURCES,
        "caveats": CAVEATS,
        "method_levels": LEVEL_WORDS,
        "files": {
            "person": SITE + "api/people/{id}.json",
            "clusters": SITE + "api/clusters.json",
            "methods": SITE + "api/methods.json",
        },
        "maps": world_info,
        "people": [
            {"id": r["id"], "name": r["name"], "title": r["title"], "department": r["department"],
             "group": r["group"], "group_name": r["group_name"],
             "areas": r["research"]["areas"], "topics": [t["topic"] for t in r["research"]["topics"]],
             "terms": r["research"]["terms"][:10],
             "methods": {lv: methods_at(r, lv) for lv in LEVELS},
             "latest_paper": latest_paper(r),
             "website": r["website"], "profile": r["profile"], "email": r["email"], "page": r["page"]}
            for r in records
        ],
    }
    write_json(os.path.join(API, "index.json"), index)

    write_directory(records, index)
    write_page_section(records, index)
    write_text(os.path.join(ROOT, "llms.txt"), llms_txt(index, n_qcb, len(records)))
    write_text(os.path.join(os.path.dirname(ROOT), "llms.txt"), home_llms_txt(n_qcb, len(records)))
    write_text(os.path.join(os.path.dirname(ROOT), "sitemap.xml"), sitemap(records))
    if verbose:
        print(f"wrote api/, directory/, llms.txt, sitemap.xml and the faculty section of index.html ({len(records)} people)")


# ---------- Plain HTML for chat assistants ----------

def esc(s):
    return html.escape(str(s), quote=True)


def link(url, text):
    return f'<a href="{esc(url)}">{esc(text)}</a>' if url else esc(text)


PAGE_STYLE = """
:root { color-scheme: light; --bg: #f6f6f7; --surface: #ffffff; --ink: #18181b; --muted: #5f5f67; --line: #e4e4e7; --gold: #ffcc00; }
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) { color-scheme: dark; --bg: #111113; --surface: #1a1a1d; --ink: #ededef; --muted: #a1a1aa; --line: #2e2e33; }
}
:root[data-theme="dark"] { color-scheme: dark; --bg: #111113; --surface: #1a1a1d; --ink: #ededef; --muted: #a1a1aa; --line: #2e2e33; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink); font: 16px/1.55 "Instrument Sans", system-ui, sans-serif; }
main { max-width: 52rem; margin: 0 auto; padding: 24px 16px 64px; }
h1 { font-size: 1.9rem; font-weight: 600; line-height: 1.2; letter-spacing: -0.02em; margin: 0 0 8px; }
h2 { font-size: 1.35rem; font-weight: 600; line-height: 1.25; letter-spacing: -0.015em; margin: 40px 0 8px; }
h3 { font-size: 1.05rem; margin: 0 0 4px; }
a { color: inherit; text-underline-offset: 2px; }
.lede, .muted { color: var(--muted); }
.person { background: var(--surface); border: 1px solid var(--line); border-radius: 6px; padding: 14px 16px; margin: 12px 0; }
.person p { margin: 4px 0; }
dl { display: grid; grid-template-columns: max-content 1fr; gap: 4px 16px; margin: 12px 0; }
dt { color: var(--muted); }
dd { margin: 0; }
ul { padding-left: 20px; }
li { margin: 2px 0; }
.short li { margin: 6px 0; }
.note { border-left: 3px solid var(--gold); padding: 4px 12px; }
@media (max-width: 560px) { dl { grid-template-columns: 1fr; } dt { margin-top: 6px; } }
"""


def page(title, description, body, path):
    """One page of directory/. `path` is its address there; Cloudflare drops the .html, so person pages go without it."""
    up = "../"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{SITE}directory/{path}">
<link rel="alternate" type="text/plain" href="{up}llms.txt" title="Guide for AI assistants">
<link rel="alternate" type="application/json" href="{up}api/index.json" title="JSON data">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400..700&display=swap">
<style>{PAGE_STYLE}</style>
</head>
<body>
<main>
{body}
</main>
</body>
</html>
"""


def caveat_block():
    items = "".join(f"<li>{esc(c)}</li>" for c in CAVEATS)
    return f'<div class="note"><p><strong>Before you rely on this:</strong></p><ul>{items}</ul></div>'


def methods_at(r, level):
    return [m["method"] for m in r["methods"] if m["level"] == level]


def latest_paper(r):
    return max(r["recent_papers"], key=lambda p: p["year"], default=None)


def method_line(r, level):
    return "; ".join(methods_at(r, level))


def person_facts(r, full=True):
    """The facts about one person as a definition list."""
    rows = []
    areas = r["research"]["areas"]
    field = areas.get("qcb/field") or areas.get("all/field")
    technique = areas.get("qcb/technique") or areas.get("all/technique")
    role = [r["title"], r["department"] if not r["title"] or r["department"] not in r["title"] else None]
    rows.append(("Role", "; ".join(x for x in role + [r["group_name"] if full else None] if x)))
    if field:
        rows.append(("Research area", field))
    if technique:
        rows.append(("Technique group", technique))
    topics = ", ".join(t["topic"] for t in r["research"]["topics"][:None if full else 3])
    if topics:
        rows.append(("Main topics", topics))
    rows.append(("Key terms", ", ".join(r["research"]["terms"][:12 if full else 8])))
    shown = method_line(r, "demonstrated")
    if shown:
        rows.append(("Demonstrated methods", shown))
    first = method_line(r, "firsthand")
    if first:
        rows.append(("Methods reported firsthand by a student", first))
    maybe = method_line(r, "potential")
    if maybe:
        rows.append(("Potential methods (not shown in their work)", maybe))
    lab = r["lab"]
    size = []
    if lab["members"]:
        how = {"website": "from the lab website", "estimate": "estimated from co-authors"}.get(lab["members_source"], "")
        size.append(f"about {lab['members']} people {how}".strip())
    if lab["qcb_phd_students"]:
        size.append(f"{lab['qcb_phd_students']} QCB PhD student{'s' if lab['qcb_phd_students'] > 1 else ''}")
    if size:
        rows.append(("Lab", "; ".join(size)))
    s = r["stats"]
    if full:
        rows.append(("Publication record", f"{s['papers']} papers since {s['first_paper_year']}"
                     + (f", h-index {s['h_index']}" if s["h_index"] else "")))
    grants = r["grants"]
    if grants is not None:
        active = [g for g in grants if g["active"]]
        if not full:
            rows.append(("Active grants", str(len(active)) if active else "none found"))
        else:
            rows.append(("Active grants", "; ".join(f"{g['funder'] or g['source']}: {g['title']}" for g in active[:4])
                         + (f" (and {len(active) - 4} more)" if len(active) > 4 else "") if active else "none found"))
    collab = r["collaborators_at_usc"][:5 if full else 3]
    if collab:
        rows.append(("Publishes with", ", ".join(f"{c['name']} ({c['shared_papers']})" for c in collab)))
    contact = [x for x in (r["email"] and f'<a href="mailto:{esc(r["email"])}">{esc(r["email"])}</a>',
                           r["website"] and link(r["website"], "lab website"),
                           r["profile"] and link(r["profile"], "faculty profile")) if x]
    out = ["<dl>"]
    for k, v in rows:
        out.append(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>")
    if contact:
        out.append(f"<dt>Contact</dt><dd>{' · '.join(contact)}</dd>")
    out.append("</dl>")
    return "".join(out)


def recent_list(r, n=5):
    items = "".join(f"<li>{link(p['url'], p['title'])} ({esc(p['venue'] or '')}{', ' if p['venue'] else ''}{p['year']})</li>"
                    for p in r["recent_papers"][:n])
    return f"<p><strong>Recent papers</strong></p><ul>{items}</ul>" if items else ""


def faculty_groups(records):
    """Everyone under a heading: QCB by group, then related faculty by department."""
    groups = [(GROUP_NAMES[g], [r for r in records if r["group"] == g]) for g in ("core", "joint", "emeritus")]
    related = [r for r in records if r["group"] == "related"]
    for dept in sorted({r["department"] for r in related}):
        groups.append((f"Related field, not QCB faculty: {dept}",
                       sorted((r for r in related if r["department"] == dept), key=lambda r: r["name"])))
    return groups


def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def dates(index):
    got = index["papers_downloaded"]
    return (f"Papers were downloaded from OpenAlex on {long_date(got['qcb'])} (QCB) and {long_date(got['related'])} "
            f"(related fields), and grants were checked on {long_date(index['grants_checked'])}.")


# ---------- The section below the map ----------

def bare(url):
    """An address short enough to read, and still whole if a reader drops the link."""
    return re.sub(r"^https?://(www\.)?|/$", "", url)


def main_area(r):
    areas = r["research"]["areas"]
    return areas.get("qcb/field") or areas["all/field"]


def in_a_line(r):
    topics = "; ".join(t["topic"] for t in r["research"]["topics"][:2])
    return (f'<li><a href="directory/{esc(r["id"])}.html">{esc(r["name"])}</a>: '
            f'{esc(main_area(r))}{". " + esc(topics) if topics else ""}</li>')


def in_words(r):
    """One person, as a few labelled lines that make sense on their own.

    The name is a plain heading: reader modes drop a heading that's only a link."""
    role = r["title"] or ""
    new = latest_paper(r)
    if r["department"] and r["department"] not in role:
        role = f"{role}, {r['department']}" if role else r["department"]
    kind = r["group_name"] if r["group"] != "related" else "Related field, not QCB faculty"
    lines = [
        ("Research area", esc(main_area(r))),
        ("Topics", esc("; ".join(t["topic"] for t in r["research"]["topics"]))),
        ("Key terms", esc(", ".join(r["research"]["terms"][:8]))),
        ("Demonstrated methods", esc(method_line(r, "demonstrated"))),
        ("Firsthand, from a student", esc(method_line(r, "firsthand"))),
        ("Potential methods", esc(method_line(r, "potential"))),
        ("Latest paper", f"{link(new['url'], new['title'])} ({new['year']})" if new else ""),
        ("Lab website", r["website"] and link(r["website"], bare(r["website"]))),
        ("Faculty profile", r["profile"] and link(r["profile"], bare(r["profile"]))),
    ]
    facts = "\n".join(f"<p><b>{k}:</b> {v}</p>" for k, v in lines if v)
    return (f'<article>\n<h4>{esc(r["name"])}</h4>\n'
            f"<p>{esc(kind)}. {esc(role)}.</p>\n{facts}\n"
            f'<p><a href="directory/{esc(r["id"])}.html">More about {esc(r["name"])}</a></p>\n</article>')


def write_page_section(records, index):
    """Put everyone into index.html itself, so the map's own link is enough for a reader without JavaScript."""
    n_qcb = sum(r["group"] != "related" for r in records)
    # One flat run of people, with no box per group: reader modes keep the box they think is the
    # article and drop its neighbours, which lost 60 of the 161.
    groups = "\n".join(f"<h3>{esc(title)} ({len(rows)})</h3>\n" + "\n".join(map(in_words, rows))
                       for title, rows in faculty_groups(records))
    # Chat assistants may read only the start of a long page (Claude's reader stopped near 40,000
    # characters), so everyone gets one short line before anyone gets a full entry.
    short = "\n".join(f"<h4>{esc(title)}</h4>\n<ul>\n" + "\n".join(map(in_a_line, rows)) + "\n</ul>"
                      for title, rows in faculty_groups(records))
    url = lambda path: f'<a href="{path or "./"}">{SITE}{path}</a>'
    section = f"""<section class="everyone" id="everyone" aria-labelledby="everyone-title">
<h2 id="everyone-title" tabindex="-1">Everyone on the map, in words</h2>
<p>This page covers {len(records)} USC faculty: {n_qcb} in Quantitative and Computational Biology (QCB) and {len(records) - n_qcb} in related fields. Students in QBA, USC's Quantitative Biology Association, made it. It isn't an official USC or QCB page.</p>
<p><b>Where this comes from.</b> Topics, key terms and papers come from each person's publications in <a href="https://openalex.org">OpenAlex</a>. Research areas are groups found by comparing those papers, with names we wrote. {esc(dates(index))}</p>
<p><b>How to read the methods.</b> Demonstrated: shown in their papers or on the lab's website. Firsthand: reported by a student who worked there. Potential: the lab makes data this method could use, but we haven't seen them use it. Labels come from word matching, so some are wrong or missing.</p>
<p><b>What it can't tell you.</b> Nothing here says whether a lab is taking students, and neither similar research nor a listed grant means that it is. New directions and unpublished work don't show. Check the lab's website and ask.</p>
<p><b>Using ChatGPT or Claude?</b> Paste this page's address, {url("")}, and say what you're interested in and what you'd like to learn. There's more on each person (lab size, grants, co-authors, contact) in the faculty directory, {url("directory/")}. The same data as JSON is at {url("api/index.json")}, and {url("llms.txt")} is a guide for AI tools.</p>
<h3>Everyone in one line</h3>
<p>All {len(records)} people, each with a research area and up to two main topics. A name opens that person's own page, with their methods, papers and links. The same people are described more fully below this list.</p>
{short}
{groups}
</section>"""
    with open(PAGE, encoding="utf-8") as f:
        text, found = re.subn(r"(<!-- faculty:start[^>]*-->\n).*?(\n<!-- faculty:end -->)", lambda m: m[1] + section + m[2],
                              f.read(), flags=re.S)
    if found != 1:
        raise SystemExit("index.html should have one faculty:start and one faculty:end comment")
    write_text(PAGE, text)


def write_directory(records, index):
    fresh_dir(DIRECTORY)
    by_id = {r["id"]: r for r in records}
    related = [r for r in records if r["group"] == "related"]

    # One page per person.
    for r in records:
        similar = []
        for k, rows in r["most_similar"].items():
            names = ", ".join(f'<a href="{esc(x["id"])}.html">{esc(x["name"])}</a>' for x in rows)
            similar.append(f"<li>{esc(WORLD_NAMES[k])}: {names}</li>")
        methods = "".join(
            f"<li>{esc(m['method'])}: {esc(m['level'])} ({esc(LEVEL_WORDS[m['level']])})"
            + (f", {round(m['share_of_papers'] * 100)}% of papers" if m["share_of_papers"] else "")
            + (f". {esc(m['firsthand_note'])}" if m["firsthand_note"] else "") + "</li>"
            for m in r["methods"])
        body = f"""<p class="muted"><a href="./">All faculty</a> · <a href="../">Interactive map</a> · <a href="../api/people/{esc(r['id'])}.json">JSON</a></p>
<h1>{esc(r['name'])}</h1>
<p class="lede">{esc(r['title'] or '')}{' · ' if r['title'] else ''}{esc(r['department'] or '')}, University of Southern California</p>
{person_facts(r)}
{recent_list(r, 5)}
{f'<p><strong>Methods in detail</strong></p><ul>{methods}</ul>' if methods else ''}
{f'<p><strong>Most similar research</strong></p><ul>{"".join(similar)}</ul>' if similar else ''}
{caveat_block()}
"""
        write_text(os.path.join(DIRECTORY, f"{r['id']}.html"),
                   page(f"{r['name']}, USC faculty", f"{r['name']}'s research, methods, lab and contact, from the QCB Research Map.", body,
                        r["id"]))

    def group_section(title, rows):
        blocks = "".join(f'<section class="person" id="{esc(r["id"])}"><h3><a href="{esc(r["id"])}.html">{esc(r["name"])}</a></h3>'
                         f"{person_facts(r, full=False)}</section>" for r in rows)
        return f"<h2>{esc(title)} ({len(rows)})</h2>{blocks}"

    areas = "".join(
        f"<li><strong>{esc(c['name'])}</strong>: {esc(', '.join(by_id[m]['name'] for m in c['members']))}</li>"
        for c in json.load(open(os.path.join(API, "clusters.json"), encoding="utf-8"))["qcb/field"]["clusters"])

    groups = "\n".join(group_section(title, rows) for title, rows in faculty_groups(records))
    body = f"""<p class="muted"><a href="../">Interactive map</a> · <a href="../llms.txt">Guide for AI assistants</a> · <a href="../api/index.json">JSON</a></p>
<h1>QCB faculty directory</h1>
<p class="lede">USC Quantitative and Computational Biology faculty, and {len(related)} people in related USC departments, described from their published papers (through {index['papers_through']}). It goes with the <a href="../">QCB Research Map</a>. {esc(dates(index))}</p>
<p><strong>Asking an AI assistant for advice?</strong> Give it this page's address and describe your interests, the skills you have and want to learn, and whether you prefer wet lab, computational, or both work. Ask it to suggest faculty and explain why, then check their lab websites.</p>
{caveat_block()}
<h2>Research areas</h2>
<ul>{areas}</ul>
{groups}
"""
    write_text(os.path.join(DIRECTORY, "index.html"),
               page("QCB faculty directory", "USC Quantitative and Computational Biology faculty and related departments: research areas, methods, labs and contacts, in plain text.", body, ""))


def llms_txt(index, n_qcb, n_all):
    caveats = "\n".join(f"- {c}" for c in CAVEATS)
    areas = "\n".join(f"- {name}" for name in index["maps"]["qcb/field"]["clusters"])
    return f"""# QCB Research Map

> An unofficial map of USC's Quantitative and Computational Biology (QCB) faculty ({n_qcb} people) and {n_all - n_qcb} faculty in related USC departments, built by QBA (USC's Quantitative Biology student association) from their published papers in OpenAlex. It shows who works on what, which techniques each lab uses, lab sizes, grants and who publishes together. Students use it to find labs to contact.

[The map]({index['map']}) is interactive, and the same page describes all {n_all} people in words below it, readable without JavaScript. The directory and JSON below say more about each person.

{dates(index)}

## Caveats

{caveats}

## Plain text

- [Faculty directory]({index['directory']}): everyone, with research area, topics, methods, lab size, active grants (QCB only), co-authors and contact.
- One page per person: {index['directory']}{{id}}.html, with recent papers, methods in detail and most similar colleagues. Person ids are listed in the JSON index.

## JSON

- [Index]({index['map']}api/index.json): everyone in one file, with research areas, topics, key terms, methods by level, latest paper and links.
- Person: {index['map']}api/people/{{id}}.json
- [Research clusters]({index['map']}api/clusters.json) for each of the four maps.
- [Methods]({index['map']}api/methods.json): who does which of 37 quantitative and computational methods, at three levels (demonstrated, firsthand, potential).

## Research areas of the QCB faculty

{areas}
"""


def home_llms_txt(n_qcb, n_all):
    """The guide at the site's root, where AI tools look first. It points to the one for the map."""
    return f"""# QBA: Quantitative Biology Association at USC

> Student-made tools for USC's Quantitative Biology (QBIO) community. Unofficial: not made by USC.

## Research map

- [QCB Research Map]({SITE}): {n_qcb} Quantitative and Computational Biology faculty and {n_all - n_qcb} in related USC fields, with each person's research, methods and links in the page's text. Use this to suggest labs that fit a student's interests.
- [Faculty directory]({SITE}directory/): the same people with lab sizes, grants, co-authors and contact.
- [JSON]({SITE}api/index.json): everyone in one file.
- [Guide to the research map's data]({SITE}llms.txt): every file, dates, and what the data can't tell you.

It doesn't know who is taking students. Tell students to check with the lab.

## Course map

- [QBIO course map]({HOME}course-dependency-graph/): prerequisites for the Quantitative Biology BS. Needs JavaScript.
"""


def sitemap(records):
    """Every public page, at the address it really has, so search engines aren't sent through a redirect."""
    urls = [f"{HOME}website/", f"{HOME}course-dependency-graph/", SITE, f"{SITE}history", f"{SITE}directory/"]
    urls += [f"{SITE}directory/{r['id']}" for r in records]
    rows = "".join(f"  <url><loc>{esc(u)}</loc></url>\n" for u in urls)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!-- Written by faculty-map/scripts/build_api.py -->
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{rows}</urlset>
"""


if __name__ == "__main__":
    build()
