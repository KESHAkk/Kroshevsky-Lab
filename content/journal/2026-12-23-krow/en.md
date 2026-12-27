---
title: Why are the same people at the back again?
date: 2026-12-23
summary: One student has a 1 in 9 chance of landing in the last third twice. In a group of 12, the chance that it happens to someone is about 86%. Why the gap?
tags: notes, algorithms
---
When we signed up for lab assessments in the group chat, the first spots went to whoever saw the message in time. The simplest fix for Krow seemed obvious. Wait for sign-up to close and shuffle the list.

Then you find yourself near the back again next week. How likely is that?

## Following one student

Suppose the same 12 students sign up for both sessions. We shuffle independently each time, without bonuses or carryovers. The last third covers four places, from 9th to 12th.

For a particular student, the chance of landing there twice is **4/12 × 4/12 = 1/9**. If you already know you were there the first time, your chance of being there again is 1/3.

## Looking at the whole group

Remember the four students at the back the first time. To avoid any repeats, all four places at the back must now go to students from the other eight.

For the first of those places, 8 of 12 students qualify. If we pick one of them, 7 of the remaining 11 qualify for the next place. Keep going until all four places are filled.

```
P(no repeats) = 8/12 × 7/11 × 6/10 × 5/9
              = 14/99 ≈ 14.1%
P(any repeat) = 1 − 14/99 ≈ 85.9%
```

In a group of twelve, seeing four entirely new faces at the back would be the surprise. Everyone still had the same odds going in.

## What this means for Krow

There’s a difference between going last and waiting through class without getting a turn. In the second case, better odds next week feel like a poor trade.

Krow keeps the original order for students who checked in but never got a turn. For those who did, the group can vote to use past results. One turn in the last third increases your weight. Two in a row give you priority.

The 86% figure applies to independent shuffles. Once the queue remembers the previous session, the second draw depends on the first.

[Try the Krow simulation to see how a bonus changes the distribution of places](../../projects/krow/)
