---
title: How this site works
date: 2026-11-30
summary: Why there are no frameworks here, where the cells in the background come from, and what the tests check before every release.
tags: notes, python, wasm
---
You can put a portfolio together with a site builder in one evening. I wanted the site itself to be a project too: something you can open, take apart and understand.

## One idea for the whole site

Everything here is made of Game of Life cells. The background of the home page runs a real simulation: the cursor leaves live cells behind, a click launches a glider. Headings are set in a dot-matrix typeface, the mark in the corner is a glider, and the digits on the 404 page fall apart by the rules of the game. Only projects have colour; everything else is black and white.

## No frameworks

The site is built by a Python script that needs nothing beyond the standard library. It reads texts from Markdown and JSON, fills the templates and produces ready HTML pages in two languages. Adding a project or a post does not touch the code: you just put a file into the `content` folder.

The browser runs plain JavaScript with no libraries. The background is drawn by a WebGL shader, and the two demos are written in C and compiled to WebAssembly: the project pages run the same code as the tests.

## Security without big words

The site is static and lives on GitHub Pages. It loads nothing from other servers: no fonts, no counters, no analytics. The security policy forbids inline scripts and styles, and everything typed into the terminal or the search is shown as plain text. What GitHub Pages cannot do, such as custom HTTP headers, is listed honestly in the documentation.

## Tests before every release

Before every release GitHub Actions builds the site and runs the tests. They look for broken links, check colour contrast in both themes against WCAG, page weight, and that a string with HTML injected into it stays plain text. If any check fails, the site is not updated.

---

To look inside, type `neofetch` or `help` in the terminal on the home page.
