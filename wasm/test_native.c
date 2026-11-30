/* Проверка логики обеих программ обычным компилятором (без WebAssembly): cc -o t test_native.c && ./t
 * Исходники подключаются целиком, поэтому тест видит и статические функции. */
#include <stdio.h>
#define EXPORT(name)
#include "life.c"
#include "sort.c"

static int failures;
#define CHECK(cond, text) do { if (!(cond)) { printf("FAIL: %s\n", text); failures++; } } while (0)

int main(void) {
    /* «Жизнь»: мигалка возвращается в исходное положение через два поколения */
    life_clear();
    life_set(10, 10, 1); life_set(11, 10, 1); life_set(12, 10, 1);
    life_step();
    CHECK(life_get(11, 9) && life_get(11, 10) && life_get(11, 11) && !life_get(10, 10) && life_alive() == 3, "blinker turns vertical");
    life_step();
    CHECK(life_get(10, 10) && life_get(11, 10) && life_get(12, 10) && life_alive() == 3, "blinker returns");
    /* блок 2×2 не меняется */
    life_clear();
    life_set(0, 0, 1); life_set(1, 0, 1); life_set(0, 1, 1); life_set(1, 1, 1);
    life_step();
    CHECK(life_alive() == 4 && life_get(0, 0) && life_get(1, 1), "block is stable");
    /* планер проходит через склеенный край и остаётся планером: 5 клеток всегда */
    life_clear();
    life_set(W - 2, 0, 1); life_set(W - 1, 1, 1); life_set(W - 3, 2, 1); life_set(W - 2, 2, 1); life_set(W - 1, 2, 1);
    for (int k = 0; k < 4 * W; k++) life_step();
    CHECK(life_alive() == 5, "glider survives the wrapped edges");
    CHECK(life_generation() == (unsigned)(4 * W), "generation counter");
    life_gliders();
    CHECK(life_alive() > 0 && life_alive() % 5 == 0, "gliders pattern");
    /* ружьё: после разгона картина повторяется каждые 30 поколений, значит пожиратель справляется */
    life_gun();
    CHECK(life_alive() == 36 + 7, "gun and eater placed");
    for (int k = 0; k < 900; k++) life_step();
    int gun_alive = life_alive();
    static unsigned char snapshot[W * H];
    for (int k = 0; k < W * H; k++) snapshot[k] = life_cells()[k];
    for (int k = 0; k < 30; k++) life_step();
    int same = 1;
    for (int k = 0; k < W * H; k++) same = same && snapshot[k] == life_cells()[k];
    CHECK(same && gun_alive > 43, "gosper gun runs forever with period 30");
    life_random(42u, 30);
    CHECK(life_alive() > W * H / 5 && life_alive() < W * H * 2 / 5, "random fill is about 30 percent");

    /* сортировки: каждый алгоритм на нескольких размерах и зёрнах должен дать 1..n по порядку */
    for (int a = 0; a < ALGO_COUNT; a++) {
        for (int size = 2; size <= MAX_N; size += (size < 10 ? 1 : 17)) {
            for (unsigned seed = 1; seed <= 5; seed++) {
                sort_init(size, seed * 7919u, a);
                long guard = 0;
                while (sort_step()) if (++guard > 100000) break;
                int ok = sort_done() && guard <= 100000;
                for (int k = 0; k < sort_n(); k++) ok = ok && sort_data()[k] == k + 1;
                if (!ok) { printf("FAIL: algo %d size %d seed %u\n", a, size, seed); failures++; }
            }
        }
    }
    /* sort_restart возвращает тот же исходный массив */
    sort_init(32, 5u, BUBBLE);
    int first = sort_data()[0], last = sort_data()[31];
    while (sort_step()) {}
    unsigned bubble_cmp = sort_comparisons();
    sort_restart(QUICK);
    CHECK(sort_data()[0] == first && sort_data()[31] == last && sort_comparisons() == 0, "restart restores the array");
    while (sort_step()) {}
    CHECK(sort_comparisons() < bubble_cmp, "quicksort needs fewer comparisons than bubble sort");

    printf(failures ? "native tests: %d failed\n" : "native tests: ok\n", failures);
    return failures != 0;
}
