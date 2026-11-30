// Загрузка модуля WebAssembly. Программы на C собраны без libc и ничего не импортируют,
// поэтому объект импорта пустой: у кода внутри нет доступа ни к сети, ни к странице.
// count > 1 даёт несколько независимых экземпляров одной программы (у каждого своя память).
export async function loadWasm(url, count = 1) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`wasm: ${response.status}`);
  const module = await WebAssembly.compile(await response.arrayBuffer());
  const list = [];
  for (let i = 0; i < count; i++) list.push((await WebAssembly.instantiate(module, {})).exports);
  return count === 1 ? list[0] : list;
}

// цвета для рисования на canvas; el нужен, чтобы взять цвет проекта (--hue) с его блока
export function themeColors(names, el = document.documentElement) {
  const css = getComputedStyle(el);
  return Object.fromEntries(names.map((n) => [n, css.getPropertyValue(`--${n}`).trim()]));
}
