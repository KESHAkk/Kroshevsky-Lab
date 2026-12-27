// Терминал: вторая навигация по сайту. Разделы сайта представлены как папки и файлы.
// Весь вывод создаётся через textContent, ввод пользователя нигде не становится разметкой.
import { load, save } from './store.js';
import { getTheme, setTheme } from './theme.js';

const COMMANDS = ['help', 'ls', 'cd', 'pwd', 'cat', 'open', 'search', 'theme', 'lang', 'history', 'neofetch', 'life', 'now', 'labs', 'random', 'clear'];
const THEMES = ['light', 'dark', 'auto'];
const HISTORY_LIMIT = 50;

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
}

export class Terminal {
  constructor(box) {
    this.box = box;
    this.out = box.querySelector('[data-term-out]');
    this.input = box.querySelector('[data-term-input]');
    this.sugg = box.querySelector('[data-term-sugg]');
    this.cwdLabel = box.querySelector('[data-term-cwd]');
    this.root = box.dataset.root;
    this.cwd = [];                                   // текущая папка: список имён от корня
    this.history = JSON.parse(load('term-history', '[]', true));
    this.cursor = this.history.length;               // позиция в истории при листании стрелками
    this.draft = '';
    this.options = [];                               // варианты автодополнения
    this.picked = -1;
    this.ready = this.start();
  }

  async start() {
    try {
      const res = await fetch(this.box.dataset.src);
      if (!res.ok) throw new Error(res.status);
      this.data = await res.json();
    } catch (err) {
      this.print(this.out.dataset.failed, 'err');
      return;
    }
    this.s = this.data.strings;
    for (const control of this.box.querySelectorAll('[disabled]')) control.disabled = false;
    this.input.addEventListener('keydown', (e) => this.onKey(e));
    this.input.addEventListener('input', () => this.hideOptions());
    this.box.querySelector('[data-term-run]').addEventListener('click', () => { this.submit(); this.input.focus(); });
    this.box.querySelector('[data-term-tab]').addEventListener('click', () => { this.complete(); this.input.focus(); });
    for (const chip of this.box.querySelectorAll('[data-term-cmd]')) {
      chip.addEventListener('click', () => this.run(chip.dataset.termCmd));
    }
    this.print('ls', 'cmd');                         // сразу показываем, что здесь лежит
    this.list(this.data.tree);
  }

  focus() {
    this.input.focus({ preventScroll: false });
  }

  // ── вывод ──
  print(text, cls) {
    const line = el('p', cls, text);
    this.out.append(line);
    this.out.scrollTop = this.out.scrollHeight;
    return line;
  }

  linkTo(node, label) {
    const a = el('a', null, label);
    a.href = this.href(node.u);
    return a;
  }

  href(url) {
    return this.root + url + (this.data.plain && url.endsWith('/') ? 'index.html' : '');
  }

  // ── «файловая система» ──
  nodeAt(parts) {
    let node = this.data.tree;
    for (const name of parts) {
      node = (node.c || []).find((child) => child.n === name || child.n === `${name}.md`);
      if (!node) return null;
    }
    return node;
  }

  // путь из команды → список имён от корня; null, если поднялись выше корня
  resolve(path) {
    const parts = path.startsWith('/') || path.startsWith('~') ? [] : [...this.cwd];
    for (const piece of path.replace(/^~/, '').split('/')) {
      if (piece === '' || piece === '.') continue;
      if (piece === '..') { if (!parts.length) return null; parts.pop(); } else parts.push(piece);
    }
    return parts;
  }

  find(path) {
    const parts = this.resolve(path);
    const node = parts && this.nodeAt(parts);
    return node ? { node, parts } : null;
  }

  // open понимает и просто имя: «open life-wasm» из любой папки
  findAnywhere(name) {
    const matches = [];
    const walk = (node) => {
      for (const child of node.c || []) {
        if (child.n === name || child.n === `${name}.md`) matches.push(child);
        walk(child);
      }
    };
    walk(this.data.tree);
    return matches.length && matches.every(n=>n.u===matches[0].u) ? matches[0] : null;
  }

  prompt() {
    return `lab:~${this.cwd.length ? '/' + this.cwd.join('/') : ''}`;
  }

  // ── выполнение ──
  submit() {
    const line = this.input.value;
    this.input.value = '';
    this.hideOptions();
    this.run(line);
  }

  run(line) {
    const text = line.trim();
    if (!text) return;
    this.print(text, 'cmd');
    if (this.history[this.history.length - 1] !== text) this.history.push(text);
    this.history = this.history.slice(-HISTORY_LIMIT);
    this.cursor = this.history.length;
    save('term-history', JSON.stringify(this.history), true);
    const [name, ...args] = text.split(/\s+/);
    const command = this[`cmd_${name}`];
    if(name==='krow') {
      this.print('  ◢◣  KROW  ·  2/7 ≈ 28.57%');
      this.print('').append(this.linkTo(this.findAnywhere('krow'),'→ Krow'));
    }
    else if(name==='42') this.print('01001011 01010010 01001111 01010111   ·   try: krow');
    else if (COMMANDS.includes(name) && command) command.call(this, args);
    else { this.print(`${this.s.term_unknown} ${name}`, 'err'); this.print(this.s.term_try_help, 'dim'); }
    this.cwdLabel.textContent = this.prompt();
    document.dispatchEvent(new CustomEvent('lab:command'));
  }

  cmd_help() {
    this.print(this.s.term_help, 'dim');
    for (const name of COMMANDS) this.print(`${name.padEnd(9)} ${this.s[`term_cmd_${name}`]}`);
  }

  cmd_now() { location.href=this.href(this.data.lang+'/now/'); }
  cmd_labs() {
    for(const lab of this.data.docs.filter(d=>d.experiment)) this.print('').append(this.linkTo(lab,lab.title));
    this.out.scrollTop=this.out.scrollHeight;
  }
  cmd_random() {
    const labs=this.data.docs.filter(d=>d.experiment);
    if(labs.length) location.href=this.href(labs[Math.floor(Math.random()*labs.length)].u);
  }
  cmd_pwd() {
    this.print(`~${this.cwd.length ? '/' + this.cwd.join('/') : ''}`);
  }

  cmd_clear() {
    this.out.replaceChildren();
  }

  cmd_history() {
    this.history.forEach((item, i) => this.print(`${String(i + 1).padStart(3)}  ${item}`));
  }

  list(node) {
    const row = el('p', 'cols');
    for (const child of node.c || []) row.append(this.linkTo(child, child.k === 'd' ? `${child.n}/` : child.n));
    if (!row.childNodes.length) row.append(el('span', 'dim', this.s.term_empty));
    this.out.append(row);
    this.out.scrollTop = this.out.scrollHeight;
  }

  cmd_ls(args) {
    const hit = this.find(args[0] || '.');
    if (!hit) return this.print(`${this.s.term_no_path} ${args[0]}`, 'err');
    if (hit.node.k === 'd') return this.list(hit.node);
    const row = el('p', 'cols');
    row.append(this.linkTo(hit.node, hit.node.n));
    this.out.append(row);
  }

  cmd_cd(args) {
    const hit = this.find(args[0] || '~');
    if (!hit) return this.print(`${this.s.term_no_path} ${args[0]}`, 'err');
    if (hit.node.k !== 'd') return this.print(`${this.s.term_not_dir} ${args[0]}`, 'err');
    this.cwd = hit.parts.map((name, i) => this.nodeAt(hit.parts.slice(0, i + 1)).n);
  }

  async loadText() {
    if (!this.loading) {
      this.loading = fetch(this.box.dataset.src.replace(/\.json$/, '-text.json')).then(async res => {
        if (!res.ok) throw Error(res.status);
        const bodies = await res.json();
        for (const doc of this.data.docs) doc.text ??= bodies[doc.u] || '';
        return true;
      }).catch(() => {
        this.loading = null;
        this.print(this.out.dataset.failed, 'err');
        return false;
      });
    }
    return this.loading;
  }
  async cmd_cat(args) {
    if (!args[0]) return this.print(`${this.s.term_need_arg} cat about.md`, 'err');
    const hit = this.find(args[0]);
    if (!hit) return this.print(`${this.s.term_no_path} ${args[0]}`, 'err');
    if (!hit.node.t && !await this.loadText()) return;
    const text = hit.node.t || this.data.docs.find(doc => doc.u === hit.node.u)?.text;
    if (text) this.print(text);
    if (hit.node.k === 'd' && (hit.node.c || []).length) { this.print(this.s.term_is_dir, 'dim'); this.list(hit.node); }
    const more = el('p', 'dim');
    more.append(this.linkTo(hit.node, `open ${hit.node.n}`));
    this.out.append(more);
    this.out.scrollTop = this.out.scrollHeight;
  }

  cmd_open(args) {
    const hit = args[0] ? this.find(args[0]) : { node: this.nodeAt(this.cwd) };
    const node = (hit && hit.node) || (args[0] && this.findAnywhere(args[0]));
    if (!node) return this.print(`${this.s.term_no_path} ${args[0]}`, 'err');
    this.print(`${this.s.term_opening} ${node.h || node.n}…`, 'dim');
    location.href = this.href(node.u);
  }

  async cmd_search(args) {
    if (!await this.loadText()) return;
    const words = args.join(' ').toLowerCase().split(/\s+/).filter(Boolean);
    if (!words.length) return this.print(`${this.s.term_need_arg} search wasm`, 'err');
    const scored = [];
    for (const doc of this.data.docs) {
      const title = doc.title.toLowerCase(), tags = doc.tags.join(' ').toLowerCase(), body = doc.text.toLowerCase();
      let score = 0;
      const all = words.every((w) => {
        const s = (title.includes(w) ? 5 : 0) + (tags.includes(w) ? 3 : 0) + (body.includes(w) ? 1 : 0);
        score += s;
        return s > 0;
      });
      if (all) scored.push({ doc, score });
    }
    if (!scored.length) return this.print(`${this.s.term_nothing} «${args.join(' ')}»`, 'dim');
    this.print(`${this.s.term_found} ${scored.length}`, 'dim');
    for (const { doc } of scored.sort((a, b) => b.score - a.score).slice(0, 8)) {
      const row = el('p');
      row.append(this.linkTo(doc, doc.title), el('span', 'dim', `  ${doc.kind}`));
      this.out.append(row);
    }
    this.out.scrollTop = this.out.scrollHeight;
  }

  cmd_theme(args) {
    if (args[0] && !THEMES.includes(args[0])) return this.print(`${this.s.term_bad_value} ${THEMES.join(', ')}`, 'err');
    if (args[0]) setTheme(args[0]);
    const names = { light: this.s.theme_light, dark: this.s.theme_dark, auto: this.s.theme_auto };
    this.print(`${this.s.term_theme_now} ${names[getTheme()]}`);
  }

  cmd_lang(args) {
    const langs = this.data.langs;
    if (!args[0]) return this.print(`${this.s.term_lang_now} ${this.data.lang}. ${this.s.term_bad_value} ${langs.join(', ')}`);
    if (!langs.includes(args[0])) return this.print(`${this.s.term_bad_value} ${langs.join(', ')}`, 'err');
    if (args[0] === this.data.lang) return this.print(`${this.s.term_lang_now} ${this.data.lang}`);
    save('lang', args[0]);
    const link = document.querySelector(`a[data-lang="${args[0]}"]`);     // та же страница на другом языке
    this.print(`${this.s.term_opening} ${args[0]}…`, 'dim');
    location.href = link ? link.href : this.href(`${args[0]}/`);
  }

  // сведения о сайте: слева знак-планер, справа факты, которые посчитала сборка
  cmd_neofetch() {
    const m = this.data.meta, s = this.s;
    const names = { light: s.theme_light, dark: s.theme_dark, auto: s.theme_auto };
    const facts = [[s.nf_pages, m.pages], [s.nf_size, m.kb], [s.nf_build, `${m.date}, ${m.rev}`], [s.nf_deps, '0'], [s.nf_third, '0'], [s.nf_theme, names[getTheme()]]];
    const block = el('div', 'nf');
    const mark = document.querySelector('[data-mark]');
    if (mark) {
      const copy = mark.cloneNode(true);
      copy.removeAttribute('data-mark');
      block.append(copy);
    }
    const list = el('div');
    list.append(el('p', 'nf-name', m.name));
    for (const [key, value] of facts) {
      const row = el('p');
      row.append(el('span', 'dim', `${key}: `), String(value));
      list.append(row);
    }
    block.append(list);
    this.out.append(block);
    this.out.scrollTop = this.out.scrollHeight;
  }

  // планеры на поле главной страницы
  cmd_life(args) {
    if (!document.querySelector('[data-gl][data-live]')) return this.print(this.s.term_life_none, 'dim');
    const count = Math.max(1, Math.min(20, parseInt(args[0], 10) || 5));
    document.dispatchEvent(new CustomEvent('lab:gliders', { detail: count }));
    this.print(`${this.s.term_life_ok} ${count}`);
  }

  // ── клавиатура ──
  onKey(e) {
    if (e.key === 'Enter') { e.preventDefault(); this.submit(); }
    else if (e.key === 'Tab' && !e.shiftKey && (this.input.value || this.options.length)) { e.preventDefault(); this.complete(); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); this.browse(-1); }
    else if (e.key === 'ArrowDown') { e.preventDefault(); this.browse(1); }
    else if (e.key === 'Escape' && this.options.length) { e.preventDefault(); e.stopPropagation(); this.hideOptions(); }
    else if (e.key.toLowerCase() === 'l' && e.ctrlKey) { e.preventDefault(); this.cmd_clear(); }
  }

  browse(step) {
    if (!this.history.length) return;
    if (this.cursor === this.history.length) this.draft = this.input.value;
    this.cursor = Math.max(0, Math.min(this.history.length, this.cursor + step));
    this.input.value = this.cursor === this.history.length ? this.draft : this.history[this.cursor];
    this.hideOptions();
  }

  // ── автодополнение ──
  // возвращает варианты: { value: что подставить вместо последнего слова, hint: пояснение }
  candidates(value) {
    const tokens = value.split(/\s+/);
    const last = tokens[tokens.length - 1];
    if (tokens.length === 1) {
      return COMMANDS.filter((c) => c.startsWith(last)).map((c) => ({ value: `${c} `, hint: this.s[`term_cmd_${c}`] }));
    }
    const name = tokens[0];
    if (name === 'theme') return THEMES.filter((t) => t.startsWith(last)).map((t) => ({ value: t, hint: '' }));
    if (name === 'lang') return this.data.langs.filter((l) => l.startsWith(last)).map((l) => ({ value: l, hint: '' }));
    if (!['ls', 'cd', 'cat', 'open'].includes(name)) return [];
    const cut = last.lastIndexOf('/') + 1;                       // «projects/li» → папка «projects/», начало имени «li»
    const dir = this.find(last.slice(0, cut) || '.');
    if (!dir) return [];
    return (dir.node.c || [])
      .filter((child) => child.n.startsWith(last.slice(cut)) && (name !== 'cd' || child.k === 'd'))
      .map((child) => ({ value: last.slice(0, cut) + child.n + (child.k === 'd' && name !== 'open' ? '/' : ''), hint: child.h || '' }));
  }

  complete() {
    if (this.options.length > 1) {                              // повторный Tab перебирает варианты
      this.pick((this.picked + 1) % this.options.length);
      return;
    }
    const value = this.input.value;
    const head = value.slice(0, value.length - value.split(/\s+/).pop().length);
    const found = this.candidates(value);
    if (!found.length) return;
    if (found.length === 1) { this.input.value = head + found[0].value; this.hideOptions(); return; }
    let common = found[0].value;                                // общее начало всех вариантов
    for (const f of found) while (!f.value.startsWith(common)) common = common.slice(0, -1);
    if (common.length > value.length - head.length) this.input.value = head + common;
    this.showOptions(found, head);
  }

  showOptions(found, head) {
    this.options = found;
    this.head = head;
    this.picked = -1;
    this.sugg.replaceChildren();
    found.forEach((item, i) => {
      const button = el('button');
      button.type = 'button';
      button.append(el('b', null, item.value.trim()), el('span', null, item.hint));
      button.addEventListener('click', () => { this.pick(i); this.hideOptions(); this.input.focus(); });
      this.sugg.append(button);
    });
    this.sugg.hidden = false;
  }

  pick(i) {
    this.picked = i;
    this.input.value = this.head + this.options[i].value;
    [...this.sugg.children].forEach((b, n) => b.classList.toggle('on', n === i));
  }

  hideOptions() {
    this.options = [];
    this.picked = -1;
    this.sugg.hidden = true;
    this.sugg.replaceChildren();
  }
}
