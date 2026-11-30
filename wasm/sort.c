/* Пять сортировок, которые выполняются по одному шагу.
 *
 * Обычная сортировка работает до конца за один вызов. Чтобы показать её ход, каждый алгоритм
 * записан как конечный автомат: sort_step делает одно сравнение (и, если нужно, перестановку)
 * и возвращает управление. Состояние между вызовами лежит в статических переменных.
 */
#ifndef EXPORT   /* тест для обычного компилятора задаёт пустой EXPORT */
#define EXPORT(name) __attribute__((export_name(#name)))
#endif

enum { MAX_N = 128 };
enum { BUBBLE, INSERTION, SELECTION, SHELL, QUICK, ALGO_COUNT };

static int data[MAX_N], original[MAX_N];
static int n = 0, algo = BUBBLE, done = 1;
static int mark_a = -1, mark_b = -1;          /* какие два элемента сравнивались на последнем шаге */
static unsigned comparisons, swaps;

/* состояние автоматов */
static int i, j, min_index, gap, swapped;
static int stack[2 * MAX_N], top;             /* границы подмассивов быстрой сортировки */
static int lo, hi, store, partitioning;

static unsigned sort_rng_state = 2463534242u;
static unsigned sort_rng(void) {
    sort_rng_state ^= sort_rng_state << 13;
    sort_rng_state ^= sort_rng_state >> 17;
    sort_rng_state ^= sort_rng_state << 5;
    return sort_rng_state;
}

static void swap(int a, int b) {
    if (a == b) return;
    int t = data[a];
    data[a] = data[b];
    data[b] = t;
    swaps++;
}

/* сравнение с подсчётом: «элемент a больше элемента b» */
static int greater(int a, int b) {
    comparisons++;
    mark_a = a;
    mark_b = b;
    return data[a] > data[b];
}

static void start(void) {
    comparisons = swaps = 0;
    mark_a = mark_b = -1;
    done = n < 2;
    i = j = 0;
    swapped = 0;
    switch (algo) {
    case INSERTION: i = j = 1; break;
    case SELECTION: min_index = 0; j = 1; break;
    case SHELL: gap = n / 2; i = j = gap; break;
    case QUICK: top = 0; stack[top++] = 0; stack[top++] = n - 1; partitioning = 0; break;
    default: break;
    }
}

EXPORT(sort_data) int *sort_data(void) { return data; }
EXPORT(sort_n) int sort_n(void) { return n; }
EXPORT(sort_done) int sort_done(void) { return done; }
EXPORT(sort_mark_a) int sort_mark_a(void) { return mark_a; }
EXPORT(sort_mark_b) int sort_mark_b(void) { return mark_b; }
EXPORT(sort_comparisons) unsigned sort_comparisons(void) { return comparisons; }
EXPORT(sort_swaps) unsigned sort_swaps(void) { return swaps; }

/* Новый массив: числа 1..count в случайном порядке (тасование Фишера — Йетса). */
EXPORT(sort_init) void sort_init(int count, unsigned seed, int algorithm) {
    n = count < 2 ? 2 : (count > MAX_N ? MAX_N : count);
    algo = (algorithm >= 0 && algorithm < ALGO_COUNT) ? algorithm : BUBBLE;
    sort_rng_state = seed ? seed : 1u;
    for (int k = 0; k < n; k++) original[k] = k + 1;
    for (int k = n - 1; k > 0; k--) {
        int r = (int)(sort_rng() % (unsigned)(k + 1));
        int t = original[k];
        original[k] = original[r];
        original[r] = t;
    }
    for (int k = 0; k < n; k++) data[k] = original[k];
    start();
}

/* Тот же массив, другой алгоритм: так их можно сравнивать честно. */
EXPORT(sort_restart) void sort_restart(int algorithm) {
    algo = (algorithm >= 0 && algorithm < ALGO_COUNT) ? algorithm : BUBBLE;
    for (int k = 0; k < n; k++) data[k] = original[k];
    start();
}

static void step_bubble(void) {
    if (greater(j, j + 1)) { swap(j, j + 1); swapped = 1; }
    j++;
    if (j >= n - 1 - i) {                    /* проход закончен */
        if (!swapped) { done = 1; return; }
        i++; j = 0; swapped = 0;
        if (i >= n - 1) done = 1;
    }
}

static void step_insertion(void) {
    if (j > 0 && greater(j - 1, j)) { swap(j - 1, j); j--; return; }
    i++; j = i;                              /* элемент встал на место, берём следующий */
    if (i >= n) done = 1;
}

static void step_selection(void) {
    if (j < n) {
        if (greater(min_index, j)) min_index = j;
        j++;
        return;
    }
    swap(i, min_index);                      /* минимум найден, ставим его в начало */
    i++; min_index = i; j = i + 1;
    if (i >= n - 1) done = 1;
}

static void step_shell(void) {
    if (j >= gap && greater(j - gap, j)) { swap(j - gap, j); j -= gap; return; }
    i++; j = i;
    if (i >= n) {                            /* шаг пройден, уменьшаем его вдвое */
        gap /= 2; i = j = gap;
        if (gap == 0) done = 1;
    }
}

static void step_quick(void) {
    if (!partitioning) {                     /* берём из стека следующий подмассив */
        if (top == 0) { done = 1; return; }
        hi = stack[--top]; lo = stack[--top];
        store = lo; j = lo; partitioning = 1;
    }
    if (j < hi) {                            /* опорный элемент стоит в конце подмассива */
        if (greater(hi, j)) { swap(store, j); store++; }
        j++;
        return;
    }
    swap(store, hi);
    partitioning = 0;
    if (store - 1 > lo) { stack[top++] = lo; stack[top++] = store - 1; }
    if (hi > store + 1) { stack[top++] = store + 1; stack[top++] = hi; }
    if (top == 0) done = 1;
}

/* Один шаг. Возвращает 1, пока сортировка идёт, и 0, когда массив отсортирован. */
EXPORT(sort_step) int sort_step(void) {
    if (done) { mark_a = mark_b = -1; return 0; }
    switch (algo) {
    case BUBBLE: step_bubble(); break;
    case INSERTION: step_insertion(); break;
    case SELECTION: step_selection(); break;
    case SHELL: step_shell(); break;
    default: step_quick(); break;
    }
    if (done) mark_a = mark_b = -1;
    return !done;
}
