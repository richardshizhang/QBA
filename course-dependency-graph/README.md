# QBIO Course Map

An interactive prerequisite map of USC's **Quantitative Biology (BS)**, built for QBA members planning their course order.

**Live:** https://qbausc.org/course-dependency-graph/

- **Two views of one map.** It opens on the whole map, course codes only. Zoom in (+, or "Tick what you've taken") for each course's title, terms and a circle to tick. If you come back with courses marked, it opens zoomed in. The last view you used is remembered.
- **Words on the right, controls at the bottom left.** The right side says what you can do next and lists the requirements, one square per unit; click one for its rules and courses. Map/Plan, search, Filters and zoom sit in one bar over the map. On phones and tablets the right side becomes a sheet that scrolls up over the map.
- **Columns are the earliest step you could take each course**, one step after its prerequisites. When a prerequisite can be met several ways, the column follows the fastest option (QBIO 475 sits right after QBIO 310, not after MATH 407).
- **Click a course** to highlight what it needs (dark lines) and what it opens up (gold). The side panel shows the exact prerequisite logic, corequisites, restrictions, a description, and which terms it actually ran.
- **Tick the circles** next to courses you've taken. The map then shows what you can take next: those courses get a red ring, and darker lines run from what you've marked into them. Ticking one option of a requirement hides its alternatives (taking PHYS 135a hides 151/161/171; BISC 221 hides 220); unticking brings them back. The requirements panel tracks progress without double counting, as the catalogue requires: each course counts toward one requirement (Computing first, then Specialization, Capstone, and Electives last), and a course used elsewhere is marked "in Computing", "in Specialization" or "extra". Sections can be collapsed. Ticks are saved in the browser only, unless you copy a plan link.
- **"Can take now" has conditions.** A solid red ring means every prerequisite is met. A dashed ring means you can take the course once something else is sorted: a corequisite taken before or alongside it (PHYS 152 with MATH 226 or 229), a waived requirement that the department still has to accept as a prerequisite, or a restriction such as class standing or instructor permission (BISC 410 and 473). The course's details list what's left, and "You can take next" groups courses the same way.
- **Mark a course you're taking now** from its details ("Taking it now"). Its circle is half filled, it counts as passed so the map shows what opens up next term, and the requirements panel shows it as "in progress". Ticking its circle marks it as taken.
- **"Planning for"**, under Filters, picks Fall, Spring or Summer and greys out courses that didn't run in that term during the scanned terms (or, with no history, that the catalogue doesn't list for it). A course's details also flag when the catalogue's "Terms Offered" disagrees with when it actually ran, comparing Fall and Spring only: QBIO 475 is listed for Spring but ran every Fall from 2023 to 2026.
- **Plan** takes the map's place and lays out your courses term by term. Pick your first term and it sets up eight Fall and Spring terms; a Summer can go between any Spring and the Fall after it. A term holds courses from the map (add them from the plan's search box, or with "Add to …" in a course's details), placeholders for courses you haven't picked yet (WRIT 150 and 340, the GE seminar and categories, language courses, minor courses, free electives), and write-ins with their own units. Items can be moved between terms or removed, and units changed where the course allows it. The plan is saved in the browser with your ticks, and "Clear my marks" clears it too.
- **A term picker** takes the place of "Planning for" once you have a plan. Pick a term, in the bar over the map or by clicking its name in the plan, and the map shows that point: courses planned before it count as passed, courses in the same term count toward corequisites, courses that don't run in that season are greyed out, and the rings and "You can take in …" show what's open. Courses you've marked as taking now but haven't put in the plan count as passed in every term, and the plan offers to put them in the current term. With no plan, the map works as before.
- **Each term checks itself.** A term flags a prerequisite not done before it, a corequisite not in it or earlier, a course that didn't run in that season, a course already taken or covered by AP credit, a course planned twice, and more than 18 units. The plan's total adds its own units, the courses you've marked taken or in progress outside it, and other units you enter (AP, transfer), against the 128 the degree needs. Major courses that carry a GE category (BISC 120 is GE-D, MATH 125 is GE-F) count toward that GE placeholder.
- **Demo plans** are nine ready-made plans: four without AP credit and five with it, including two three-year ones and two with a Business Finance minor. They're on the plan's start screen, and behind "Demo plans" in the header of a plan you already have. They move to the year you start. Opening one only shows it, with nothing saved, until you press "Use this plan" (or "Replace mine with this"). Each lists what it assumes and what to watch for. No advisor has reviewed them, and the page says so.
- **Copy link**, in the plan's header, copies a link that holds the whole plan: its terms, units and write-ins, plus your ticks, AP credit, waivers and study-abroad credit. Open it on a phone, send it to an advisor, or keep it as a backup. A browser with nothing saved takes the plan straight in. One with a plan or ticks of its own shows the linked plan first and asks whether to keep yours or replace it; nothing is saved until you choose. Anything in a link that isn't on the map is left out, and a damaged or cut-short link says so and changes nothing. A link is a copy, so later changes need a new one.
- **Print** puts the plan on one page: each term with its courses, units and warnings, what's still needed, what's done outside the plan, the catalogue year, and a line saying it's unofficial. The text shrinks to fit a very full plan. The browser's own print command does the same while the plan is open. Choose "Save as PDF" in the print dialog for a file.
- **Untick "What I've taken"** under Filters to hide the courses you've ticked. Everything that depended on them shifts left, so step 1 becomes what you can take now. A hidden course still opens from search or the requirements panel, where you can untick it.
- Specialization and Upper-Division Electives can also be satisfied with study-abroad credit: click the "Study abroad specialization 1–3" / "Study abroad elective 1–2" placeholders to count them (electives as 4 units each).
- AP credit unlocks later courses and counts for the foundational requirements (e.g. MATH 125), but not for Specialization or Electives: AP Calc BC 5 skips MATH 126 without satisfying a Specialization course (`"examCredit": false` on those sections).
- **Enter AP and placement credit** under "AP & placement credit" (e.g. AP Calc BC 5 waives MATH 125 and 126; AP CS A waives CSCI 102). Courses that an exam can waive carry an `AP` badge. Credited and waived courses move into an "AP & waived" column before step 1, and everything that depends on them shifts left; a requirement split across steps merges back into one box (e.g. with AP Calc, PHYS 151/161/171 join PHYS 135a at step 1). The column's **Hide** button (or "AP and waived" under Filters) removes it while keeping the shifted layout.
- **Mark advisor waivers** with the "Waive" button in a course's or requirement box's details. A waiver covers the whole requirement line, e.g. all of Physics I, and STARS shows it as CW (course waiver) or RW (requirement waiver). Waived requirements count toward progress, but a requirement waiver doesn't by itself clear a later course's prerequisite: the department teaching that course decides. Until you tick "Also accepted as a prerequisite" in the waived requirement's details, courses that need it show with a dashed ring. A waiver of an outside course (CSCI 102) is a prerequisite waiver, so it counts straight away.
- **Research and variable units.** The Research Experience section counts units toward its 6. QBIO 490 and 499 run for 1–8 units, so once you mark one as taken or in progress it gets a units field (in its details and in the requirements panel); enter the total if you take it more than once. Until then it counts its minimum, 1 unit.
- **Catalogue year.** Requirements follow the 2026–2027 catalogue. Students follow the catalogue year on their STARS report, usually the year they started, and "How to read the map" (the ⓘ button) says to check with an advisor if that's a different year.
- **Boxes with several codes** are one catalogue requirement line with alternatives (e.g. Physics I = PHYS 135a / 151 / 161 / 171). If the options open up at different steps, the requirement appears once per step, marked "also step N".
- Solid line = required. Dashed line = one of several options, or needed by only some of the alternatives in the box. Lines show the fastest routes; selecting a course also highlights its slower alternatives.

It's a static page with no build step and no dependencies beyond two Google Fonts and the GoatCounter visit counter.

## Plan links

A link looks like `…/course-dependency-graph/#plan=1.<data>`. `1` is the format's version, and the data is JSON in URL-safe base64, in the shape the page already saves under `qbio-course-map:v1` but with the plan's items grouped by term. It sits after the `#`, a part browsers never send, so neither the server nor GoatCounter sees it. It's readable by anyone who has the link, though, so treat a link like the plan itself.

`packPlan()` writes the data, and `readLink()` and `unpackPlan()` check it with the same rules as the saved copy (`loadMarks()`), then the page shows it as text, never as HTML. If the format has to change, raise the version and keep reading version 1, since people will have old links.

Both buttons are hidden when the page runs inside a frame. That covers the claude.ai artifact copy, where links after the `#` and the print dialog don't work.

## Files

| Path | What it is |
| --- | --- |
| `index.html` | The whole app: layout, rendering and interaction. |
| `graph-data.js` | Generated data (`window.QBIO_DATA`). Don't edit by hand. |
| `data/requirements.json` | The major's requirements, hand-transcribed from the catalogue, plus the planner's degree total, term limit and placeholders. |
| `data/demo-plans.json` | The demo plans, written by hand in the plan link's packed form. `update_data.py` copies them into `graph-data.js`. |
| `demo-plans-draft.md` | The demo plans as tables, with the reasoning, GE overlaps and open questions. |
| `data/catalogue-courses.json` | Catalogue text for each course (prerequisites, terms offered, descriptions), exported from the browser. |
| `scripts/catalogue_export.js` | Browser-console script that produces `data/catalogue-courses.json`. |
| `scripts/catalogue.py` | Parses catalogue prerequisite sentences into AND/OR groups. |
| `scripts/update_data.py` | Fetches offering history (and fallback prerequisites) from the Schedule of Classes, merges the catalogue export, then writes `graph-data.js`. |

## Updating for a new catalogue year

1. Open the new catalogue's QBIO program page and update `data/requirements.json`. That covers the `courses` (catalogue code, title, units), the `slots` (each "X or Y" line is one slot) and the `sections` (rules such as "choose 3"). Also update the `catalogue` and `source` fields.
2. Export the catalogue's course text. catalogue.usc.edu blocks scripts, so this runs in your own browser:
   1. Open the program page.
   2. Paste `scripts/catalogue_export.js` into the DevTools console (Cmd+Option+J). Chrome may ask you to type `allow pasting` first.
   3. It reads each course one at a time (about a minute) and downloads `catalogue-courses.json`. Save that file as `data/catalogue-courses.json`.
3. Regenerate the data:

   ```bash
   python3 scripts/update_data.py
   ```

   This only needs Python 3.9+ and its standard library. Raw API responses are cached in `.cache/`, so reruns are fast. Delete `.cache/` to force fresh data. Some departments take a minute or more per request, so the first run takes a few minutes. The script prints every prerequisite where the catalogue differs from the Schedule of Classes, plus any sentence it could only partly read; skim that list.
4. Open `index.html` in a browser to check it.

## Where the data comes from

- **Requirements:** the [USC Catalogue 2026-2027 program page](https://catalogue.usc.edu/preview_program.php?catoid=22&poid=32504). catalogue.usc.edu blocks scripted access with a bot check, so this is transcribed by hand (from a saved PDF of the page).
- **Prerequisites, corequisites, descriptions, "Terms Offered":** the catalogue's course entries, via `data/catalogue-courses.json`. The catalogue is the authority here. The Schedule of Classes left out some prerequisites, e.g. QBIO 478 and 482 both need QBIO 310, and QBIO 310 needs MATH 125.
- **GE categories:** the catalogue's course entries ("Satisfies New General Education in Category D"). Only the current GE program's letters are kept.
- **Planner:** the `planner` block in `data/requirements.json`. The 128-unit degree total and the placeholders follow the [Dornsife QBIO advising sheet](https://dornsife.usc.edu/advising/wp-content/uploads/sites/96/2023/09/Quantitative-Biology-BS.pdf) and [Dornsife's GE requirements](https://dornsife.usc.edu/ge/requirements/). Placeholders count as 4 units each until you change them.
- **Offering history, restrictions, and fallback prerequisites:** the USC Schedule of Classes JSON API at `classes.usc.edu/api`. The script scans the last 11 terms, including summers, and uses each course's most recent listing. Its prerequisites are used only for courses missing from the catalogue export.

## Map adjustments

`mapAdjustments` in `data/requirements.json` holds advice from QBIO students that changes only how the map is drawn:

- `hide.courses`: options QBIO students rarely take (MATH 127, 227 and 245). They're left off the map but still listed in the requirement's details.
- `hideWhenTaken`: once you take a course, hide the separate course it replaces. CSCI 103 and 113 hide each other, and CSCI 104 hides CSCI 114. (Options within one requirement line, like PHYS 135a vs 151, collapse automatically.)
- `typicalPrereqs`: draw a course after its usual prerequisite. CSCI 270 follows CSCI 104 rather than CSCI 114, because CSCI 113/114 is the lighter CS path. "Can take now" still uses the catalogue's full prerequisites.
- `keepTogether`: courses usually taken together sit next to each other whenever they share a column. CSCI 103 and CSCI 170 both follow CSCI 102 and lead to CSCI 104.

Turning off "Outside prerequisites" counts those courses (such as CSCI 102) as met before step 1, so a course that needs "CSCI 102 or CSCI 113" stays in step 1 instead of waiting for CSCI 113.

## AP and exam credit

The `examCredit` block in `data/requirements.json` encodes which exams waive which courses. Sources:

- [USC Registrar AP credit chart](https://arr.usc.edu/ap-exam-credit-at-usc/). Every AP score of 4 or 5 earns 4 elective units, but AP scores don't earn USC course equivalence. Departments waive prerequisites, and the major advisor applies AP credit to degree requirements. The waivers that matter here:
  - Calc AB → MATH 125
  - Calc BC 4 → MATH 125; Calc BC 5 → MATH 125 + 126
  - Chemistry → CHEM 105a
  - Biology → BISC 120 or 220, at the Biology advisor's discretion
  - Psychology → PSYC 100
  - Precalculus → MATH 108
- [Viterbi CS curriculum 2026](https://viterbiadmission.usc.edu/wp-content/uploads/2026/06/CS_Curriculum_2026.pdf) and the [Dornsife QBIO advising sheet](https://dornsife.usc.edu/advising/wp-content/uploads/sites/96/2023/09/Quantitative-Biology-BS.pdf). AP Computer Science A (4 or 5) or the CSCI 102 Challenge Exam lets you skip CSCI 102 and start with CSCI 103.

On STARS, AP credit shows as `AP` plus the College Board exam number with `COMP` (general credit), e.g. `AP68:COMP 4.0 TR AP CALCULUS BC`. It only counts for a major requirement after the advisor adds a substitution, which appears as a note like `RE - SUB AP68:COMP FOR MATH125` (RE = requirement exchange). The codes AP68, AP31, AP25, AP20 and AP85 were confirmed on a real STARS report. AP66 (Calculus AB) follows the same College Board numbering but hasn't been seen on a report yet.

AP Physics and AP Statistics earn elective and GE credit but aren't on the waiver list.

## Known gaps

- MATH 127, MATH 227, BISC 434 and QBIO 479 haven't run in any scanned term, so they have catalogue prerequisites but no offering history.
- Catalogue wording that isn't a course, such as "or math placement exam" or "departmental approval", is left off the map. The details panel quotes the full sentence instead.
- Entry-level prerequisites that most students place out of (MATH 108, CHEM 050) are treated as met.
- Progress tracking covers the 2026–2027 catalogue only. Study-abroad placeholders count as 4 units each.
- Restrictions come from the Schedule of Classes as text. Only those that mention permission, approval, consent or class standing make a course show with a dashed ring.
- The planner counts GE placeholders and the courses that carry a GE category, but doesn't check the finer GE rules, such as which categories one course can satisfy at once. It also doesn't know your class standing, so restrictions like "seniors only" aren't checked per term.
- The plan covers eight Fall and Spring terms plus any Summers. It can't add a ninth term yet.
- A term's season check uses the scanned terms (or the catalogue's "Terms Offered" for courses with no history), so a course that runs rarely may be flagged in a season it could still run.

This is an unofficial planning aid. Students should confirm their plan with a QBIO advisor and their STARS report.

## Hosting

The map is hosted with GitHub Pages from the `main` branch of [richardshizhang/QBA](https://github.com/richardshizhang/QBA). Pushing to `main` republishes it, usually within a minute or two. Any other static host works too: serve `index.html` and `graph-data.js` side by side.

## Visit counts

The page counts visits with [GoatCounter](https://www.goatcounter.com), which sets no cookies and collects no personal data. Students' ticks, credit, waivers and plans stay in their own browsers unless they share a plan link, and the data in a link isn't sent to the server or to GoatCounter. GoatCounter only sees that the page was opened (plus referrer, browser and screen size). The page's About section says this. Stats are on the GoatCounter dashboard at https://richardshizhang.goatcounter.com (sign in to see them).

GoatCounter ignores visits from `localhost` and from opening `index.html` as a local file, so local testing doesn't inflate the numbers. To point the counter at a different GoatCounter site, change the `data-goatcounter` URL in the `<script>` tag near the top of `index.html`, or delete that tag to turn counting off.
