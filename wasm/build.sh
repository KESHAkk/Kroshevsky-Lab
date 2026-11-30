#!/bin/sh
# Сборка программ на C в WebAssembly: sh wasm/build.sh
# Нужен clang с целью wasm32 и компоновщик wasm-ld (пакеты clang и lld, версия 14 или новее).
# Apple clang из Xcode не умеет wasm32: на macOS поставьте LLVM через Homebrew (см. wasm/README.md).
set -eu
cd "$(dirname "$0")"
CC="${CC:-clang}"
OUT=../static/wasm
mkdir -p "$OUT"

# -nostdlib, -ffreestanding  без стандартной библиотеки: в модуле нет импортов
# -fno-builtin               компилятор не подставляет вызовы memset и memcpy, которых у нас нет
# --no-entry                 функции main нет, наружу видны только функции с export_name
# stack-size=16384           стек 16 КБ вместо мегабайта по умолчанию
for name in life sort; do
  "$CC" --target=wasm32 -O2 -std=c11 -nostdlib -ffreestanding -fno-builtin \
    -Wall -Wextra -Werror \
    -Wl,--no-entry -Wl,--strip-all -Wl,-z,stack-size=16384 \
    -o "$OUT/$name.wasm" "$name.c"
  echo "собрано: static/wasm/$name.wasm ($(wc -c < "$OUT/$name.wasm" | tr -d ' ') байт)"
done
