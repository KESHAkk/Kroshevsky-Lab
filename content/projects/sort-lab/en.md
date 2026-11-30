A demonstration project. The code is real and it runs; replace this description with your own.

## How it works

An ordinary sort finishes in a single call, so there is nothing to show in between. Here every algorithm is rewritten as a state machine: `sort_step` performs one comparison or one swap and returns. The state between calls lives in a few static variables.

The C program itself counts comparisons and swaps; JavaScript only reads the counters and draws the bars.

## Algorithms

- Bubble sort: neighbours swap while there is anything left to swap.
- Insertion sort: each element moves left to its place.
- Selection sort: every pass looks for the minimum.
- Shell sort: insertion sort with a shrinking gap.
- Quicksort: no recursion, sub-array bounds live on an explicit stack.

## Things to try

Run bubble sort and quicksort on the same array and compare the number of comparisons.
