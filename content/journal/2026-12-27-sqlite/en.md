---
title: Why SQLite was enough for Krow
date: 2026-12-27
summary: What a queue needs to remember after a restart and where a single-file database gets tricky.
tags: notes, backend,javascript
---
Imagine a server restart five minutes before class ends. Who already had a turn? Who should carry over? An in-memory list is gone.

## What belongs together

One instructor takes one student at a time. Completing a turn changes the student’s status and who comes next. Save only half of that change and the same student might get called twice.

Local Krow stores the group state as JSON in SQLite. One transaction saves a consistent schedule, entries, history and pending notifications. Telegram delivery happens separately. A successful write does not mean the phone received the message.

## The trade-off

A single-course lookup still needs the group state. Independent processes could read the same version and overwrite each other’s updates. The local setup uses one process. For multiple groups I would first split state by group and check the version on each write.

[Explore Krow’s architecture](../../projects/krow/#arch)
