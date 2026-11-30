Our solution to the MTS Energytool case at the Hack&Change 2026 hackathon. A team of five, one week of development.

## The task

A website visitor asks a question and the consultant answers. It may answer only from the company's knowledge base: if the answer is not there, it says so honestly instead of making something up. When details are missing, it asks a clarifying question, and in the end it helps the visitor leave a request for a sales manager.

Quality was checked automatically on a hidden set of questions, with a 20-minute limit for the whole run. The knowledge base was not allowed into the repository or the Docker image.

## My part

I was responsible for the backend:

- the consultant core: a single function of the dialogue history. The same code answers both the automated check and the chat on the website;
- a FastAPI API: sessions, messages, requests;
- storing dialogues and requests in PostgreSQL;
- running the whole project with one command via Docker Compose;
- tests and a local quality evaluation, so we would not tune the solution to the public leaderboard.

## How the consultant answers

1. It searches the knowledge base: BM25 full-text search plus vector search over embeddings, merged by rank.
2. It builds the context: reference tables with all the numbers, plus a few best-matching documents in full, so the model also sees sections such as "Not a fit for".
3. The model first breaks down the question and lists the facts, then writes the answer to the customer.
4. An answer saying "the materials don't cover this" is rechecked against the whole base.
5. Code checks the answer: every number must appear in the materials, the length must be within limits, at most one clarifying question. If the check finds a problem, a second model call fixes the answer.
6. When the customer sends a phone number, a request for the manager is assembled from the dialogue.

## What was hard

- **Time.** The automated check had 20 minutes for the whole run. If a request runs out of time or does not fit the model's context, the core switches to a shorter mode by itself.
- **Model limits.** The GigaChat plan limits concurrent requests. Instead of failing with 429 errors, requests wait in a queue.
- **Made-up numbers.** The model tends to add plausible figures, so every number in an answer is checked by code.

## Result

- One core answers both the automated check and the web chat, so the leaderboard bot and the website bot behave the same way.
- The project starts with one command; keys and passwords live only in `.env`, which never enters the repository.
