// Страница 404: цифры сложены из клеток «Жизни» и через секунду начинают жить по её правилам.
// Нажатие собирает их заново. При «уменьшить движение» цифры стоят, нажатие делает один шаг.
import { lifeStep } from './cells.js';

const DIGITS = { 4: ['10001', '10001', '10001', '11111', '00001', '00001', '00001'], 0: ['01110', '10001', '10001', '10001', '10001', '10001', '01110'] };
const COLS = 46, ROWS = 16, CELL = 10;

const button = document.querySelector('[data-e404]');
const canvas = button && button.querySelector('canvas');
if (canvas) {
  const ctx = canvas.getContext('2d');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let cells, timer = 0, wait = 0;

  function reset() {
    cells = new Uint8Array(COLS * ROWS);
    [4, 0, 4].forEach((digit, n) => {
      DIGITS[digit].forEach((row, y) => [...row].forEach((bit, x) => {
        if (bit !== '1') return;
        for (const dy of [0, 1]) for (const dx of [0, 1]) cells[(1 + y * 2 + dy) * COLS + 6 + n * 12 + x * 2 + dx] = 1;   // каждая точка цифры — 2×2 клетки
      }));
    });
  }
  const step = () => { cells = lifeStep(cells, COLS, ROWS); };
  function draw() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--ink').trim();
    for (let i = 0; i < cells.length; i++) {
      if (cells[i]) ctx.fillRect(i % COLS * CELL, Math.floor(i / COLS) * CELL, CELL - 2, CELL - 2);
    }
  }
  function play() {
    clearInterval(timer);
    clearTimeout(wait);
    reset();
    draw();
    if (reduced.matches) return;
    wait = setTimeout(() => { timer = setInterval(() => { step(); draw(); }, 140); }, 1200);
  }
  button.hidden = false;
  button.addEventListener('click', () => {
    if (reduced.matches) { step(); draw(); } else play();
  });
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', draw);
  play();
}
