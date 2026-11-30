# Программы на C и их сборка в WebAssembly

[English](README.md) · **Русский**

- `life.c` — игра «Жизнь» на поле 96×60 со склеенными краями.
- `sort.c` — пять сортировок, записанных как конечные автоматы: один вызов `sort_step` делает один шаг.
- `test_native.c` — проверка логики обычным компилятором.
- `build.sh` — сборка в `static/wasm/`.

Программы не используют стандартную библиотеку и ничего не импортируют из браузера. Наружу видны только функции,
помеченные `EXPORT`, и память модуля. Рисует и обрабатывает кнопки JavaScript (`static/js/demo-*.js`).

## Сборка

```
sh wasm/build.sh
```

Нужны `clang` с поддержкой цели `wasm32` и компоновщик `wasm-ld`.

**Linux (Debian, Ubuntu):** `sudo apt install clang lld`

**macOS:** компилятор из Xcode (Apple clang) цель `wasm32` не поддерживает. Поставьте LLVM через Homebrew:

```
brew install llvm lld
CC="$(brew --prefix llvm)/bin/clang" PATH="$(brew --prefix lld)/bin:$PATH" sh wasm/build.sh
```

Команды для macOS записаны по документации Homebrew и на Mac не проверялись: сайт собирался на Linux.
Если не получится, ничего страшного: готовые `.wasm` лежат в репозитории, а GitHub Actions пересобирает их сам.

## Проверка без WebAssembly

```
cc -std=c11 -Wall -Wextra -o /tmp/lab-test wasm/test_native.c && /tmp/lab-test
```

Тест проверяет мигалку, блок, планер и ружьё Госпера в «Жизни» и то, что каждая сортировка упорядочивает массивы разных размеров.
Его же запускает `tests/test_site.py`, если в системе есть компилятор C.

## Как добавить своё демо

1. Напишите `wasm/<имя>.c`, экспортируемые функции пометьте `EXPORT(имя)`.
2. Добавьте имя в цикл в `build.sh`.
3. Напишите `static/js/demo-<имя>.js` с функцией `mount(box)` по образцу существующих.
4. Добавьте блок разметки в `demo_block` в `sitegen/pages.py` и разрешите имя в проверке поля `demo` в `sitegen/site.py`.
5. Укажите `"demo": "<имя>"` в `meta.json` проекта.
