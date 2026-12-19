#!/usr/bin/env python3
"""Build history.html, the page on how QCB grew, from hand-checked facts and our papers.

- data/history.json holds the facts: milestones, when each person joined, who has left,
  and a source link for every date. Edit that file to change or add a fact.
- data/history-topics.json holds how many of today's faculty worked on each topic in each
  five-year period. --topics recounts it, and needs the gitignored data/papers/ files.
- scripts/history-template.html is the page's layout and styles.

The page is plain HTML with everything in it, so it reads without JavaScript and chat
assistants can read it too. The script on it only runs the dark mode switch and the list of
names under the topic chart.

    python3 scripts/build_history.py             # rebuild history.html
    python3 scripts/build_history.py --topics    # recount the topics first

How topics are counted. Each paper goes to the closest of the map's nine research clusters,
by the angle between the paper's SPECTER2 vector and the average of the cluster's members
(each member counting once, however much they publish). A person counts toward a topic in a
period if at least three of their papers then, and a fifth of them, are on it. Looser rules
let stray papers through: two of thirty put a chemist in ocean ecology. Only papers
that list USC for that person count, and only from the year they joined the faculty, so work
from before USC or from student days stays out. Counting people instead of papers keeps the largest labs
from swamping everyone: two of them wrote 42% of these papers since 2015.
"""

import argparse
import collections
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
FACTS = os.path.join(DATA, "history.json")
TOPICS = os.path.join(DATA, "history-topics.json")
TEMPLATE = os.path.join(ROOT, "scripts", "history-template.html")
PAGE = os.path.join(ROOT, "history.html")
MIN_PAPERS, MIN_SHARE = 3, 0.2
PERIODS = [(y, y + 4) for y in range(1982, 2027, 5)]   # nine equal periods, 1982-86 to 2022-26
MARKS = {"confirmed": "", "self": "self-reported", "estimated": "estimated", "unknown": "unknown"}

esc = html.escape


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def clusters():
    """Each person's research cluster on the map: {id: {"name", "color", "hollow"}}, in size order."""
    layout = load(os.path.join(DATA, "layout.json"))["faculty"]
    names = load(os.path.join(DATA, "cluster-names.json"))
    number = {f["id"]: f["cluster"] for f in layout}
    named = {number[n["anchor"]]: n for n in names}
    return {i: named[c] for i, c in number.items()}


def count_topics(facts):
    import numpy as np

    works = load(os.path.join(DATA, "papers", "papers.json"))["works"]
    saved = np.load(os.path.join(DATA, "papers", "specter2.npz"))
    vectors = saved["vectors"].astype("float32")
    vectors -= vectors.mean(0)
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    row = {w: i for i, w in enumerate(saved["ids"])}
    cluster = clusters()

    papers = collections.defaultdict(list)   # person -> (year, row, listed USC)
    for key, work in works.items():
        if work["duplicate_of"] or not work["year"] or key not in row:
            continue
        for person, on in work["faculty"].items():
            if on["keep"] and person in facts["faculty"]:
                papers[person].append((work["year"], row[key], on["usc"]))

    names = list(dict.fromkeys(c["name"] for c in cluster.values()))
    centers = []
    for name in names:
        members = [vectors[[r for _, r, _ in papers[p]]].mean(0) for p in papers if cluster[p]["name"] == name]
        center = np.mean(members, 0)
        centers.append(center / np.linalg.norm(center))
    topic = np.argmax(vectors @ np.stack(centers).T, 1)

    people = {name: [[] for _ in PERIODS] for name in names}
    active = [0] * len(PERIODS)
    for person in facts["faculty"]:
        fact = facts["faculty"][person]
        start = fact["usc"] or fact.get("papers_from") or 0
        for k, (a, b) in enumerate(PERIODS):
            on = [names[topic[r]] for y, r, usc in papers[person] if usc and max(a, start) <= y <= b]
            if not on:
                continue
            active[k] += 1
            for name, n in collections.Counter(on).items():
                if n >= MIN_PAPERS and n / len(on) >= MIN_SHARE:
                    people[name][k].append(person)
    color = {c["name"]: c for c in cluster.values()}
    order = sorted(names, key=lambda n: [-len(p) for p in reversed(people[n])])
    out = {
        "counted": load(os.path.join(DATA, "papers", "papers.json"))["fetched"]["remo-rohs"]["date"],
        "periods": PERIODS,
        "active": active,
        "topics": [{"name": n, "color": color[n]["color"], "hollow": bool(color[n].get("hollow")),
                    "people": people[n]} for n in order],
    }
    with open(TOPICS, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("counted topics for", len(papers), "people")


def span(a, b):
    return f"{a}–{b % 100:02d}"


class Page:
    def __init__(self, facts, topics):
        self.facts, self.topics = facts, topics
        roster = load(os.path.join(DATA, "faculty.json"))["faculty"]
        self.name = {p["id"]: p["name"] for p in roster}
        self.last = {p["id"]: p["last"] for p in roster}
        self.cluster = clusters()

    def link(self, source, label=None):
        """A source is ["label", "url"], a key into "links", or ["label", "key"]."""
        links = self.facts["links"]
        if isinstance(source, str):
            source = links[source]
        text, url = source
        url = links.get(url, url)
        if not url.startswith("https://"):
            raise SystemExit(f"not a link: {source}")
        return f'<a href="{esc(url)}">{esc(label or text)}</a>'

    def dot(self, person):
        c = self.cluster[person]
        return f'<span class="dot h-{c["color"]}{" hollow" if c.get("hollow") else ""}" aria-hidden="true"></span>'

    def key(self):
        return "".join(
            f'<li><span class="dot h-{t["color"]}{" hollow" if t["hollow"] else ""}" aria-hidden="true"></span>{esc(t["name"])}</li>'
            for t in self.topics["topics"])

    def timeline(self):
        joined = collections.defaultdict(list)
        for person, fact in self.facts["faculty"].items():
            if fact["usc"]:
                joined[fact["usc"]].append(person)
        events = {m["year"]: m for m in self.facts["milestones"]}
        gaps = {g["after"]: g["text"] for g in self.facts["gaps"]}
        rows = []
        for year in sorted(set(joined) | set(events)):
            parts, kind = [], "small"
            if year in events:
                m = events[year]
                kind = "before" if m.get("before") else "big"
                parts.append(f'<h3>{esc(m["title"])}</h3><p>{esc(m["text"])}</p>'
                             f'<p class="src">{" · ".join(self.link(s) for s in m["sources"])}</p>')
            if joined[year]:
                people = sorted(joined[year], key=lambda p: (list(MARKS).index(self.facts["faculty"][p]["mark"]), self.last[p]))
                items = []
                for p in people:
                    mark = MARKS[self.facts["faculty"][p]["mark"]]
                    items.append(f'<li>{self.dot(p)}<a href="#{p}">{esc(self.name[p])}</a>'
                                 + (f' <span class="mark">{mark}</span>' if mark else "") + "</li>")
                parts.append(f'<ul class="joined" aria-label="Joined the USC faculty in {year}">{"".join(items)}</ul>')
            rows.append(f'<li class="{kind}"><span class="when">{year}</span><div>{"".join(parts)}</div></li>')
            if year in gaps:
                rows.append(f'<li class="gap"><span class="when" aria-hidden="true"></span><div><p>{esc(gaps[year])}</p></div></li>')
        return "\n".join(rows)

    def unknown(self):
        names = [self.name[p] for p, f in self.facts["faculty"].items() if f["mark"] == "unknown"]
        return esc(", ".join(names[:-1]) + " and " + names[-1])

    def chart(self):
        """One row per topic, one column per period. The roles are written out because laying a
        table out as a grid, as phones do here, drops the built-in ones."""
        most = max(len(p) for t in self.topics["topics"] for p in t["people"])
        head = "".join(f'<th role="columnheader" scope="col" aria-label="{span(a, b)}"><span class="full">{span(a, b)}</span>'
                       f'<span class="short">’{a % 100:02d}</span></th>' for a, b in self.topics["periods"])
        body = []
        for r, t in enumerate(self.topics["topics"]):
            cells = []
            for k, people in enumerate(t["people"]):
                if not people:
                    cells.append('<td role="gridcell"><span class="none">0</span></td>')
                    continue
                n, (a, b) = len(people), self.topics["periods"][k]
                cells.append(f'<td role="gridcell"><button type="button" data-r="{r}" data-k="{k}" aria-pressed="false" '
                             f'aria-label="{n} in {esc(t["name"])}, {span(a, b)}"><span class="ball" style="--s:{(n / most) ** .5:.3f}"></span>'
                             f'<span class="n">{n}</span></button></td>')
            body.append(f'<tr role="row" class="h-{t["color"]}{" hollow" if t["hollow"] else ""}"><th role="rowheader" scope="row">{esc(t["name"])}</th>{"".join(cells)}</tr>')
        foot = "".join(f'<td role="gridcell">{n}</td>' for n in self.topics["active"])
        return (f'<thead role="rowgroup"><tr role="row"><th role="columnheader" class="corner"><span class="sr">Research area</span></th>{head}</tr></thead>'
                f'<tbody role="rowgroup">{"".join(body)}</tbody>'
                f'<tfoot role="rowgroup"><tr role="row"><th role="rowheader" scope="row">Faculty with papers then</th>{foot}</tr></tfoot>')

    def people(self):
        """Rows for the table of dates: oldest first, then the unknowns."""
        order = sorted(self.facts["faculty"].items(), key=lambda kv: (kv[1]["usc"] or 9999, self.last[kv[0]]))
        rows = []
        for person, f in order:
            about = {"confirmed": "Confirmed", "self": "Self-reported", "estimated": "Estimated", "unknown": "Not found"}[f["mark"]]
            year = {"estimated": f.get("shown") or f"about {f['usc']}", "unknown": "unknown"}.get(f["mark"], f["usc"])
            evidence = about + (": " + ", ".join(self.link(s) for s in f["sources"]) if f["sources"] else "")
            if f.get("note"):
                evidence += f'. <span class="note">{esc(f["note"])}</span>'
            q = f.get("qcb")
            if not q:
                qcb = "Same time" if f["usc"] else ""
            elif "joined" in q:
                qcb = f'{esc(q["joined"])}, {self.link(q["source"])}'
            elif "listed" in q:
                qcb = "On the " + self.link(["", q.get("list") or f'list-{q["listed"]}'], f'{q["listed"]} list')
            else:
                qcb = esc(q["text"])
            rows.append(f'<tr role="row" id="{person}"><th role="rowheader" scope="row">{self.dot(person)}{esc(self.name[person])}</th>'
                        f'<td role="cell" class="year">{year}</td><td role="cell">{evidence}</td>'
                        f'<td role="cell" data-label="With QCB">{qcb or "–"}</td></tr>')
        return "\n".join(rows)

    def former(self):
        rows = []
        for f in self.facts["former"]:
            src = ", ".join(self.link(s) for s in f["sources"])
            rows.append(f'<tr role="row"><th role="rowheader" scope="row">{esc(f["name"])}</th><td role="cell" data-label="At USC">{esc(f["here"])}</td>'
                        f'<td role="cell" data-label="Then">{esc(f["then"])}</td><td role="cell" data-label="Source">{src}</td></tr>')
        return "\n".join(rows)

    def still_here(self):
        return "".join(f'<li>{esc(f["name"])}, on the {self.link(["", f["list"]], f["listed"] + " list")}, is {self.link([f["now"], f["source"]])}</li>'
                       for f in self.facts["still_here"])

    def names(self):
        """What the chart's buttons show: names per topic and period."""
        data = [{"t": t["name"], "p": [[self.name[p] for p in sorted(c, key=self.last.get)] for c in t["people"]]}
                for t in self.topics["topics"]]
        return json.dumps({"periods": [span(a, b) for a, b in self.topics["periods"]], "active": self.topics["active"],
                           "topics": data}, ensure_ascii=False).replace("</", "<\\/")


def build():
    facts, topics = load(FACTS), load(TOPICS)
    roster = {p["id"] for p in load(os.path.join(DATA, "faculty.json"))["faculty"] if p["id"] in clusters()}
    if roster != set(facts["faculty"]):
        raise SystemExit(f"history.json and the map's roster differ: {sorted(roster ^ set(facts['faculty']))}")
    page = Page(facts, topics)
    marks = collections.Counter(f["mark"] for f in facts["faculty"].values())
    year, month, day = facts["checked"].split("-")
    month = "January February March April May June July August September October November December".split()[int(month) - 1]
    first, last = topics["active"][0], topics["active"][-1]
    values = {
        "KEY": page.key(), "TIMELINE": page.timeline(), "UNKNOWN": page.unknown(), "CHART": page.chart(),
        "PEOPLE": page.people(), "FORMER": page.former(), "NAMES": page.names(), "STILLHERE": page.still_here(),
        "UNTRACED": esc(", ".join(facts["untraced"][:-1]) + " and " + facts["untraced"][-1]),
        "TOTAL": len(facts["faculty"]), "CONFIRMED": marks["confirmed"], "SELF": marks["self"],
        "ESTIMATED": marks["estimated"], "NOTFOUND": marks["unknown"], "FIRST": first, "LAST": last,
        "CHECKED": f"{month} {int(day)}, {year}",
    }
    with open(TEMPLATE, encoding="utf-8") as f:
        text = re.sub(r"\{\{(\w+)\}\}", lambda m: str(values[m[1]]), f.read())
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"history.html: {len(facts['milestones'])} milestones, {len(facts['faculty'])} people "
          f"({dict(marks)}), {len(facts['former'])} former")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--topics", action="store_true", help="recount the topics from data/papers/ first")
    if parser.parse_args().topics:
        count_topics(load(FACTS))
    build()
