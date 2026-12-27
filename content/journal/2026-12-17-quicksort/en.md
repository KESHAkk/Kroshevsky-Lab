---
title: When quicksort slows down
date: 2026-12-17
summary: How pivot choice turns seven levels of partitioning into a long chain.
tags: notes, c,algorithms
---
Start with 128 distinct numbers. If partitions are balanced, the larger side shrinks from 128 to 64, 32, 16, 8, 4, 2 and 1. Each level scans at most the original number of elements in total.

## When the pivot is always the minimum

One side is empty. The other contains almost the whole array. For a partition scheme comparing each remaining element once to the pivot, the comparison count is

```
127 + 126 + … + 1 = 128 × 127 / 2 = 8128
```

Choosing the first element of sorted input produces this case. Another pivot rule can do well on the very same input.

## What to compare

Start the race on identical arrays. Compare swaps and comparisons separately. Animation speed is configurable, so timing the animation also measures rendering.

[Compare five algorithms](../../projects/sort-lab/?size=128&race=1&seed=42)
