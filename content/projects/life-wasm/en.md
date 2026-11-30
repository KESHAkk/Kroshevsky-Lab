A demonstration project. The code is real and it runs; replace this description with your own.

## How it works

The field lives in two byte arrays: the current generation and the next one. `life_step` counts the neighbours of every cell and writes the result into the second array, then the arrays swap. The edges wrap around, so a glider that leaves on the right comes back on the left.

The C program knows nothing about the browser: no `malloc`, no standard library. JavaScript receives a pointer to the array and draws it on a `canvas`.

## The rule

- A dead cell becomes alive with exactly three live neighbours.
- A live cell survives with two or three neighbours.
- In every other case the cell dies.

```c
int alive = cells[i];
int n = neighbours(x, y);
next[i] = (n == 3) || (alive && n == 2);
```

## Things to try

1. Press “Pause” and draw a shape with the mouse or a finger.
2. Advance one generation at a time with “Step”.
3. Press “Gliders” and watch them cross the wrapped edges.
