import {tr,random,number,tools} from './lab.js';
import {mount as compare} from './semester.js';

export function mount(box) {
  const semester=document.querySelector('[data-semester]');
  const settings=compare(semester.querySelector('[data-compare]'));
  const arch=document.querySelector('.architecture');
  const notes=tr([
    'Бот принимает команды в чате и присылает уведомления о записи.',
    'Мини-приложение показывает расписание и передаёт выбранное действие серверу.',
    'Сервер определяет участника и проверяет его права. Оба интерфейса работают с одной очередью.',
    'Модуль правил проверяет время записи, подсчитывает голоса и определяет порядок без повторов.',
    'В базе хранятся расписание, история попыток и очередь уведомлений. После перезапуска сервер загружает состояние.'
  ],[
    'The bot accepts commands and sends sign-up notifications.',
    'The Mini App displays the schedule and sends actions to the server.',
    'The server identifies the student and checks permissions. Both interfaces share a queue.',
    'The rules module checks time windows, counts votes and draws an order without replacement.',
    'Schedules, past turns and pending notifications survive restarts in SQLite.'
  ]);
  const tabs=arch.querySelectorAll('button');
  tabs.forEach((b,i)=>b.onclick=()=>{
    tabs.forEach(t=>t.setAttribute('aria-pressed',String(t===b)));
    arch.querySelector('output').textContent=notes[i];
  });
  tabs[2].click();
  let seed=Math.floor(number('seed',Math.random()*1e9,0,1e9)), count=10000;
  box.settings=semester.settings=()=>({...settings(),weight:pick('select').value,seed,count});
  tools(semester);
  const pick = s => box.querySelector(s);
  const names = box.dataset.queue;
  const rows = box.querySelectorAll('[data-place]');
  const pct = n => n.toLocaleString(document.documentElement.lang, {style:'percent', minimumFractionDigits:1});
  function run(n) {
    const rng=random(seed);
    count=n;
    const weight = Number(pick('select').value);
    const counts = Array(6).fill(0);
    let order;
    for (let i = 0; i < n; i++) {
      order = [...names].map((name, j) => ({
        name, time: -Math.log(1 - rng()) / (j ? 1 : weight)
      })).sort((a, b) => a.time - b.time);
      counts[order.findIndex(p => p.name === names[0])]++;
    }
    rows.forEach((row, i) => {
      const share = counts[i] / n;
      row.querySelector('rect').setAttribute('width', 100 * share);
      row.querySelector('span').textContent = pct(share);
    });
    pick('[data-order]').textContent = order.map(p => p.name).join(' → ');
    pick('[data-odds]').textContent = weight + '/' + (5 + weight) + ' ≈ ' + pct(weight / (5 + weight));
    pick('[data-count]').textContent = n.toLocaleString(document.documentElement.lang);
  }
  for (const button of box.querySelectorAll('button')) {
    button.onclick = () => {seed=Math.floor(Math.random()*1e9);run(Number(button.value));};
    button.disabled = false;
  }
  pick('select').onchange = () => run(10000);
  pick('select').disabled = false;
  pick('select').value=String(Math.floor(number('weight',2,1,3)));
  run(number('count',10000,1,10000)===1?1:10000);
  pick('[data-demo-msg]').hidden = true;
}
