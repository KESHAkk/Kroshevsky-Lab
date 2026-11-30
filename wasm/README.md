# C programs and their WebAssembly build

**English** · [Русский](README.ru.md)

- `life.c` — the Game of Life on a 96×60 field with wrapped edges.
- `sort.c` — five sorting algorithms written as state machines: one call to `sort_step` makes one step.
- `test_native.c` — checks the logic with a regular compiler.
- `build.sh` — builds into `static/wasm/`.

The programs don't use the standard library and import nothing from the browser. Only the functions
marked `EXPORT` and the module's memory are visible from outside. Drawing and buttons are handled by JavaScript (`static/js/demo-*.js`).

## Build

```
sh wasm/build.sh
```

You need `clang` with the `wasm32` target and the `wasm-ld` linker.

**Linux (Debian, Ubuntu):** `sudo apt install clang lld`

**macOS:** the Xcode compiler (Apple clang) doesn't support the `wasm32` target. Install LLVM with Homebrew:

```
brew install llvm lld
CC="$(brew --prefix llvm)/bin/clang" PATH="$(brew --prefix lld)/bin:$PATH" sh wasm/build.sh
```

The macOS commands are written from the Homebrew documentation and haven't been tested on a Mac: the site was built on Linux.
If they don't work, that's fine: prebuilt `.wasm` files are in the repository, and GitHub Actions rebuilds them by itself.

## Checking without WebAssembly

```
cc -std=c11 -Wall -Wextra -o /tmp/lab-test wasm/test_native.c && /tmp/lab-test
```

The test checks the blinker, block, glider and Gosper glider gun in Life, and that every sort orders arrays of different sizes.
`tests/test_site.py` runs it too when a C compiler is available.

## How to add your own demo

1. Write `wasm/<name>.c` and mark the exported functions with `EXPORT(name)`.
2. Add the name to the loop in `build.sh`.
3. Write `static/js/demo-<name>.js` with a `mount(box)` function, following the existing ones.
4. Add a markup block to `demo_block` in `sitegen/pages.py` and allow the name in the `demo` field check in `sitegen/site.py`.
5. Set `"demo": "<name>"` in the project's `meta.json`.
