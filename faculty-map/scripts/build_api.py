"""Builds the copies of the map that AI agents and chat assistants can read.

The map itself draws everything with JavaScript from map-data.js, so a chat assistant
given its link (most fetchers don't run scripts) sees only the intro text. This writes:

- api/: JSON for programs and the MCP server in mcp/. index.json lists everyone,
  people/<id>.json has one person's full record, clusters.json and methods.json group them.
- directory/: plain HTML pages with the same facts in words. index.html holds the QCB
  faculty in full and everyone else in short, and directory/<id>.html has one person each.
- llms.txt: what the site is, what it can't tell you, and where the files are.

Everything comes from map-data.js and map-data-extended.js, so it can't drift from the
page. PhD students appear only as a count per lab: their names stay on the map page and
out of these bulk files. Faculty emails are kept, as reaching out is the point.

Runs at the end of build_map_data.py and build_match_data.py, or on its own:
    python3 scripts/build_api.py
"""

import html
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = os.path.join(ROOT, "api")
DIRECTORY = os.path.join(ROOT, "directory")
SITE = "https://richardshizhang.github.io/QBA/faculty-map/"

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
        "grants_checked": fetched,
        "caveats": CAVEATS,
        "files": {
            "person": SITE + "api/people/{id}.json",
            "clusters": SITE + "api/clusters.json",
            "methods": SITE + "api/methods.json",
            "match_tables": {"qcb": SITE + "match-data.js", "all": SITE + "match-data-extended.js"},
        },
        "maps": world_info,
        "people": [
            {"id": r["id"], "name": r["name"], "department": r["department"], "group": r["group"],
             "areas": r["research"]["areas"], "topics": [t["topic"] for t in r["research"]["topics"][:3]],
             "email": r["email"]}
            for r in records
        ],
    }
    write_json(os.path.join(API, "index.json"), index)

    write_directory(records, index)
    write_text(os.path.join(ROOT, "llms.txt"), llms_txt(index, n_qcb, len(records)))
    if verbose:
        print(f"wrote api/ and directory/ ({len(records)} people) and llms.txt")


# ---------- Plain HTML for chat assistants ----------

def esc(s):
    return html.escape(str(s), quote=True)


def link(url, text):
    return f'<a href="{esc(url)}">{esc(text)}</a>' if url else esc(text)


PAGE_STYLE = """
:root { --bg: #f4f4f1; --surface: #ffffff; --ink: #16181c; --muted: #5d6066; --line: #dcdcd5; --gold: #ffcc00; }
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) { --bg: #121316; --surface: #1b1d21; --ink: #ecece8; --muted: #a3a5aa; --line: #33353a; }
}
:root[data-theme="dark"] { --bg: #121316; --surface: #1b1d21; --ink: #ecece8; --muted: #a3a5aa; --line: #33353a; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink); font: 16px/1.55 "Libre Franklin", system-ui, sans-serif; }
main { max-width: 52rem; margin: 0 auto; padding: 24px 16px 64px; }
h1 { font: 600 1.9rem/1.2 "Source Serif 4", Georgia, serif; margin: 0 0 8px; }
h2 { font: 600 1.35rem/1.25 "Source Serif 4", Georgia, serif; margin: 40px 0 8px; }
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


def page(title, description, body, depth=1):
    up = "../" * depth
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="alternate" type="text/plain" href="{up}llms.txt" title="Guide for AI assistants">
<link rel="alternate" type="application/json" href="{up}api/index.json" title="JSON data">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Libre+Franklin:wght@400..700&family=Source+Serif+4:opsz,wght@8..60,400..700&display=swap">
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


def method_line(r, level):
    names = [m["method"] for m in r["methods"] if m["level"] == level]
    return "; ".join(names)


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
        rows.append(("Methods used", shown))
    first = method_line(r, "firsthand")
    if first:
        rows.append(("Methods reported by lab members", first))
    if full:
        maybe = method_line(r, "potential")
        if maybe:
            rows.append(("Data suited to", maybe))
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
                           full and r["profile"] and link(r["profile"], "faculty profile")) if x]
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


def write_directory(records, index):
    fresh_dir(DIRECTORY)
    by_id = {r["id"]: r for r in records}
    qcb = [r for r in records if r["group"] != "related"]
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
                   page(f"{r['name']}, USC faculty", f"{r['name']}'s research, methods, lab and contact, from the QCB Research Map.", body))

    # The index: QCB in full, everyone else in a line or two.
    def group_section(group):
        rows = [r for r in qcb if r["group"] == group]
        blocks = "".join(f'<section class="person" id="{esc(r["id"])}"><h3><a href="{esc(r["id"])}.html">{esc(r["name"])}</a></h3>'
                         f"{person_facts(r, full=False)}</section>" for r in rows)
        return f"<h2>{esc(GROUP_NAMES[group])} ({len(rows)})</h2>{blocks}"

    short = "".join(
        f'<li><a href="{esc(r["id"])}.html">{esc(r["name"])}</a>, {esc(r["department"] or "")}. '
        f'{esc(r["research"]["areas"].get("all/field", ""))}: {esc(", ".join(t["topic"] for t in r["research"]["topics"][:3]))}.'
        + (f' {esc(r["email"])}' if r["email"] else "") + "</li>"
        for r in sorted(related, key=lambda r: (r["department"] or "", r["name"])))

    areas = "".join(
        f"<li><strong>{esc(c['name'])}</strong>: {esc(', '.join(by_id[m]['name'] for m in c['members']))}</li>"
        for c in json.load(open(os.path.join(API, "clusters.json"), encoding="utf-8"))["qcb/field"]["clusters"])

    body = f"""<p class="muted"><a href="../">Interactive map</a> · <a href="../llms.txt">Guide for AI assistants</a> · <a href="../api/index.json">JSON</a></p>
<h1>QCB faculty directory</h1>
<p class="lede">USC Quantitative and Computational Biology faculty, and {len(related)} people in related USC departments, described from their published papers (through {index['papers_through']}). This is the text version of the <a href="../">QCB Research Map</a>, for reading or for pasting into an AI assistant.</p>
<p><strong>Asking an AI assistant for advice?</strong> Give it this page's address and describe your interests, the skills you have and want to learn, and whether you prefer wet lab, computational, or both work. Ask it to suggest faculty and explain why, then check their lab websites.</p>
{caveat_block()}
<h2>Research areas</h2>
<ul>{areas}</ul>
{group_section("core")}
{group_section("joint")}
{group_section("emeritus")}
<h2>Related USC departments ({len(related)})</h2>
<p class="muted">Each has a full page with methods, papers and contact details.</p>
<ul class="short">{short}</ul>
"""
    write_text(os.path.join(DIRECTORY, "index.html"),
               page("QCB faculty directory", "USC Quantitative and Computational Biology faculty and related departments: research areas, methods, labs and contacts, in plain text.", body, depth=1))


def llms_txt(index, n_qcb, n_all):
    caveats = "\n".join(f"- {c}" for c in CAVEATS)
    areas = "\n".join(f"- {name}" for name in index["maps"]["qcb/field"]["clusters"])
    return f"""# QCB Research Map

> An unofficial map of USC's Quantitative and Computational Biology (QCB) faculty ({n_qcb} people) and {n_all - n_qcb} faculty in related USC departments, built by QBA (USC's Quantitative Biology student association) from their published papers in OpenAlex. It shows who works on what, which techniques each lab uses, lab sizes, grants and who publishes together. Students use it to find labs to contact.

The interactive map at {index['map']} draws everything with JavaScript. If you can't run scripts, read the plain-text directory or the JSON below instead.

## Caveats

{caveats}

## Plain text

- [Faculty directory]({index['directory']}): every QCB faculty member with research area, topics, methods, lab size, active grants, co-authors and contact; one line each for the related departments.
- One page per person: {index['directory']}{{id}}.html, with recent papers, methods in detail and most similar colleagues. Person ids are listed in the JSON index.

## JSON

- [Index]({index['map']}api/index.json): everyone, with research areas and top topics.
- Person: {index['map']}api/people/{{id}}.json
- [Research clusters]({index['map']}api/clusters.json) for each of the four maps.
- [Methods]({index['map']}api/methods.json): who does which of 37 quantitative and computational methods, at three levels (demonstrated, firsthand, potential).

## Research areas of the QCB faculty

{areas}

## Agents

An MCP server in the source repository (faculty-map/mcp/) searches these faculty by interests with the same matcher as the map, and looks people up. Papers are counted through {index['papers_through']}; grants were checked on {index['grants_checked']}.
"""


if __name__ == "__main__":
    build()
