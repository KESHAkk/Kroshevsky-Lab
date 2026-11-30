/* Игра «Жизнь» (правило B3/S23) на поле со склеенными краями.
 *
 * Программа собирается в WebAssembly без стандартной библиотеки: нет malloc, нет printf,
 * нет импортов. Всё состояние лежит в статических массивах, JavaScript читает их по указателю.
 */
#ifndef EXPORT   /* тест для обычного компилятора задаёт пустой EXPORT */
#define EXPORT(name) __attribute__((export_name(#name)))
#endif

enum { W = 96, H = 60 };

static unsigned char grid_a[W * H], grid_b[W * H];
static unsigned char *cur = grid_a, *next = grid_b;   /* текущее и следующее поколение */
static unsigned generation;
static int alive;

/* xorshift32: маленький генератор случайных чисел, чтобы не зависеть от libc */
static unsigned life_rng_state = 2463534242u;
static unsigned life_rng(void) {
    life_rng_state ^= life_rng_state << 13;
    life_rng_state ^= life_rng_state >> 17;
    life_rng_state ^= life_rng_state << 5;
    return life_rng_state;
}

static int count_alive(void) {
    int n = 0;
    for (int i = 0; i < W * H; i++) n += cur[i];
    return n;
}

EXPORT(life_width) int life_width(void) { return W; }
EXPORT(life_height) int life_height(void) { return H; }
EXPORT(life_cells) unsigned char *life_cells(void) { return cur; }
EXPORT(life_generation) unsigned life_generation(void) { return generation; }
EXPORT(life_alive) int life_alive(void) { return alive; }

EXPORT(life_clear) void life_clear(void) {
    for (int i = 0; i < W * H; i++) cur[i] = 0;
    generation = 0;
    alive = 0;
}

/* Заполняет поле случайно: каждая клетка жива с вероятностью percent из 100. */
EXPORT(life_random) void life_random(unsigned seed, int percent) {
    life_rng_state = seed ? seed : 1u;
    for (int i = 0; i < W * H; i++) cur[i] = (life_rng() % 100u) < (unsigned)percent;
    generation = 0;
    alive = count_alive();
}

EXPORT(life_set) void life_set(int x, int y, int value) {
    if (x < 0 || y < 0 || x >= W || y >= H) return;
    cur[y * W + x] = value ? 1 : 0;
    alive = count_alive();
}

EXPORT(life_get) int life_get(int x, int y) {
    if (x < 0 || y < 0 || x >= W || y >= H) return 0;
    return cur[y * W + x];
}

/* Расставляет планеры рядами: видно, как они проходят через склеенные края. */
EXPORT(life_gliders) void life_gliders(void) {
    static const signed char shape[5][2] = {{1, 0}, {2, 1}, {0, 2}, {1, 2}, {2, 2}};
    life_clear();
    for (int gy = 2; gy + 3 < H; gy += 10)
        for (int gx = 2; gx + 3 < W; gx += 12)
            for (int k = 0; k < 5; k++) cur[(gy + shape[k][1]) * W + gx + shape[k][0]] = 1;
    alive = count_alive();
}

/* Ставит фигуру, заданную строками: 'O' — живая клетка. */
static void place(const char *const *rows, int count, int left, int top) {
    for (int y = 0; y < count; y++)
        for (int x = 0; rows[y][x]; x++)
            if (rows[y][x] == 'O') cur[(top + y) * W + left + x] = 1;
}

/* Ружьё Госпера: каждые 30 поколений выпускает планер. Края поля склеены, поэтому без защиты
 * планеры обошли бы поле и разбили ружьё. В конце их пути стоит «пожиратель»: он съедает
 * каждый планер и остаётся целым, так что ружьё работает сколько угодно долго. */
EXPORT(life_gun) void life_gun(void) {
    static const char *const gun[9] = {
        "........................O...........",
        "......................O.O...........",
        "............OO......OO............OO",
        "...........O...O....OO............OO",
        "OO........O.....O...OO..............",
        "OO........O...O.OO....O.O...........",
        "..........O.....O.......O...........",
        "...........O...O....................",
        "............OO......................",
    };
    static const char *const eater[4] = {"OO..", "O.O.", "..O.", "..OO"};
    life_clear();
    place(gun, 9, 4, 4);
    place(eater, 4, 68, 54);
    alive = count_alive();
}

/* Одно поколение. Возвращает число живых клеток. */
EXPORT(life_step) int life_step(void) {
    int total = 0;
    for (int y = 0; y < H; y++) {
        int up = (y + H - 1) % H, down = (y + 1) % H;
        for (int x = 0; x < W; x++) {
            int left = (x + W - 1) % W, right = (x + 1) % W;
            int n = cur[up * W + left] + cur[up * W + x] + cur[up * W + right]
                  + cur[y * W + left] + cur[y * W + right]
                  + cur[down * W + left] + cur[down * W + x] + cur[down * W + right];
            int live = (n == 3) || (cur[y * W + x] && n == 2);
            next[y * W + x] = (unsigned char)live;
            total += live;
        }
    }
    unsigned char *swap = cur;
    cur = next;
    next = swap;
    generation++;
    alive = total;
    return total;
}
