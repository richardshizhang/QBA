"""Per-school settings for the OpenAlex and grants scripts.

Each school has data/schools/<slug>/school.json:

    name                   "University of Southern California"
    short_name             "USC", used in report text
    openalex_institutions  OpenAlex institution ids ("I1174212"); child institutions
                           count too, through OpenAlex's lineage
    email_domains          the school's email domains ("usc.edu"), for roster adapters
                           and hand checks; no script reads it yet
    grant_orgs             lowercase text that marks a NIH/NSF organization name as
                           the school ("southern california")
    default_department     assumed for a person whose roster entry lists none
    department_fields      roster department -> OpenAlex fields (topic.field.display_name)
                           its research should land in; only breaks ties between
                           same-name authors in resolve_authors.py

USC's data files predate this and stay where they were, in data/. Every other school
keeps its files in data/schools/<slug>/ (its roster is roster.json there, in
data/faculty.json's shape), so a run with --school <other> never writes over USC's.

Scripts take --school (default usc) through add_argument() and load() it in main().
"""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
SCHOOLS = os.path.join(DATA, "schools")
DEFAULT = "usc"
OPENALEX = "https://openalex.org/"


class School:
    def __init__(self, slug, cfg):
        self.slug = slug
        self.name = cfg["name"]
        self.short_name = cfg["short_name"]
        self.institutions = list(cfg["openalex_institutions"])            # short ids
        self.institution_urls = {OPENALEX + i for i in self.institutions}  # as OpenAlex lists them
        self.email_domains = [d.lower() for d in cfg.get("email_domains", [])]
        self.grant_orgs = [s.lower() for s in cfg.get("grant_orgs", [])]
        self.default_department = cfg.get("default_department")
        self.department_fields = cfg.get("department_fields", {})

    @property
    def is_default(self):
        return self.slug == DEFAULT

    @property
    def institution_filter(self):
        """The ids for an OpenAlex filter value: "I1|I2"."""
        return "|".join(self.institutions)

    def at_school(self, inst):
        """True if an OpenAlex institution object is the school or one of its children."""
        return any(i in self.institution_urls for i in (inst.get("lineage") or [inst.get("id")]))

    def any_at_school(self, insts):
        return any(self.at_school(i) for i in insts or [])

    def is_grant_org(self, name):
        """True if a NIH/NSF organization name is the school."""
        name = (name or "").lower()
        return any(s in name for s in self.grant_orgs)

    def path(self, *parts):
        """A data file of this school: data/<parts> for USC, data/schools/<slug>/<parts> otherwise."""
        return os.path.join(DATA if self.is_default else os.path.join(SCHOOLS, self.slug), *parts)

    def roster_path(self):
        return self.path("faculty.json" if self.is_default else "roster.json")


def load(slug=DEFAULT):
    path = os.path.join(SCHOOLS, slug, "school.json")
    if not os.path.exists(path):
        have = sorted(d for d in os.listdir(SCHOOLS) if os.path.exists(os.path.join(SCHOOLS, d, "school.json")))
        raise SystemExit(f"No {os.path.relpath(path, ROOT)}; schools set up: {', '.join(have)}")
    with open(path, encoding="utf-8") as f:
        return School(slug, json.load(f))


def add_argument(ap):
    ap.add_argument("--school", default=DEFAULT,
                    help=f"which data/schools/<slug>/school.json to use (default {DEFAULT})")
