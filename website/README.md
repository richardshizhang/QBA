# QBA website

The homepage for QBA, the Quantitative Biology Association at USC. It's a static page with no build step and no dependencies beyond a Google Font and the GoatCounter visit counter.

To preview it, run `python3 -m http.server 8127 --bind 127.0.0.1` in the repo root and open http://localhost:8127/website/. The links to the two maps are relative, so serve the whole repo, not just this folder.

## The particles

One WebGL canvas sits behind the page. Every `[data-stage]` element is a spot where the particles gather, so the sculptures follow the layout at any width. Scrolling to another stage sends the same particles there to form its shape.

- **Hero:** five objects at their places on a real log scale: ribose (posed as the logo's Q, oxygens in gold), DNA, a nucleosome, an adenovirus and a dividing cell. It steps through them every 8 seconds until someone picks one, drags or pauses.
- **Courses:** the real prerequisite graph, with the same steps as the course map's opening view.
- **Research:** the research map's 3D positions, with spheres sized by lab and coloured by cluster.

Point at anything to see its name: atoms, histones, chromosomes, courses with their titles, and professors. On a touch screen, tap a course or a professor; a tap in the hero goes to the next shape. The names are set by `mark()` in `shapes.js`.

People who ask their system for less motion get still shapes. Without WebGL, the text and links still work.

## Files

| Path | What it is |
| --- | --- |
| `index.html` | The page, its styles and its controls |
| `shapes.js` | The geometry of every sculpture |
| `scene.js` | The renderer, morphs, pointer input and labels |
| `home-data.js` | Course and faculty data, generated |
| `scripts/build_home_data.mjs` | Builds `home-data.js` from the two maps' data |
| `share/` | The pictures shown when someone shares a link: one each for the homepage, both maps and the history page |
| `scripts/share-cards.html` | The page those pictures are screenshots of |

After either map's data changes, run `node website/scripts/build_home_data.mjs`. The units table and the "48 faculty" in `index.html` are typed by hand, so check those too.

## Join section

"Come join us" in `index.html` links to QBA's Instagram and says what the club ran in fall 2026. Update the semester and the events when a new one starts, and add a regular meeting time there if QBA has one. The header's Join link goes to `#join`, so `https://qbausc.org/website/#join` works as a link to share.

## Share pictures

Each page's `og:` and `twitter:` tags name its picture in `share/`. To remake them after a change to the look, the wording or the data, serve the repo as above and take a screenshot of each card:

```bash
for card in home courses research history; do
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --hide-scrollbars \
    --force-color-profile=srgb --force-prefers-reduced-motion --window-size=1200,630 --virtual-time-budget=5000 \
    --screenshot="$PWD/website/share/$card.png" \
    "http://127.0.0.1:8127/website/scripts/share-cards.html?card=$card"
done
```

Slack, iMessage and others keep the old picture for a while. A new file name gets around that.

The root `index.html` only forwards here, but it's what qbausc.org itself serves, so it carries the homepage's tags too. If you change them, change both.
