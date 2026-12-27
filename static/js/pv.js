// Картинки на карточках проектов. В покое это обычный SVG из сборки; под курсором
// (или при фокусе с клавиатуры) «Жизнь» начинает считать поколения, а столбцы сортируются.
// Меняются только атрибуты SVG, стили в разметку не пишутся.
import { lifeStep } from './cells.js';

const NS = 'http://www.w3.org/2000/svg';
const COLS = 18, ROWS = 6;

function life(svg) {
  const start = new Uint8Array(COLS * ROWS);
  for (const r of svg.querySelectorAll('rect')) start[(r.y.baseVal.value - 1) / 10 * COLS + (r.x.baseVal.value - 1) / 10] = 1;
  const group = svg.querySelector('g');
  let rects = null, cells = start;
  const show = () => rects.forEach((r, i) => r.setAttribute('visibility', cells[i] ? 'visible' : 'hidden'));
  return {
    step() {
      if (!rects) {                                             // все клетки создаём один раз, дальше только прячем и показываем
        group.replaceChildren();
        rects = Array.from(start, (_, i) => {
          const r = document.createElementNS(NS, 'rect');
          r.setAttribute('x', i % COLS * 10 + 1);
          r.setAttribute('y', Math.floor(i / COLS) * 10 + 1);
          r.setAttribute('width', 8);
          r.setAttribute('height', 8);
          group.append(r);
          return r;
        });
      }
      cells = lifeStep(cells, COLS, ROWS);
      show();
    },
    reset() { cells = start; if (rects) show(); },
  };
}

function sort(svg) {
  const bars = [...svg.querySelectorAll('rect')];
  const start = bars.map((b) => b.height.baseVal.value);
  let values = [...start], i = 1, j = 1;
  const show = (mark) => bars.forEach((b, k) => {
    b.setAttribute('height', values[k]);
    b.setAttribute('y', 60 - values[k]);
    b.setAttribute('class', k === mark ? 'pv-cur' : k < i ? 'pv-on' : 'pv-dim');
  });
  return {
    step() {                                                    // сортировка вставками, один обмен за шаг
      if (i >= values.length) { i = values.length; show(-1); return; }
      if (j > 0 && values[j - 1] > values[j]) { [values[j - 1], values[j]] = [values[j], values[j - 1]]; j -= 1; show(j); }
      else { i += 1; j = i; show(Math.min(i, values.length - 1)); }
    },
    reset() { values = [...start]; i = 8; j = 8; show(7); i = 1; j = 1; },
  };
}

export function mount(svg) {
  if (!['life','sort'].includes(svg.dataset.pv)) return;
  const card = svg.closest('.card');
  const model = svg.dataset.pv === 'life' ? life(svg) : sort(svg);
  let timer = 0;
  const start = () => { if (!timer) timer = setInterval(model.step, svg.dataset.pv === 'life' ? 130 : 70); };
  const stop = () => { clearInterval(timer); timer = 0; model.reset(); };
  card.addEventListener('pointerenter', start);
  card.addEventListener('pointerleave', stop);
  card.addEventListener('focusin', start);
  card.addEventListener('focusout', stop);
}
