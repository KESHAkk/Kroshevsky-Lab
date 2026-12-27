export const ru = document.documentElement.lang === 'ru';
export const tr = (a, b) => ru ? a : b;
export const params = new URLSearchParams(location.search);
export function number(key, fallback, lo, hi) {
  const x = Number(params.get(key));
  return params.has(key) && Number.isFinite(x) && x >= lo && x <= hi ? x : fallback;
}
export function random(seed) {
  let n = seed >>> 0;
  return () => {
    // Mulberry32. Mix the counter so consecutive trial seeds do not replay shifted draws.
    n = (n + 0x6D2B79F5) >>> 0;
    let t = Math.imul(n ^ n >>> 15, 1 | n);
    t ^= t + Math.imul(t ^ t >>> 7, 61 | t);
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
export function el(parent, tag, cls, text) {
  const a = document.createElement(tag);
  if (cls) a.className = cls;
  if (text != null) a.textContent = text;
  parent.append(a);
  return a;
}
export const row = parent => el(parent, 'div', 'demo-ctl');
export function button(parent, title, action, primary = false) {
  const b = el(parent, 'button', primary ? 'btn btn-main' : 'btn', title);
  b.type = 'button';
  b.onclick = action;
  return b;
}
export function select(parent, title, choices, key, fallback = 0) {
  const field = el(parent, 'label', 'field', title);
  const input = el(field, 'select');
  choices.forEach((v,i) => input.add(new Option(v, i)));
  input.selectedIndex = Math.floor(number(key, fallback, 0, choices.length - 1));
  return input;
}
export function plot(box, title, w=720, h=340) {
  const canvas = el(box, 'canvas', 'demo-canvas');
  canvas.width=w; canvas.height=h;
  canvas.setAttribute('aria-label', title);
  canvas.setAttribute('role', 'img');
  return canvas.getContext('2d');
}
export function stepper(parent, render, max, start=0, offset=0) {
  const controls = row(parent);
  let i = Math.min(max, start);
  const back = button(controls,tr('Назад','Back'),()=>go(i-1));
  const next = button(controls,tr('Шаг','Step'),()=>go(i+1),true);
  button(controls,tr('Итог','End'),()=>go(max));
  button(controls,tr('Сначала','Restart'),()=>go(0));
  const counter = el(controls,'output','mono');
  function go(n) {
    i=n; back.disabled=!i; next.disabled=i>=max;
    counter.textContent=(i+offset)+' / '+(max+offset);
    render(i);
  }
  go(i);
  return () => i;
}
export function tools(box) {
  const controls=row(box);
  controls.classList.add('lab-tools');
  const full=button(controls,tr('На весь экран','Fullscreen'), async ()=>{
    if(document.fullscreenElement) return document.exitFullscreen();
    if (!box.classList.contains('expanded') && box.requestFullscreen) {
      try { await box.requestFullscreen(); return; } catch {}
    }
    box.classList.toggle('expanded');
    label();
  });
  function label() {
    full.textContent = document.fullscreenElement || box.classList.contains('expanded') ? tr('Свернуть','Exit') : tr('На весь экран','Fullscreen');
  }
  document.addEventListener('fullscreenchange',label);
  document.addEventListener('keydown',e=>{if(e.key==='Escape'){box.classList.remove('expanded');label();}});
  const share=button(controls,tr('Скопировать ссылку','Copy link'),async ()=>{
    const url=new URL(location.href);
    url.search=new URLSearchParams(box.settings?.() || {});
    url.hash=box.id;
    const local = location.hostname === '127.0.0.1' || location.hostname === 'localhost';
    if (local) share.title=tr('Локальная ссылка работает на этом компьютере','Local link for this computer');
    try {
      await navigator.clipboard.writeText(url.href);
      share.textContent=tr('Скопировано','Copied');
      setTimeout(()=>share.textContent=tr('Скопировать ссылку','Copy link'),1800);
    } catch {
      const field=controls.querySelector('input') || el(controls,'input');
      field.readOnly=true;field.value=url.href;field.select();
    }
  });
}
