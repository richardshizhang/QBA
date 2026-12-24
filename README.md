# QBA Projects

Tools built for QBA, the Quantitative Biology Association, USC's student club for anyone curious about quantitative biology (QBIO), major or not. Each project lives in its own folder.

| Project | What it is |
| --- | --- |
| [website](website/) | The QBA homepage. Its 3D particle sculptures run from a sugar to a dividing cell, then turn into the two maps below, drawn from their real data. |
| [course-dependency-graph](course-dependency-graph/) · [**open the map**](https://qbausc.org/course-dependency-graph/) | Interactive prerequisite map of the QBIO BS for planning course order. It covers AP credit, requirement waivers and offering history. |
| [faculty-map](faculty-map/) · [**open the map**](https://qbausc.org/faculty-map/) | Interactive map of USC QCB faculty by research similarity, with lines between people who have published together. Search by person or topic, or describe your interests to find your closest faculty. The page also describes everyone in words, so you can paste its link into ChatGPT or Claude and ask. |

## How it's served

Every push to `main` publishes the whole repo at [qbausc.org](https://qbausc.org/), on Cloudflare. GitHub Pages still serves a copy at the old address, and each page names its qbausc.org address as the real one. These files at the root control what people get:

| File | What it does |
| --- | --- |
| `wrangler.jsonc` | Cloudflare's settings, including which page to show for an address that doesn't exist |
| `.assetsignore` | What stays off the site. Keep `.git` in it: without that line the repo's git data would be public. |
| `404.html` | The page for an address that doesn't exist |
| `sitemap.xml` | Every public page, for search engines. `faculty-map/scripts/build_api.py` writes it, so add a new project's page there. |
| `robots.txt` | Lets search engines in and points them to the sitemap |

These are unofficial student-made tools. Always confirm academic plans with a QBIO advisor and your STARS report.
