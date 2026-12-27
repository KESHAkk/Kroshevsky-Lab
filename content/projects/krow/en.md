## Why does a ×2 bonus give A only a 28.6% chance?

```figure
probability
```

There are six students. Five have one ticket each and A has two. That makes seven tickets, so A takes first place with probability **2/7 ≈ 28.6%**. Without the bonus it would be 1/6 ≈ 16.7%. Doubling A’s tickets also increases the total.

Once a student gets a place, all their tickets leave the draw. If B goes first, A now holds two of the six remaining tickets. If A goes first, the other five have equal chances of going second.

## How Krow computes the order

Each student gets a random waiting time. The shortest time goes first. For each student Krow draws an independent uniform number `u` in [0, 1) and uses a weight `w` from 1 to 3.

```figure
waiting
```

```js
const time = -Math.log(1 - u) / w
```

For the same value of `u`, a ×2 bonus halves the time. Everyone gets a different draw, so even a student with a bonus can finish last. Computing one time per student and sorting in ascending order takes **O(n log n)**.

## Who goes before the draw?

The demo covers only the remaining places. Students who signed up on time, checked in and never got a turn go first, in their original order.

The group votes on what happens next. In random mode everyone left has equal chances. In history mode students who took their turns in the last third twice in a row get priority. The rest enter the weighted draw. Each course has its own history.

## Results from 1,000 semesters

In a class of 23, seven students occupy the last third. With independent draws, the chance of repeating that placement is 7/23 ≈ 30.43%. The simulation returned **30.29%** for random draws and **15.42%** with history. The spread of mean positions fell from 1.64 to 0.97 places.

[Repeat the 23-student run](?group=2&trials=2&run=2026#comparison). Each semester starts with empty history and lasts 16 sessions. A last-third turn adds one to the weight up to 3. A middle turn keeps the weight but breaks the streak. A first-third turn or priority use resets history.

Both measures improved in this model. When only part of the group gets a turn, carryovers matter. This experiment does not cover that case.

## Krow milestones

- **Prototype** · Schedule and sign-up with local sample data.
- **Bot** · A shared queue, notifications and persistent SQLite storage.
- **1.0 Beta** · Mini App, voting, per-course history and corrections to session results.

[From the journal — why a fair draw can put the same people near the back twice](../../journal/2026-12-23-krow/)
