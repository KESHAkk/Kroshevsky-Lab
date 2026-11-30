// Фон первого экрана: поле игры «Жизнь» со склеенными краями.
// Правила считает этот файл (поле маленькое, около двух тысяч клеток), рисует шейдер на WebGL:
// состояние поля каждый кадр передаётся ему текстурой. Курсор «сеет» клетки, щелчок запускает
// цветной планер, команда в терминале пускает по полю волну.
// Без WebGL и при prefers-reduced-motion остаётся неподвижная картинка.
import { shownTheme } from './theme.js';

const CELL = 20;                                   // размер клетки в CSS-пикселях
const RATE = 1 / 8;                                // секунд на поколение
const GLIDER = [[1, 0], [2, 1], [0, 2], [1, 2], [2, 2]];

const VERTEX = 'attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}';
const FRAGMENT = `
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
uniform sampler2D u_state;   // R: яркость клетки, G: номер цвета (0 — обычная клетка)
uniform vec2 u_res, u_grid;  // размер холста в пикселях устройства и поля в клетках
uniform float u_dpr, u_cell;
uniform vec3 u_bg, u_ink, u_dots;
uniform vec3 u_tint[4];
uniform vec4 u_calm;         // прямоугольник заголовка: под ним клетки бледнее
uniform vec2 u_kick;         // откуда идёт волна
uniform float u_age;         // сколько секунд назад была команда
uniform float u_plain;       // насколько заметны обычные клетки
uniform float u_bar;         // высота шапки: под ней клетки почти гаснут, чтобы меню читалось
void main(){
  vec2 p = vec2(gl_FragCoord.x, u_res.y - gl_FragCoord.y) / u_dpr;
  vec2 c = floor(p / u_cell), f = fract(p / u_cell);
  vec4 s = texture2D(u_state, (c + 0.5) / u_grid);
  vec2 e = abs(f - 0.5) * u_cell;
  float square = 1.0 - smoothstep(u_cell * 0.5 - 2.5, u_cell * 0.5 - 1.5, max(e.x, e.y));   // клетка с зазором
  vec2 corner = min(f, 1.0 - f) * u_cell;
  float dot = 1.0 - smoothstep(0.8, 1.6, length(corner));                                   // точка в узле сетки
  float calm = step(u_calm.x, p.x) * step(p.x, u_calm.z) * step(u_calm.y, p.y) * step(p.y, u_calm.w);
  float ring = exp(-pow((distance(p, u_kick) - u_age * 520.0) / 30.0, 2.0)) * exp(-u_age * 1.7) * step(u_age, 4.0);
  int index = int(s.g * 255.0 / 50.0 + 0.5);
  vec3 tint = u_ink; float strength = u_plain;
  for (int k = 0; k < 4; k++) if (k + 1 == index) { tint = u_tint[k]; strength = 0.85; }   // цвет проекта
  strength = (strength + ring * 0.5) * mix(1.0, 0.3, calm) * mix(0.12, 1.0, smoothstep(u_bar - 6.0, u_bar + 14.0, p.y));
  vec3 col = mix(u_bg, u_dots, dot * (1.0 + ring));
  col = mix(col, tint, clamp(square * s.r * strength, 0.0, 1.0));
  gl_FragColor = vec4(col, 1.0);
}`;

function rgb(value) {
  const m = /^#([0-9a-f]{6})$/i.exec(String(value).trim());
  const n = m ? parseInt(m[1], 16) : 0x808080;
  return [(n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255];
}

export function mount(box, terminal) {
  const canvas = box.querySelector('canvas');
  const hero = box.closest('[data-hero]');
  const fail = () => { box.classList.add('nogl'); canvas.hidden = true; };
  let gl = null;
  try { gl = canvas.getContext('webgl', { antialias: false, alpha: false, powerPreference: 'low-power' }); } catch (e) { /* нет WebGL */ }
  if (!gl) return fail();

  const program = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENT]]) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) { console.error(gl.getShaderInfoLog(shader)); return fail(); }
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return fail();
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);   // один треугольник на весь холст
  const at = gl.getAttribLocation(program, 'a');
  gl.enableVertexAttribArray(at);
  gl.vertexAttribPointer(at, 2, gl.FLOAT, false, 0, 0);
  const names = ['u_res', 'u_grid', 'u_dpr', 'u_cell', 'u_bg', 'u_ink', 'u_dots', 'u_tint', 'u_calm', 'u_kick', 'u_age', 'u_plain', 'u_bar'];
  const u = Object.fromEntries(names.map((n) => [n, gl.getUniformLocation(program, n)]));
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  for (const [key, value] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) {
    gl.texParameteri(gl.TEXTURE_2D, key, value);
  }

  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let cols = 0, rows = 0, cells, next, tint, nextTint, glow, pixels;
  let colors = {}, tints = new Float32Array(12), tintCount = 0, nextColor = 0;
  let time = 0, debt = 0, kickAt = -100, kick = [0, 0], calm = [0, 0, 0, 0], frame = 0, visible = true, generation = 0;

  // ── поле ──
  function put(x, y, color) {
    const i = ((y % rows + rows) % rows) * cols + ((x % cols) + cols) % cols;
    cells[i] = 1;
    tint[i] = color;
  }
  function glider(x, y, color, flipX = Math.random() < 0.5, flipY = Math.random() < 0.5) {
    for (const [dx, dy] of GLIDER) put(x + (flipX ? 2 - dx : dx), y + (flipY ? 2 - dy : dy), color);
  }
  function seed() {
    cells.fill(0); tint.fill(0); glow.fill(0);
    const count = Math.max(4, Math.round(cols * rows / 240));
    // первые планеры несут цвета проектов, остальные обычные
    for (let n = 0; n < count; n++) glider(Math.floor(Math.random() * cols), Math.floor(Math.random() * rows), n < tintCount ? n + 1 : 0);
    for (let i = 0; i < cells.length; i++) glow[i] = cells[i];
    generation = 0;
  }
  function resize() {
    const w = Math.max(1, Math.ceil(canvas.clientWidth / CELL)), h = Math.max(1, Math.ceil(canvas.clientHeight / CELL));
    if (w === cols && h === rows) return;
    cols = w; rows = h;
    cells = new Uint8Array(cols * rows); next = new Uint8Array(cols * rows);
    tint = new Uint8Array(cols * rows); nextTint = new Uint8Array(cols * rows);
    glow = new Float32Array(cols * rows); pixels = new Uint8Array(cols * rows * 4);
    seed();
  }
  function step() {
    let alive = 0;
    for (let y = 0; y < rows; y++) {
      const up = (y + rows - 1) % rows * cols, mid = y * cols, down = (y + 1) % rows * cols;
      for (let x = 0; x < cols; x++) {
        const l = (x + cols - 1) % cols, r = (x + 1) % cols;
        const around = [up + l, up + x, up + r, mid + l, mid + r, down + l, down + x, down + r];
        let n = 0, a = -1, b = -1, c = -1;
        for (const i of around) if (cells[i]) { n += 1; c = b; b = a; a = tint[i]; }
        const i = mid + x;
        const live = n === 3 || (cells[i] === 1 && n === 2) ? 1 : 0;
        next[i] = live;
        // новая клетка берёт цвет большинства из трёх «родителей»; если все разные, она обычная
        nextTint[i] = !live ? 0 : cells[i] ? tint[i] : (a === b || a === c ? a : b === c ? b : 0);
        alive += live;
      }
    }
    [cells, next] = [next, cells];
    [tint, nextTint] = [nextTint, tint];
    generation += 1;
    // поле не должно вымереть или застыть: время от времени с краю влетает новый планер
    if (alive < cols * rows / 60 || generation % 48 === 0) glider(Math.floor(Math.random() * cols), Math.floor(Math.random() * rows), 0);
  }

  // ── рисование ──
  function readColors() {
    const css = getComputedStyle(document.documentElement);
    colors = { bg: rgb(css.getPropertyValue('--bg')), ink: rgb(css.getPropertyValue('--ink')), dots: rgb(css.getPropertyValue('--grid')) };
    const list = (box.dataset[shownTheme() === 'dark' ? 'tintsDark' : 'tintsLight'] || '').split(' ').filter(Boolean).slice(0, 4);
    tintCount = list.length;
    tints.fill(0.5);
    list.forEach((hex, i) => tints.set(rgb(hex), i * 3));
  }
  function measure() {
    const b = canvas.getBoundingClientRect(), h = hero.querySelector('h1').getBoundingClientRect();
    calm = [h.left - b.left - 8, h.top - b.top - 8, h.right - b.left + 8, h.bottom - b.top + 8];
  }
  function draw(dt = 1) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.max(1, Math.round(canvas.clientWidth * dpr)), h = Math.max(1, Math.round(canvas.clientHeight * dpr));
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; resize(); measure(); }
    const ease = Math.min(1, dt * 9);                          // клетки проявляются и гаснут плавно
    for (let i = 0; i < cells.length; i++) {
      glow[i] += (cells[i] - glow[i]) * ease;
      pixels[i * 4] = glow[i] * 255;
      if (cells[i]) pixels[i * 4 + 1] = tint[i] * 50; else if (glow[i] < 0.02) pixels[i * 4 + 1] = 0;
    }
    gl.viewport(0, 0, w, h);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, cols, rows, 0, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    gl.uniform2f(u.u_res, w, h);
    gl.uniform2f(u.u_grid, cols, rows);
    gl.uniform1f(u.u_dpr, dpr);
    gl.uniform1f(u.u_cell, CELL);
    gl.uniform3fv(u.u_bg, colors.bg);
    gl.uniform3fv(u.u_ink, colors.ink);
    gl.uniform3fv(u.u_dots, colors.dots);
    gl.uniform3fv(u.u_tint, tints);
    gl.uniform4fv(u.u_calm, calm);
    gl.uniform2fv(u.u_kick, kick);
    gl.uniform1f(u.u_age, time - kickAt);
    gl.uniform1f(u.u_bar, hero.getBoundingClientRect().top - canvas.getBoundingClientRect().top);
    gl.uniform1f(u.u_plain, shownTheme() === 'dark' ? 0.2 : 0.16);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  function loop(now) {
    const dt = Math.min(0.1, (now - loop.last) / 1000 || 0);
    loop.last = now;
    time += dt;
    debt += dt;
    while (debt >= RATE) { step(); debt -= RATE; }
    draw(dt);
    frame = requestAnimationFrame(loop);
  }
  // поле живёт, только когда движение разрешено, вкладка открыта и первый экран виден
  function update() {
    const run = !reduced.matches && visible && !document.hidden;
    if (run && !frame) { loop.last = performance.now(); frame = requestAnimationFrame(loop); }
    if (!run && frame) { cancelAnimationFrame(frame); frame = 0; }
    if (!run) draw();
  }

  // ── управление ──
  const cellAt = (e) => {
    const b = canvas.getBoundingClientRect();
    return [Math.floor((e.clientX - b.left) / CELL), Math.floor((e.clientY - b.top) / CELL)];
  };
  const onContent = (e) => e.target instanceof Element && e.target.closest('a, button, input, .term, .copy');
  hero.addEventListener('pointermove', (e) => {
    if (reduced.matches || e.pointerType === 'touch' || onContent(e)) return;
    const [x, y] = cellAt(e);                                  // курсор оставляет за собой живые клетки
    put(x, y, 0);
    put(x + (Math.random() < 0.5 ? 1 : -1), y + (Math.random() < 0.5 ? 1 : -1), 0);
  });
  function launch(x, y) {
    nextColor = nextColor % Math.max(1, tintCount) + 1;        // цвета проектов по очереди
    glider(x, y, tintCount ? nextColor : 0);
  }
  hero.addEventListener('click', (e) => {
    if (reduced.matches || onContent(e)) return;
    const [x, y] = cellAt(e);
    launch(x - 1, y - 1);
  });
  document.addEventListener('lab:gliders', (e) => {
    for (let n = 0; n < (e.detail || 3); n++) launch(Math.floor(Math.random() * cols), Math.floor(Math.random() * rows));
    if (!frame) draw();
  });
  document.addEventListener('lab:command', () => {
    if (reduced.matches || !terminal) return;
    const a = terminal.getBoundingClientRect(), b = canvas.getBoundingClientRect();
    kick = [a.left + a.width / 2 - b.left, a.top + a.height / 2 - b.top];
    kickAt = time;
  });
  document.addEventListener('lab:theme', () => { readColors(); if (!frame) draw(); });
  reduced.addEventListener('change', update);
  document.addEventListener('visibilitychange', update);
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; update(); }).observe(box);
  new ResizeObserver(() => { if (!frame) draw(); }).observe(canvas);
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); cancelAnimationFrame(frame); frame = 0; fail(); });

  readColors();
  resize();
  measure();
  box.dataset.live = '1';                                      // по этой метке терминал знает, что поле есть
  update();
}
