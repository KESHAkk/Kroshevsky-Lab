// Обёртка над localStorage и sessionStorage. В приватном режиме и во встроенном окне они бросают исключения.
// Тогда тема и язык хранятся в window.name: оно живёт, пока открыта вкладка, и переживает переход между страницами.
// Больше туда ничего не пишется: window.name может прочитать следующий сайт во вкладке.
const SPARE_KEYS = ['theme', 'lang'];

function area(session) {
  return session ? sessionStorage : localStorage;
}

function spare() {
  try {
    const data = JSON.parse(window.name);
    return data && typeof data.lab === 'object' && data.lab ? data.lab : {};
  } catch (e) {
    return {};
  }
}

export function load(key, fallback = null, session = false) {
  try {
    const raw = area(session).getItem(key);
    return raw === null ? fallback : raw;
  } catch (e) {
    const value = SPARE_KEYS.includes(key) ? spare()[key] : undefined;
    return typeof value === 'string' ? value : fallback;
  }
}

export function save(key, value, session = false) {
  try {
    if (value === null) area(session).removeItem(key);
    else area(session).setItem(key, value);
  } catch (e) {
    if (!SPARE_KEYS.includes(key)) return;       // остальное без хранилища просто не запоминается
    const data = spare();
    if (value === null) delete data[key]; else data[key] = value;
    window.name = JSON.stringify({ lab: data });
  }
}
