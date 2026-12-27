---
title: Inside a hash table
date: 2026-12-14
summary: Two keys, one bucket. How many comparisons prove that a key is missing?
tags: notes, algorithms
---
Take five buckets and use `h(x) = x mod 5`. Insert 12, 18, 21 and 17. The indices are 2, 3, 1 and 2 again. That repeated index is a collision.

## Looking for a missing key

Chaining keeps both keys in bucket 2. Appending to the chain means one comparison finds 12 and two find 17.

Now look up 22. Its remainder is also 2. Compare with 12, then 17. Only the end of the chain proves that 22 is absent. We never read 18 or 21.

## The average hides the chain

Four keys in five buckets give a load factor of 0.8. One chain already has length two. Add 27, 32 and 37, then switch to seven buckets. Compare the cost of a failed search for 22.

[Repeat the experiment in Hash Lab](../../projects/hash-lab/?k=22)
