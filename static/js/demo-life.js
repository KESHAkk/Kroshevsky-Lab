// Обвязка демо «Жизнь»: считает программа на C (life.wasm), здесь только рисование и кнопки.
import { loadWasm, themeColors } from './wasm.js';

const CELL = 8;   // размер клетки в единицах холста

export async function mount(box) {
  const life = await loadWasm(box.dataset.wasm);
  const canvas = box.querySelector('canvas');
  const ctx = canvas.getContext('2d');
  const W = life.life_width(), H = life.life_height();
  const scale = Math.min(2, Math.max(1, Math.round(window.devicePixelRatio || 1)));
  canvas.width = W * CELL * scale;
  canvas.height = H * CELL * scale;

  const out = { gen: box.querySelector('[data-out="gen"]'), alive: box.querySelector('[data-out="alive"]') };
  const toggle = box.querySelector('[data-act="toggle"]');
  const speed = box.querySelector('[data-speed]');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let colors = themeColors(['win', 'hue'], box);
  let playing = false, frame = 0, last = 0, debt = 0;

  function draw() {
    // указатель берём заново на каждом кадре: после шага программа меняет массивы местами
    const cells = new Uint8Array(life.memory.buffer, life.life_cells(), W * H);
    const size = CELL * scale;
    ctx.fillStyle = colors.win;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = colors.hue;
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        if (cells[y * W + x]) ctx.fillRect(x * size, y * size, size - scale, size - scale);
      }
    }
    out.gen.textContent = life.life_generation();
    out.alive.textContent = life.life_alive();
  }

  function tick(now) {
    debt += Math.min(0.25, (now - last) / 1000) * Number(speed.value);   // сколько поколений пора посчитать
    last = now;
    while (debt >= 1) { life.life_step(); debt -= 1; }
    draw();
    frame = requestAnimationFrame(tick);
  }
  function setPlaying(on) {
    playing = on;
    toggle.textContent = on ? toggle.dataset.pause : toggle.dataset.play;
    cancelAnimationFrame(frame);
    if (on) { last = performance.now(); debt = 0; frame = requestAnimationFrame(tick); }
  }

  const actions = {
    toggle: () => setPlaying(!playing),
    step: () => { setPlaying(false); life.life_step(); draw(); },
    random: () => { life.life_random((Math.random() * 0xffffffff) >>> 0, 28); draw(); },
    gliders: () => { life.life_gliders(); draw(); },
    gun: () => { life.life_gun(); draw(); },
    clear: () => { setPlaying(false); life.life_clear(); draw(); },
  };
  for (const button of box.querySelectorAll('[data-act]')) {
    button.addEventListener('click', actions[button.dataset.act]);
  }

  // рисование клеток мышью или пальцем: первое касание решает, оживляем или стираем
  let paint = null;
  function cellAt(e) {
    const r = canvas.getBoundingClientRect();
    return [Math.floor((e.clientX - r.left) / r.width * W), Math.floor((e.clientY - r.top) / r.height * H)];
  }
  canvas.addEventListener('pointerdown', (e) => {
    const [x, y] = cellAt(e);
    paint = life.life_get(x, y) ? 0 : 1;
    life.life_set(x, y, paint);
    canvas.setPointerCapture(e.pointerId);
    draw();
  });
  canvas.addEventListener('pointermove', (e) => {
    if (paint === null) return;
    const [x, y] = cellAt(e);
    life.life_set(x, y, paint);
    if (!playing) draw();
  });
  for (const type of ['pointerup', 'pointercancel']) canvas.addEventListener(type, () => { paint = null; });

  document.addEventListener('lab:theme', () => { colors = themeColors(['win', 'hue'], box); draw(); });
  document.addEventListener('visibilitychange', () => { if (document.hidden && playing) setPlaying(false); });

  for (const control of box.querySelectorAll('[disabled]')) control.disabled = false;
  box.querySelector('[data-demo-msg]').hidden = true;
  const query = new URLSearchParams(location.search);
  const pattern = query.get('cells');
  if (pattern && pattern.length === W*H/4 && /^[a-f0-9]+$/.test(pattern)) {
    life.life_clear();
    [...pattern].forEach((hex,i)=>{
      for(let b=0;b<4;b++)if(parseInt(hex,16)&(1<<b)){
        const index=i*4+b;
        life.life_set(index%W, Math.floor(index/W), 1);
      }
    });
  } else life.life_gliders();
  if(query.has('speed'))speed.value=query.get('speed');
  box.settings=()=>{
    const cells=new Uint8Array(life.memory.buffer,life.life_cells(),W*H);
    let bits='';
    for(let i=0;i<cells.length;i+=4)bits+=(cells[i]+2*cells[i+1]+4*cells[i+2]+8*cells[i+3]).toString(16);
    return {cells:bits,speed:speed.value};
  };
  draw();
  if (!pattern && !reduced.matches) setPlaying(true);       // при «уменьшить движение» демо ждёт кнопки «Пуск»
}
