# Security: what is done and what GitHub Pages can't do

**English** · [Русский](SECURITY.ru.md)

The site is static: no server, no database, no login and no user data. So the main risks are different:
third-party code on the page, markup coming from content, and things leaking into the repository.

## What is done

| Measure | Where | Checked by |
|---|---|---|
| No third-party scripts, fonts, CDNs or analytics | the whole site | test `test_no_third_party_resources` |
| Content-Security-Policy in `<meta>` on every page: `default-src 'none'`, own scripts and styles only, no `unsafe-inline` or `unsafe-eval` | `sitegen/pages.py`, function `csp` | `test_csp_meta_on_every_page` |
| `'wasm-unsafe-eval'` only on the two demo pages | same place | same test |
| No inline scripts, styles, `style` attributes or `on…` handlers | templates | `test_no_inline_scripts_styles_or_handlers` |
| All text from the data is escaped at build time; Markdown doesn't let raw HTML through; link addresses are checked against a list of schemes | `sitegen/md.py`, `sitegen/pages.py` | `TestEscaping`, `TestMarkdown` |
| Scripts output text through `textContent`; `innerHTML`, `eval` and `document.write` are not used | `static/js/` | `test_scripts_avoid_dangerous_apis` |
| WebAssembly modules import nothing: the C code has no access to the page or the network | `wasm/` | `test_wasm_modules_have_no_imports` |
| No forms that submit data; `form-action 'none'` | templates, CSP | CSP tests |
| External links have `rel="noopener noreferrer"`; `<meta name="referrer" content="same-origin">` | templates | `test_no_third_party_resources` |
| CI jobs have minimal permissions; publishing only from `main` and only after the tests | `.github/workflows/deploy.yml` | — |

## What this doesn't give you

- CSP in `<meta>` is weaker than CSP in a header. The `frame-ancestors`, `report-uri`, `report-to` and `sandbox` directives don't work in `<meta>`.
  This means the site can be embedded in someone else's page in a frame, and nobody is notified about policy violations.
- The checks catch mistakes in templates and data. They don't protect against someone who has write access to the repository
  or to the GitHub account: such a person can publish anything.
- The service worker caches the site in the visitor's browser. If a mistake gets published, some people keep it until their next online visit.

## What is impossible on GitHub Pages

GitHub Pages doesn't let you set your own HTTP headers or server rules. So you can't have:

| Missing | What it's usually for | What exists instead |
|---|---|---|
| `Content-Security-Policy` header, `frame-ancestors`, violation reports | full CSP, forbidding framing | CSP in `<meta>` (without these directives) |
| `X-Frame-Options` | clickjacking protection | the site has no actions that a tricked click could trigger; there is no full protection |
| `Strict-Transport-Security` with custom parameters, preload | forced HTTPS | the "Enforce HTTPS" setting; for `*.github.io` GitHub sets HSTS itself |
| `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, `Cross-Origin-*` | no MIME sniffing, disabling camera and geolocation, isolation | `<meta name="referrer">`; the rest can't be replaced |
| Custom `Cache-Control` | long caching for files with a hash in the name | the service worker and the `assets/<hash>/` folder |
| Redirects and server rules | moving pages, a canonical domain | `<meta http-equiv="refresh">` and `404.html` |
| Private sections, password login | drafts, personal pages | everything in a Pages repository is public; the site must not contain private content |
| Your own access logs | incident analysis | none |

## Alternatives if this is not enough

- **Cloudflare in front of GitHub Pages** (custom domain, free plan): headers are added with Transform Rules.
- **Cloudflare Pages or Netlify** instead of GitHub Pages: headers are set with a `_headers` file in the site root. The build is the same, `python build.py`, and the `dist/` folder is published.
- **Your own server** with nginx or Caddy: full control and full responsibility for updates.

An example `_headers` for Cloudflare Pages or Netlify, in case you move:

```
/*
  Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self'; worker-src 'self'; base-uri 'self'; form-action 'none'; frame-ancestors 'none'
  X-Content-Type-Options: nosniff
  Referrer-Policy: same-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=()
  Strict-Transport-Security: max-age=31536000
/ru/projects/life-wasm/*
  Content-Security-Policy: default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self'; worker-src 'self'; base-uri 'self'; form-action 'none'; frame-ancestors 'none'
```

This example has not been tested on a live host: check the syntax against the documentation of the platform you choose.

## What to set up on GitHub

- Turn on two-factor authentication for the account: it is the site's main protection.
- Protect the `main` branch in the repository (no force push) if you work with other people.
- In Settings → Actions → General keep `GITHUB_TOKEN` read-only (the workflow requests what it needs itself).
- Pin actions to a commit hash instead of a tag if you need protection against a replaced tag. The workflow currently uses the `v4` and `v5` tags.
