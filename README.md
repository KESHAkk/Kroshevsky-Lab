# Kroshevsky lab

**English** · [Русский](README.ru.md)

A personal portfolio site: projects with live C and WebAssembly demos, a lab journal and a résumé.
A static site in two languages, built with one command and published on GitHub Pages.

```
python build.py                           # build the site into dist/
python -m unittest discover -s tests      # tests
python -m http.server 8000 -d dist        # preview: http://localhost:8000
```

All you need is Python 3.11 or newer (tested on 3.11, 3.12 and 3.13). There are no third-party packages, neither in the build nor on the pages.

## What's inside

| Folder | Contents |
|---|---|
| `content/` | All the site's text: data in JSON, posts and descriptions in Markdown. Nothing here knows about the code |
| `theme.json` | Neutral colours of the light and dark themes and the pairs checked for contrast. Project colours are not here, see below |
| `sitegen/` | The generator: `md.py` (Markdown), `pages.py` (templates), `site.py` (build), `lab.py` (project colours), `png.py` (social preview image) |
| `static/` | Styles, scripts (ES modules), fonts, service worker, prebuilt `.wasm` |
| `wasm/` | C programs, their build script and a test for a regular compiler |
| `tests/` | `unittest` tests |
| `.github/workflows/` | CI: WebAssembly → site → tests → publish |
| `docs/` | Privacy checklist and security notes |

### How the build works

1. `site.py` reads `content/` and validates the data. A data error stops the build with a clear message.
2. Stylesheets are concatenated into one file, preceded by the colours from `theme.json`.
3. A hash is computed from the styles, scripts, `.wasm` and data. It becomes the folder name `assets/<hash>/`,
   so after an update the browser never takes stale files from its cache.
4. Pages are built for each language: home, projects, project page, journal, post, résumé, printable résumé.
5. The build writes `data/<lang>.json` (search index and the terminal's "files"), `sitemap.xml`, the journal RSS and `robots.txt`.
6. The list of files for offline use is inserted into `sw.js`.

All links on the site are relative, so it works the same at `user.github.io` and at `user.github.io/repo`.
There is one exception: `404.html`. GitHub Pages serves it at any address, so the site path
is written into it explicitly and taken from `site_url`.

### Page addresses

```
/                         language redirect (previous choice, browser language or default)
/ru/  /en/                home
/ru/projects/             projects, filter and search
/ru/experiments/          experiments
/ru/projects/<folder>/    project or experiment page
/ru/journal/              journal, with feed.xml (RSS) next to it
/ru/journal/<folder>/     post
/ru/resume/               résumé
/ru/resume/print/         version for printing and saving as PDF
/404.html                 error page in both languages
```

## Where to change personal data

List of all placeholders with files and line numbers:

```
python build.py --placeholders
```

There are no placeholders right now. The command is useful when a new project or post is made from a template with lines like `[PLACEHOLDER: …]`:
such lines are highlighted in yellow on the pages, so they are hard to miss.

- `content/site.json`: name, about text, contacts, `site_url`. A contact has two fields: `text` (what is shown) and `url` (where it leads).
  While `url` is empty, only the text is shown.
- `content/resume.json`: the résumé, section by section.

`site_url` is used for `canonical`, social previews, `sitemap.xml` and RSS. When publishing through GitHub Actions
it is filled in automatically from the Pages settings, so you don't have to touch it in the file.

## How to add a project

1. Create a folder `content/projects/<name>/`. Use only lowercase Latin letters, digits and hyphens: the folder name becomes the address.
2. Put `meta.json` there (copy it from a neighbouring project) and two description files: `ru.md` and `en.md`.
3. Run `python build.py`.

`meta.json` fields: `title` and `summary` in both languages, `date` (`2026-11` or `2026-11-08`), `stack`, `tags`, `order` (position in the list),
`links`, `demo` (`"life"`, `"sort"`, `"queue"`, `"chat"`, `"graph"`, `"hash"`, `"numerical"`, `"neural"`, `"memory"`, `"fractal"` or `null`), `preview` (card picture for a project without a demo, `"chat"` or `"queue"`), `hue` (project colour). Tag labels live in `content/site.json` under `tags`.

### Project colour

The whole site is black and white; only projects have colour. In `meta.json` it is a single number, `hue`: an angle on the colour wheel from 0 to 359
(roughly: 30 orange, 135 green, 285 blue, 330 magenta). The actual colour for the light and dark themes is computed by `sitegen/lab.py`:
lightness in the CIELAB space is fixed and only the hue changes. WCAG contrast depends on luminance, and at a fixed lightness the luminance
is the same, so any angle gives a colour that is readable on every background of the site. A test checks all 360 angles in both themes.
Without `hue` the project stays black and white.

## How to add a journal post

1. Create a folder `content/journal/<date>-<name>/`, for example `2026-12-01-first-post`.
2. Put `ru.md` and `en.md` there. Each file starts with a header:

```
---
title: Title
date: 2026-12-01
summary: One or two sentences for the list and RSS
tags: notes, c
---
Post text.
```

Markup: `##` headings, lists, `**bold**`, `*italic*`, `` `code` ``, fenced code blocks, links, images, `>` quotes.
Raw HTML is not supported: it is shown as text. Images must have alt text, otherwise the build stops.

## How to add an interface string

Interface labels live in `content/i18n.json`. The key sets must match across languages; the build checks this.

## WebAssembly demos

Sources are `wasm/life.c` and `wasm/sort.c`; build them with `sh wasm/build.sh`. You need `clang` with the `wasm32` target and `wasm-ld`.
Prebuilt `static/wasm/*.wasm` files are kept in the repository so the site builds without a compiler; CI rebuilds them from source on every publish.
Details and compiler setup on macOS: `wasm/README.md`.

## How to publish on GitHub Pages

1. Create a GitHub repository and push the code to it (branch `main`).
2. In the repository open Settings → Pages and choose "GitHub Actions" as the Source.
3. Push a commit to `main`. The workflow builds WebAssembly and the site, runs the tests and publishes `dist/`.
   If the tests fail, nothing is published.
4. In the same Settings → Pages, turn on "Enforce HTTPS".

Go through `docs/PRIVACY.md` before the first publish.

## Tests

What is checked: the build succeeds; both language versions have the same set of pages; there are no broken internal links or anchors;
HTML is properly nested, ids are unique and required elements are present; every page has a strict CSP and no inline scripts, styles or third-party resources;
malicious strings in the data stay plain text; colour contrast in both themes passes WCAG AA, including the project colour at any of the 360 angles; page weight stays within budget;
`sitemap.xml`, RSS, the search index and the service worker file list match the site; `.wasm` modules import nothing;
the logic of the C programs is checked with a regular compiler.

"Valid HTML" here means a structural check using the standard library. It is not a full W3C validator.

## What makes this site its own

One idea for the whole site: everything is made of cells from the Game of Life.

- The background of the first screen is a real Game of Life field with wrapped edges. The rules are computed by `static/js/gl.js` and drawn by a WebGL shader.
  The cursor leaves live cells behind, a click on an empty spot launches a glider in one of the project colours, and a terminal command sends a wave across the field.
  Without WebGL and with "reduce motion" the field stands still and its hint is hidden.
- Headings are set in the dot-matrix typeface Handjet: its letters are made of the same squares. Buttons and cards have square corners for the same reason.
- The site's mark is a glider. It steps through its phases on hover and after every terminal command.
- Above the home page sections are the terminal commands that print the same content (`$ ls projects`). Clicking one runs it.
- The pictures on project cards come alive under the cursor: Life computes generations, the bars sort themselves.
- The digits on the 404 page are made of cells and start living by the rules of the game after a second.
- Commands `neofetch` (build facts: the generator fills in the page count and site weight) and `life 8` (gliders on the home page).
- The Life demo has a Gosper glider gun with an eater; the sorting demo has a race of five algorithms on one array (five instances of one `.wasm`).
- The terminal is available on any page with `/` or Ctrl+K. The breadcrumb path matches the path in the terminal.
- The footer has a status line: build date and revision, HTML weight of this page, number of third-party requests (zero, checked by a test), offline copy status.

## Known limitations

See `docs/SECURITY.md` (what can't be done on GitHub Pages) and the rest of this list:

- Cells in the Life demo can be drawn only with a mouse or a finger. The buttons are keyboard accessible, the field itself is not.
- The service worker works only over HTTPS or on `localhost`. When files are opened from disk there is no offline mode and module scripts don't load either: you need any web server.
- Each project gets a dedicated Open Graph image with a bitmap title.
- Search is simple: it matches substrings and doesn't handle word forms.
- The home page field is computed in JavaScript, not WebAssembly: it needs a colour for every cell, while the C program stores only "alive or not". The demo on the project page runs C.
- Smooth page transitions (`@view-transition`) work only in browsers that support them; elsewhere pages simply open.
- Card pictures come alive on cursor hover or keyboard focus; on phones they stay still.
- The Geist and Handjet typefaces are distributed under the SIL Open Font License 1.1; the license texts are next to the fonts in `static/fonts/`.

## Experiments

Edit the Now page in `content/now.json`. Setting `experiment: true` lists the card only in Experiments. Search, terminal commands and page navigation respect the section while keeping the existing page URL. Each `static/js/demo-<name>.js` loads on its own project page. Terminal commands include `labs`, `random` and `now`. Search and cat load article bodies from `data/<lang>-text.json` on demand.

Run algorithm checks with `node tests/labs.mjs` (Node.js 24). Building the static site only requires Python. The JavaScript limits are 60,000 bytes uncompressed per page and 60,000 bytes compressed across all modules. The first-load budget excludes background offline caching.

The MTS demo uses fictional documents, BM25 and a topic dictionary, without an external model or lead database. Shared sort links restore the input array and settings. Life links restore the grid. Custom visitor queries stay out of shared links.
