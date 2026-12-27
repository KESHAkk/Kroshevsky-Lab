---
title: Running C in a browser
date: 2026-12-08
summary: Follow a cell from a C array to a pixel on the page.
tags: notes, c,wasm
---
The Life grid here contains 96 × 60 cells. Reading each cell through a separate function would take 5,760 calls per frame.

## One pointer for the whole grid

Clang targets wasm32 and produces a WebAssembly module. One exported function steps the simulation. Another returns the offset of the current grid in module memory.

```js
life.life_step()
const cells = new Uint8Array(
  life.memory.buffer, life.life_cells(), 96 * 60
)
```

This is a view of the bytes without copying. Read a cell at `cells[y * 96 + x]` and paint it on the canvas if alive.

## Why read the address again?

The next generation is computed in a second array so new cells do not affect their neighbours too early. After a step the arrays swap roles. The old address remains valid but points at the previous generation.

[Pause Life and step once](../../projects/life-wasm/)
