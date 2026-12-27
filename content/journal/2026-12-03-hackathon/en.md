---
title: First hackathon. When to leave a question unanswered
date: 2026-12-03
summary: What to check when a plausible answer can still be wrong.
tags: notes, backend,ai
---
At Hack&Change our team of five had one week for the MTS Energytool case. I handled the backend. One rule shaped the service. The assistant could answer only from company material.

## Where to stop

Suppose a visitor asks about a student discount. Search returns a price page. It is relevant but says nothing about discounts. A 10% discount sounds plausible and has no support.

Our model extracted facts before writing an answer. Code checked numbers as well. That check has limits. A source mentioning 10 days cannot establish a 10% discount just because the number matches.

## One core function

The site has sessions and an API. The automated evaluation has conversations and a time limit. Both used one function over dialogue history. Otherwise an improvement to the evaluation path might never reach the chat.

[Try the sample discount question](../../projects/energytool-consultant/?q=3#demo)
