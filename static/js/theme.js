// Тема: light, dark или auto (как в системе).
// Что сейчас на экране, говорит атрибут data-theme у <html>; хранилище только помнит выбор между страницами.
import { load, save } from './store.js';

const root = document.documentElement;
const dark = matchMedia('(prefers-color-scheme: dark)');
const known = (mode) => mode === 'light' || mode === 'dark';
const announce = () => document.dispatchEvent(new CustomEvent('lab:theme'));

export function getTheme() {
  const mode = root.getAttribute('data-theme');
  return known(mode) ? mode : 'auto';
}

// какая тема сейчас на экране
export function shownTheme() {
  const mode = getTheme();
  return mode === 'auto' ? (dark.matches ? 'dark' : 'light') : mode;
}

function apply(mode) {
  if (known(mode)) root.setAttribute('data-theme', mode);
  else root.removeAttribute('data-theme');
  announce();
}

export function setTheme(mode) {
  save('theme', known(mode) ? mode : null);
  apply(mode);
}

// системная тема поменялась: сообщаем тем, кто рисует своими цветами (холсты)
dark.addEventListener('change', announce);
// страницу достали из кеша браузера кнопкой «Назад», а тему за это время сменили на другой странице
window.addEventListener('pageshow', (e) => { if (e.persisted) apply(load('theme')); });
// тему сменили в другой вкладке
window.addEventListener('storage', (e) => { if (e.key === 'theme' || e.key === null) apply(load('theme')); });
