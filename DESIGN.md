# Design system

The rules for this site, so that every change lands in the same place. It describes the pages in `site/`.

The tables below are not just notes: `python3 scripts/check_design.py` reads them and fails if the site has drifted. Run it before every push. To change a rule, change it here first, then in `site/style.css`.

## In short

1. **Quiet and academic.** One idea per page, lots of space, nothing flashy. If something can be left out, leave it out.
2. **The title leads.** Everything under a title is one clear step smaller. Two sizes that look almost the same are a mistake.
3. **Physical, but calm.** Tiles look like real cut paper and lift a little under the pointer. They never open, fold, or lead anywhere else.
4. **Two complete versions.** Light is morning, dark is night. The colors and the scenes are made for each one. The tiles and the hand are the same picture in both, turned down a little at night.
5. **His own places.** Every page ends in a photo Bibek took in Nepal, used once and never repeated.

## Color

Use the names, never a new color.

| Token | Light | Dark | Used for |
|---|---|---|---|
| `--bg` | `#ffffff` | `#1e1f21` | The page |
| `--ink` | `#18212b` | `#e2e3e5` | Titles, the current menu item, his name in author lists |
| `--text` | `#3a444f` | `#c6c8cb` | Sentences |
| `--muted` | `#66707b` | `#999ca1` | Labels, venues, dates, the rest of the menu |
| `--line` | `#dfe4ea` | `#37393d` | Thin lines, post boxes |
| `--name` | `#1b6aa5` | `#c82c26` | His name in the header, nothing else |
| `--link` | `#1b6aa5` | `#a4bdd2` | Links and icons |

- **Red** is a true red (hue 28), slightly softened, with no pink and no orange in it. In dark mode it appears once, on the name.
- **Links** have the same thin, faint underline in both modes, and it turns solid under the pointer. They are blue in both. Dark mode uses a quiet, grayer version of the same blue, so links are easy to spot without pulling the eye. The menu, titles, and icons have no underline.
- **Dark mode** has no pure white and no pure black.
- **Light is the default** for everyone, whatever their device is set to. Someone who switches to dark stays in dark on their next visit.

## Type

One family: **Lora**. No second font anywhere.

| Size | Token | Computer | Phone | Used for |
|---|---|---|---|---|
| Page title | `--page` | 2.5rem | 2rem | One per page |
| Title | `--title` | 1.3125rem | 1.1875rem | Papers, projects, posts, his name in the header |
| Body | `--body` | 1.0625rem | 1.0625rem | Sentences, rows in a list, the menu (Detail on phones, down to 12 px on the narrowest) |
| Detail | `--detail` | 0.9375rem | 0.9375rem | Everything under a title: authors, descriptions, venues, links, dates, labels |

These four are the only sizes. On computers the whole page is set at 90%, so they come out at 36, 19, 15 and 13.5 px. That 90% is the one dial to turn if everything feels too big or too small.

- **Weights:** 600 for titles, 500 for his name in author lists, group labels and rows, regular for the rest. Regular is slightly heavier in dark mode (440), because light letters on dark look thin.
- **Line height:** 1.7 for sentences, 1.6 for details, 1.35 for titles.

## Layout

- The menu stays in view while scrolling, on a solid background so nothing shows through it. On phones the light and dark switch sits beside the name and the four links sit in a row below, always visible, so every page is one tap away. Once that first row has scrolled away, the initials BP (in the name's color), the links on the right, and the switch share one row. No menu button. At the very top of the page the phone header is not sticky, because iPhone browsers draw their own layers over one that is.
- On wide screens, group labels (a year, "Lectures") sit in a narrow column on the left. Below 56rem everything becomes one centered column.
- Pages with papers or projects put the tile on the right of the text, on phones too.

**One left edge.** Titles, text, bullets' text, and contact labels each start exactly on their line, to within 2 px measured on the ink itself. Each contact logo is centered over its own label, and all six stay on one row, on phones too, where their labels shrink to between 11.5 and 13 px to fit. Big page titles are pulled left a touch, because large letters carry more space on their side.

**Lines.** One thin line under each page title, below its intro sentence if it has one. On Publications, a short line under each year. No other lines.

**Lists.** Lectures go in rows close together: the year first, then its title right beside it. The year and title are one plain link, only as wide as its text. Under the pointer just the year's underline turns solid, like any other link: no box, no highlight. One link per file, even if it was used in two years ("2023, 2022"). Courses are listed under the university they belong to. Bullets are round, never dashes, with more space between bullets than between the lines inside one.

**Blog posts** sit in a rounded box, and the whole box is the link.

## Icons

- Contact icons: thin line drawings on a 24 × 24 grid, 1.4 stroke, round ends, no fill, with a small label underneath. All six stay: Email, LinkedIn, Scholar, GitHub, Twitter (with the X logo), Substack.
- Light and dark switch: the original moon and sun, sized to look as big as the menu's capitals and centered on them: the moon 0.86em, the sun 0.96em, the capitals 0.7em. Outlines look smaller than letters, so an exact match looks too small, and matching the full letter height, tails included, looks too big.
- No icons anywhere else.

## Paper tiles

One square tile for each paper and project, made by `tiles/make.py`.

- **What to draw:** the essence of the work in a few symbols taken from it, so that someone who read the paper nods and someone who didn't gets the idea. VibRun is a runner on a treadmill, the vibrations, and the pressure under each foot. A controller for a whole street shows the whole street. Not one abstract shape, not a count to fill, and never a pasted photo, screenshot, or chart.
- **Same meaning everywhere:** people are red dots, ordinary cars are white or blue, robot cars are red.
- **How it looks:** flat shapes pressed into white textured paper, slightly raised, with soft shadows from the top left.
- **Inks:** navy, two blues, gray, and white, plus red for the one thing that matters most.
- **In dark mode:** the very same picture, turned down to 82% (`--dim`), so its paper is about as bright as the text. Never a separate dark drawing: on charcoal the paper loses its texture and the colors turn muddy.
- **Size:** one 450 × 450 px file, shown at 9.375rem (6.25rem on phones).

The **waving hand** on the homepage is the standard 👋 emoji, beside the photo and 1.7 times the size of the page title, turned down like the tiles in dark mode. It is a small touch, never the highlight, and never a drawing of our own.

## Scenes

Every page ends in its own place, made by `mountains/scenes.py`. No photo is used twice, not even between light and dark.

| Page | Place | Morning | Night |
|---|---|---|---|
| `home` | Nilgiri and the Annapurnas, near Baglung | His photo | Moonlight and stars |
| `publications` | The wall above Annapurna Base Camp | His photo | Moonlight and stars |
| `projects` | Bhujung village | His photo | Lights on in the houses |
| `teaching` | Machapuchare, near Pokhara | His photo | A 3D model from the same spot |
| `blog` | Cliffs on the trail | His photo | Moonlight and stars |

- The sky dissolves into the page. There is never a visible edge.
- Morning is soft and clear, with no orange cast. Night is charcoal, with small natural stars.
- The two versions line up exactly, so they can fade into each other.

## Motion

Five things move, all quietly:

- **Going to another page** is a 0.18 second fade. The menu, the title line, and the page width never shift, so nothing jumps.
- **Light and dark** switch with a slow 1.2 second fade, like the sun coming up.
- **Scrolling** brings each paper, project, post, or list in once: a 0.7 second fade with a 1.75rem rise, starting just inside the bottom of the screen, the tile 0.12 seconds behind its text. Whatever is on screen when the page opens never waits, and nothing repeats when scrolling back.
- **The phone menu** slides to the right over a quarter of a second as BP and the switch fade in beside it.
- **Tiles** under the pointer lift 2 px, lean up to 5 degrees toward it, and get slightly lighter or darker, like a card picked up under a lamp. No shine, no glow, no bounce. They settle flat again when the pointer leaves.

On phones tiles stay still. For people who ask for less motion, the page and theme changes are instant and tiles stay flat.

## Words

- Plain and short. Say what something is, not how great it is.
- Lists of three or more take the Oxford comma: Mac, Windows, and Linux.
- Titles and author names match the published paper exactly. A first and last name never split across lines (`&nbsp;`), and neither does a hyphenated word (`class="whole"`).
- Products go by their names, never their web addresses: AlphaTransit and Cowrite, each linked to its site.
- Point to Substack without selling: "I write on Substack." Never "Subscribe".
- Sentences carry their own logic. Never use a colon to join two ideas in place of words like "by" or "because". A colon only introduces a list.
- Say it directly. The research does something; it never "aims to", "seeks to", or "tries to".
- His current projects are bullets under the first paragraph, one sentence each, linked when they have a site.
- The bio says what he works on now, in claims anyone can check. It never states a role or title ("I lead") unless he has approved that exact wording. It names the Integrated Smart Work Zone project and links to it, and keeps the cyberattack work general. Reinforcement learning belongs to the Ph.D. paragraph.

## Adding something

- **A paper:** copy an entry in `site/posts/publications/index.html` into its year, draw its tile, and add the picture.
- **A project:** the same, in `site/projects/index.html`.
- **A lecture:** add a row in `site/teaching/index.html`.
- **A blog post:** publish it on Substack, then run `python3 scripts/update_posts.py`.
- **A PDF:** host it only if it isn't on arXiv or a publisher's site. Papers link there instead. To host one, put the file in `site/pdfs/` (`projects`, `slides`, or `reports`) and link to it directly, for example `/pdfs/projects/Report.pdf`. It opens in a new tab in the visitor's own PDF viewer. No wrapper page.
- **A page:** needs a new photo of its own.

Then run `python3 scripts/check_design.py`.

## Tried and dropped

A search box on Publications. Tiles that fold, open, or tilt far with a bright shine. Photos and screenshots as tiles. Overpass and Libre Franklin. Pinkish, salmon, and orange reds. Lines on every section. Separate dark versions of the tiles. A phone menu behind a three-line button. Hands drawn for the site: with a skin tone and a suit sleeve, in cut paper, in 3D, and flat.
