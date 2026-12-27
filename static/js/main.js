// Точка входа. Общие мелочи живут здесь, тяжёлые части подгружаются только там, где они есть на странице.
import { save } from './store.js';
import { setTheme, shownTheme } from './theme.js';

const root = document.documentElement;
const reduced = matchMedia('(prefers-reduced-motion: reduce)');

// ── переключатель темы ──
const themeButton = document.querySelector('[data-theme-toggle]');
function labelTheme() {
  if (!themeButton) return;
  const d = root.dataset;
  const now = shownTheme() === 'dark' ? d.tThemeDark : d.tThemeLight;
  themeButton.textContent = `${d.tTheme}: ${now}`;
  themeButton.setAttribute('aria-label', `${d.tThemeSwitch} ${now}`);
}
if (themeButton) {
  themeButton.hidden = false;
  themeButton.addEventListener('click', () => setTheme(shownTheme() === 'dark' ? 'light' : 'dark'));
  document.addEventListener('lab:theme', labelTheme);
  labelTheme();
}

// ── язык: запоминаем выбор, чтобы корень сайта вёл туда же ──
save('lang', root.lang);
window.addEventListener('pageshow', (e) => { if (e.persisted) save('lang', root.lang); });   // вернулись кнопкой «Назад»
for (const link of document.querySelectorAll('a[data-lang]')) {
  link.addEventListener('click', () => save('lang', link.dataset.lang));
}

// ── знак-планер: шагает по фазам при наведении и после каждой команды терминала ──
const PHASES = [[1, 5, 6, 7, 8], [0, 2, 4, 5, 7], [2, 3, 5, 7, 8], [0, 4, 5, 6, 7]];
const markCells = [...document.querySelectorAll('[data-mark] rect')];
let markTimer = 0;
function walkMark(steps = 4) {
  if (reduced.matches || !markCells.length || markTimer) return;
  let step = 0;
  markTimer = setInterval(() => {
    step += 1;
    const on = PHASES[step % 4];
    markCells.forEach((cell, i) => cell.classList.toggle('on', on.includes(i)));
    if (step >= steps) { clearInterval(markTimer); markTimer = 0; }
  }, 150);
}
document.querySelector('.brand')?.addEventListener('pointerenter', () => walkMark());
document.addEventListener('lab:command', () => walkMark());

// ── высота шапки для сетки на главной ──
const bar = document.querySelector('.bar');
if (bar && root.dataset.page === 'home') {
  const measure = () => root.style.setProperty('--bar-h', `${bar.offsetHeight}px`);
  new ResizeObserver(measure).observe(bar);
  measure();
}

// ── терминал: на главной он на странице, на остальных открывается в диалоге по «/» ──
const termEl = document.querySelector('[data-terminal]');
const palette = document.querySelector('[data-palette]');
let terminal = null;
async function getTerminal() {
  if (!terminal && termEl) {
    const { Terminal } = await import('./terminal.js');
    terminal = new Terminal(termEl);
    await terminal.ready;
  }
  return terminal;
}
async function openTerminal() {
  if (palette && !palette.open) palette.showModal();
  (await getTerminal())?.focus();
}
if (termEl && !palette) getTerminal();                      // главная: терминал нужен сразу
for (const button of document.querySelectorAll('[data-palette-open]')) {
  if (!palette) continue;
  button.hidden = false;
  button.addEventListener('click', openTerminal);
}
palette?.addEventListener('click', (e) => { if (e.target === palette) palette.close(); });   // клик по затемнению
document.querySelector('[data-palette-close]')?.addEventListener('click', () => palette.close());
// команды над разделами: нажатие выполняет их в терминале
for (const button of document.querySelectorAll('[data-run]')) {
  button.disabled = false;
  button.addEventListener('click', async () => {
    const term = await getTerminal();
    if (!term) return;
    if (palette && !palette.open) palette.showModal();
    termEl.scrollIntoView({ block: 'center', behavior: reduced.matches ? 'auto' : 'smooth' });
    term.run(button.dataset.run);
  });
}
document.addEventListener('keydown', (e) => {
  const typing = e.target instanceof Element && e.target.closest('input, textarea, select, [contenteditable]');
  const slash = e.key === '/' && !typing && !e.ctrlKey && !e.metaKey && !e.altKey;
  const ctrlK = e.key.toLowerCase() === 'k' && (e.ctrlKey || e.metaKey);
  if (slash || ctrlK) { e.preventDefault(); openTerminal(); }
});

// ── части, которые нужны не везде ──
const glBox = document.querySelector('[data-gl]');
if (glBox) import('./gl.js').then((m) => m.mount(glBox, termEl)).catch(() => glBox.classList.add('nogl'));
const previews = document.querySelectorAll('[data-pv]');
if (previews.length && !reduced.matches) import('./pv.js').then((m) => previews.forEach(m.mount));
const filter = document.querySelector('[data-filter]');
if (filter) import('./projects.js').then((m) => m.mount(filter));
for (const demo of document.querySelectorAll('[data-demo]')) {
  demo.id = 'demo';
  Promise.all([import(`./demo-${demo.dataset.demo}.js`),import('./lab.js')]).then(async ([m,lib]) => {
    await m.mount(demo);
    demo.querySelector('[data-demo-msg]').hidden = true;
    lib.tools(demo);
    if (['#comparison','#arch','#demo'].includes(location.hash)) document.getElementById(location.hash.slice(1))?.scrollIntoView();
  }).catch((err) => {
    console.error(err);
    const msg = demo.querySelector('[data-demo-msg]');
    if (msg) msg.textContent = msg.dataset.failed;
  });
}

// ── офлайн: service worker кладёт сайт в кеш; строка состояния в подвале показывает, готова ли копия ──
const swState = document.querySelector('[data-sw-state]');
if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1')) {
  if (swState) swState.textContent = swState.dataset.wait;
  navigator.serviceWorker.register(`${root.dataset.root}sw.js`).catch(() => { if (swState) swState.textContent = swState.dataset.none; });
  navigator.serviceWorker.ready.then(() => { if (swState) swState.textContent = swState.dataset.ready; });
}

if (root.dataset.page === 'post') {
  const progress=document.createElement('progress');
  progress.className='reading';
  progress.setAttribute('aria-label',root.lang==='ru'?'Прогресс чтения':'Reading progress');
  document.body.append(progress);
  const update=()=>{
    const rect=document.querySelector('.prose').getBoundingClientRect();
    const distance=rect.height-innerHeight;
    progress.value=distance>0 ? Math.min(1,Math.max(0,-rect.top/distance)) : Number(rect.bottom<=innerHeight);
  };
  addEventListener('scroll',update,{passive:true});
  addEventListener('resize',update);
  update();
}
