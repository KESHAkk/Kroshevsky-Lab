// Обвязка визуализатора сортировок: шаги делает программа на C (sort.wasm), здесь рисование и кнопки.
// В режиме гонки запускаются пять экземпляров одной программы, по одному на алгоритм,
// на одинаковом массиве и с одинаковым числом шагов за кадр.
import { loadWasm, themeColors } from './wasm.js';

const ALGOS = 5;

export async function mount(box) {
  const racers = await loadWasm(box.dataset.wasm, ALGOS);
  const solo = racers[0];
  const canvas = box.querySelector('canvas');
  const ctx = canvas.getContext('2d');
  const scale = Math.min(2, Math.max(1, Math.round(window.devicePixelRatio || 1)));
  canvas.width = 640 * scale;
  canvas.height = 300 * scale;

  const out = Object.fromEntries(['cmp', 'swaps', 'done'].map((k) => [k, box.querySelector(`[data-out="${k}"]`)]));
  const toggle = box.querySelector('[data-act="toggle"]');
  const raceButton = box.querySelector('[data-act="race"]');
  const table = box.querySelector('[data-race]');
  const read = box.querySelector('.demo-read');
  const algo = box.querySelector('[data-algo]');
  const size = box.querySelector('[data-size]');
  const speed = box.querySelector('[data-speed]');
  const names = box.dataset.names.split('|');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const palette = () => themeColors(['win', 'ink', 'ink2', 'line', 'hue'], box);
  let colors = palette();
  let playing = false, racing = false, frame = 0, last = 0, debt = 0, seed = 1, finished = [];

  const active = () => (racing ? racers : [solo]);
  const allDone = () => active().every((s) => s.sort_done());

  // строки таблицы гонки: алгоритм, сравнения, перестановки, место
  const rows = names.map((name) => {
    const tr = document.createElement('tr');
    const th = document.createElement('th');
    th.scope = 'row';
    th.textContent = name;
    tr.append(th, document.createElement('td'), document.createElement('td'), document.createElement('td'));
    table.tBodies[0].append(tr);
    return tr;
  });

  function lane(sort, top, height, label) {
    const n = sort.sort_n();
    const data = new Int32Array(sort.memory.buffer, sort.sort_data(), n);
    const a = sort.sort_mark_a(), b = sort.sort_mark_b();
    const bar = canvas.width / n, gap = n > 80 ? 0 : Math.max(1, Math.round(scale));
    for (let k = 0; k < n; k++) {
      const h = data[k] / n * (height - 6 * scale);
      ctx.fillStyle = k === a || k === b ? colors.ink : colors.hue;
      ctx.fillRect(Math.round(k * bar), top + height - h, Math.max(1, Math.round(bar) - gap), h);
    }
    if (label) {
      ctx.font = `${12 * scale}px "Geist Mono", ui-monospace, monospace`;
      ctx.textBaseline = 'top';
      const width = ctx.measureText(label).width + 10 * scale;
      ctx.fillStyle = colors.win;                              // подложка, чтобы подпись читалась поверх столбцов
      ctx.fillRect(0, top, width, 18 * scale);
      ctx.fillStyle = colors.ink;
      ctx.fillText(label, 5 * scale, top + 3 * scale);
      ctx.fillStyle = colors.line;
      ctx.fillRect(0, top + height - scale, canvas.width, scale);
    }
  }

  function draw() {
    ctx.fillStyle = colors.win;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    if (racing) {
      const height = canvas.height / ALGOS;
      racers.forEach((sort, i) => {
        if (sort.sort_done() && !finished.includes(i)) finished.push(i);
        lane(sort, Math.round(i * height), Math.round(height), names[i]);
        const cells = rows[i].cells;
        cells[1].textContent = sort.sort_comparisons();
        cells[2].textContent = sort.sort_swaps();
        cells[3].textContent = finished.includes(i) ? finished.indexOf(i) + 1 : '—';
      });
    } else {
      lane(solo, 0, canvas.height, '');
      out.cmp.textContent = solo.sort_comparisons();
      out.swaps.textContent = solo.sort_swaps();
      out.done.textContent = solo.sort_done() ? '✓' : '—';
    }
  }

  function tick(now) {
    // скорость растёт квадратично: на длинных массивах шагов нужны тысячи
    debt += Math.min(0.25, (now - last) / 1000) * Number(speed.value) ** 2 / 4;
    last = now;
    while (debt >= 1 && !allDone()) {
      for (const sort of active()) sort.sort_step();
      debt -= 1;
      if (racing) racers.forEach((sort, i) => { if (sort.sort_done() && !finished.includes(i)) finished.push(i); });
    }
    draw();
    if (allDone()) setPlaying(false);
    else frame = requestAnimationFrame(tick);
  }
  function setPlaying(on) {
    playing = on && !allDone();
    toggle.textContent = playing ? toggle.dataset.pause : toggle.dataset.play;
    cancelAnimationFrame(frame);
    if (playing) { last = performance.now(); debt = 0; frame = requestAnimationFrame(tick); }
  }
  // один и тот же seed даёт всем экземплярам одинаковый массив
  function deal() {
    setPlaying(false);
    finished = [];
    if (racing) racers.forEach((sort, i) => sort.sort_init(Number(size.value), seed, i));
    else solo.sort_init(Number(size.value), seed, Number(algo.value));
    draw();
  }
  function shuffle() {
    seed = (Math.random() * 0xffffffff) >>> 0 || 1;
    deal();
  }
  function setRacing(on) {
    racing = on;
    raceButton.setAttribute('aria-pressed', String(on));
    raceButton.textContent = on ? raceButton.dataset.on : raceButton.dataset.off;
    algo.disabled = on;
    table.hidden = !on;
    read.hidden = on;
    deal();
    if (on && !reduced.matches) setPlaying(true);
  }

  toggle.addEventListener('click', () => {
    if (allDone()) deal();                                      // после конца «Пуск» запускает тот же массив заново
    setPlaying(!playing);
  });
  box.querySelector('[data-act="step"]').addEventListener('click', () => { setPlaying(false); for (const sort of active()) sort.sort_step(); draw(); });
  box.querySelector('[data-act="shuffle"]').addEventListener('click', shuffle);
  raceButton.addEventListener('click', () => setRacing(!racing));
  algo.addEventListener('change', deal);                        // тот же массив, другой алгоритм
  size.addEventListener('input', shuffle);

  document.addEventListener('lab:theme', () => { colors = palette(); draw(); });
  document.addEventListener('visibilitychange', () => { if (document.hidden && playing) setPlaying(false); });

  for (const control of box.querySelectorAll('[disabled]')) control.disabled = false;
  box.querySelector('[data-demo-msg]').hidden = true;
  const q=new URLSearchParams(location.search);
  if(q.has('size'))size.value=q.get('size');
  if(q.has('speed'))speed.value=q.get('speed');
  algo.value=/^[0-4]$/.test(q.get('algo')) ? q.get('algo') : '4';                             // начинаем с быстрой сортировки
  box.settings=()=>({size:size.value,speed:speed.value,algo:algo.value,seed,race:+racing});
  if(q.has('seed')){
    seed=Number(q.get('seed'))>>>0 || 1;
    setRacing(q.get('race')==='1');
    setPlaying(false);
  } else {
    shuffle();
    if (!reduced.matches) setPlaying(true);
  }
}
