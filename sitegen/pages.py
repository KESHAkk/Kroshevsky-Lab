"""Шаблоны страниц: обычные функции Python, которые возвращают HTML.

Правило одно: любой текст из данных проходит через e() (html.escape). Готовый HTML приходит
только из md.render() и из других функций этого модуля.
"""
import html
from dataclasses import dataclass

from . import md, extras

SIZE_MARK = "@@HTML_KB@@"          # сюда сборка подставляет вес готовой страницы
SITE_KB, SITE_PAGES = "@@SITE_KB@@", "@@SITE_PAGES@@"   # а сюда вес и число страниц всего сайта
GLIDER = [(0, 1), (1, 2), (2, 0), (2, 1), (2, 2)]   # знак лаборатории: планер из «Жизни»


def e(text):
    return html.escape(str(text), quote=True)


@dataclass
class Ctx:
    """Всё, что шаблону нужно знать о странице, которую он рисует."""
    site: dict
    t: dict              # подписи интерфейса на языке страницы
    lang: str
    path: str            # путь внутри языка: "" для главной, "projects/" и т.д.
    root: str            # относительный путь к корню сайта: "../../"
    ver: str             # версия ассетов (хеш)
    stamp: dict          # дата и ревизия сборки
    plain_urls: bool     # дописывать index.html к ссылкам (для просмотра без веб-сервера)

    @property
    def assets(self):
        return f"{self.root}assets/{self.ver}/"

    def href(self, target):
        """Ссылка на путь от корня сайта, например "ru/projects/"."""
        if self.plain_urls and (target == "" or target.endswith("/")):
            target += "index.html"
        return (self.root + target) or "./"

    def page(self, path, lang=None):
        return self.href(f"{lang or self.lang}/{path}")

    def tr(self, value):
        """Достаёт текст на языке страницы из {"ru": …, "en": …}."""
        return value[self.lang] if isinstance(value, dict) else value

    def url(self, path=None, lang=None):
        """Абсолютный адрес: для canonical, Open Graph, sitemap и RSS."""
        return f"{self.site['site_url'].rstrip('/')}/{lang or self.lang}/{self.path if path is None else path}"


def csp(wasm=False):
    """Content-Security-Policy. Разрешение для WebAssembly получают только страницы с демо."""
    script = "script-src 'self'" + (" 'wasm-unsafe-eval'" if wasm else "")
    return "; ".join(["default-src 'none'", script, "style-src 'self'", "img-src 'self'", "font-src 'self'",
                      "connect-src 'self'", "worker-src 'self'", "base-uri 'self'", "form-action 'none'"])


def mark():
    cells = ""
    for r in range(3):
        for col in range(3):
            on = ' class="on"' if (r, col) in GLIDER else ""
            cells += f'<rect x="{col * 6}" y="{r * 6}" width="5" height="5" rx="1"{on}/>'
    return f'<svg class="mark" viewBox="0 0 17 17" width="18" height="18" aria-hidden="true" data-mark>{cells}</svg>'


def date_text(iso, lang):
    """2026-11-08 → «8 ноября 2026» или “8 November 2026”; 2026-11 → «ноябрь 2026»."""
    months = {
        "ru": ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"],
        "ru0": ["январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь"],
        "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
    }
    parts = [int(x) for x in iso.split("-")]
    if len(parts) == 2:
        return f"{months['ru0' if lang == 'ru' else 'en'][parts[1] - 1]} {parts[0]}"
    return f"{parts[2]} {months[lang][parts[1] - 1]} {parts[0]}"


def text_or_link(text, url):
    """Контакт или ссылка проекта: пока адреса нет, показываем только текст-заглушку."""
    if not url:
        return f'<span class="ph">{e(text)}</span>'
    return md.link(url, e(text))


def ph(text):
    """Заглушки из данных подсвечиваются, чтобы их было видно на странице."""
    s = str(text)
    if s.startswith("[") and s.endswith("]"):
        return f'<span class="ph">{e(s)}</span>'
    return e(s)


# ───────── общий каркас ─────────

def terminal(c, dialog=False):
    t = c.t
    chips = "".join(f'<button type="button" class="chip" data-term-cmd="{e(cmd)}">{e(cmd)}</button>'
                    for cmd in ("help", "ls", "labs", "open life-wasm", "neofetch", "life" if not dialog else "search wasm", "lang en" if c.lang == "ru" else "lang ru"))
    close = f'<button type="button" class="term-x" data-palette-close>{e(t["term_close"])}</button>' if dialog else ""
    return f"""<section class="term" id="terminal" data-terminal data-src="{e(c.assets)}data/{c.lang}.json" data-root="{e(c.root)}" aria-label="{e(t['term'])}">
  <div class="term-bar"><span>{e(t['term'])}</span><span class="term-cwd" data-term-cwd>lab:~</span>{close}</div>
  <div class="term-out" data-term-out data-failed="{e(t['term_failed'])}" role="log" aria-live="polite" tabindex="0"><p>{e(t['term_welcome'])}</p></div>
  <div class="term-sugg" data-term-sugg hidden></div>
  <div class="term-in">
    <label class="pr" for="term-input"><span class="vh">{e(t['term_input'])}</span><span aria-hidden="true">$</span></label>
    <input id="term-input" type="text" inputmode="text" enterkeyhint="go" autocomplete="off" autocapitalize="none" autocorrect="off" spellcheck="false" disabled data-term-input>
    <button type="button" class="key" data-term-tab disabled>Tab<span class="vh">: {e(t['term_tab'])}</span></button>
    <button type="button" class="key key-run" data-term-run disabled>{e(t['term_run'])}</button>
  </div>
  <div class="term-chips">{chips}</div>
  <p class="term-hint">{e(t['term_hint'])}</p>
  <noscript><p class="term-hint">{e(t['term_nojs'])}</p></noscript>
</section>"""


def header(c, current):
    t = c.t
    other = "en" if c.lang == "ru" else "ru"
    items = [("", t["nav_home"]), ("projects/", t["nav_projects"]), ("experiments/", t["experiments"]), ("journal/", t["nav_journal"]), ("now/", t["now"]), ("resume/", t["nav_resume"])]
    nav = ""
    for p, label in items:
        cur = ' aria-current="page"' if p == current else ""
        nav += f'<a href="{e(c.page(p))}"{cur}>{e(label)}</a>'
    return f"""<a class="skip" href="#main">{e(t['skip'])}</a>
<header class="bar">
  <div class="wrap bar-in">
    <a class="brand" href="{e(c.page(''))}">{mark()}{e(c.site['name'])}</a>
    <nav aria-label="{e(t['nav_label'])}">{nav}</nav>
    <div class="tools">
      <button type="button" class="tool tool-term" data-palette-open hidden>{e(t['term'])} <kbd>/</kbd></button>
      <a class="tool" href="{e(c.page(c.path, other))}" lang="{other}" hreflang="{other}" data-lang="{other}" aria-label="{e(t['other_lang_label'])}">{e(t['other_lang'])}</a>
      <button type="button" class="tool" data-theme-toggle hidden>{e(t['theme'])}</button>
    </div>
  </div>
</header>"""


def footer(c):
    t = c.t
    contacts = "".join(f"<li>{e(c.tr(x['label']))}: {text_or_link(c.tr(x['text']), x['url'])}</li>" for x in c.site["contacts"])
    return f"""<footer class="foot">
  <div class="wrap foot-in">
    <ul class="foot-contacts">{contacts}<li><a href="{e(c.href(f'{c.lang}/journal/feed.xml'))}">{e(t['rss'])}</a></li></ul>
    <p class="foot-note">{e(t['foot_source'])}</p>
  </div>
  <div class="statusbar">
    <ul class="wrap">
      <li>{e(t['foot_build'])} <time datetime="{e(c.stamp['date'])}">{e(c.stamp['date'])}</time>, {e(c.stamp['rev'])}</li>
      <li>{e(t['foot_page'])}: {SIZE_MARK} {e(t['foot_kb'])}</li>
      <li>{e(t['foot_third'])}</li>
      <li>{e(t['foot_offline'])}: <span data-sw-state data-none="{e(t['sw_none'])}" data-wait="{e(t['sw_wait'])}" data-ready="{e(t['sw_ready'])}">{e(t['sw_none'])}</span></li>
    </ul>
  </div>
</footer>"""


def layout(c, *, title, description, main, page, current, og_type="website", wasm=False, palette=True):
    """Каркас страницы. palette=False у главной: там терминал стоит прямо на странице."""
    t, site = c.t, c.site
    og = "og/" + c.path.split("/")[1] + ".png" if page == "project" else "og.png"
    full_title = site["name"] if not title else f"{title} · {site['name']}"
    alternates = "".join(f'<link rel="alternate" hreflang="{l}" href="{e(c.url(lang=l))}">' for l in site["langs"])
    alternates += f'<link rel="alternate" hreflang="x-default" href="{e(c.url(lang=site["default_lang"]))}">'
    dialog = f"""<dialog class="palette" data-palette aria-label="{e(t['term'])}">{terminal(c, dialog=True)}</dialog>""" if palette else ""
    strings = " ".join(f'data-t-{k.replace("_", "-")}="{e(t[k])}"' for k in ("theme", "theme_light", "theme_dark", "theme_auto", "theme_switch"))
    return f"""<!doctype html>
<html lang="{c.lang}" data-page="{e(page)}" data-root="{e(c.root)}" data-lang="{c.lang}" {strings}>
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{e(csp(wasm))}">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="same-origin">
<meta name="color-scheme" content="light dark">
<title>{e(full_title)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{e(c.url())}">
{alternates}
<meta property="og:type" content="{e(og_type)}">
<meta property="og:site_name" content="{e(site['name'])}">
<meta property="og:title" content="{e(full_title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{e(c.url())}">
<meta property="og:locale" content="{'ru_RU' if c.lang == 'ru' else 'en_US'}">
<meta property="og:locale:alternate" content="{'en_US' if c.lang == 'ru' else 'ru_RU'}">
<meta property="og:image" content="{e(site['site_url'].rstrip('/'))}/assets/{e(og)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(full_title)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="alternate" type="application/rss+xml" title="{e(site['name'])}: {e(t['journal'])}" href="{e(c.href(f'{c.lang}/journal/feed.xml'))}">
<link rel="icon" href="{e(c.root)}assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{e(c.assets)}css/site.css">
<script src="{e(c.assets)}js/theme-init.js"></script>
<script type="module" src="{e(c.assets)}js/main.js"></script>
</head>
<body>
{header(c, current)}
<main id="main">
{main}
</main>
{footer(c)}
{dialog}
</body>
</html>
"""


# ───────── кусочки страниц ─────────

def tag_list(c, tags):
    return "".join(f'<li>{e(c.tr(c.site["tags"].get(tag, tag)))}</li>' for tag in tags)


def badge(c, project):
    if project.get("demo"):
        return f'<span class="badge live"><i aria-hidden="true"></i>{e(c.t["demo"])}</span>'
    if project.get("placeholder"):
        return f'<span class="badge">{e(c.t["placeholder"])}</span>'
    return ""


PREVIEW = {
    **extras.previews(),
    "queue": '<svg class="pv" viewBox="0 0 180 60" preserveAspectRatio="xMinYMid meet" aria-hidden="true">' + "".join(
        f'<path class="{cls}" d="M{x+6} 1h8v8h-8zM{x} 15h20v20h-6v20h-8V35h-6z"/>'
        for x, cls in zip(range(0, 180, 40), ("pv-cur", "pv-on", "pv-on", "pv-dim", "pv-dim"))) + "</svg>",
    "life": '<svg class="pv" viewBox="0 0 180 60" preserveAspectRatio="xMinYMid meet" aria-hidden="true"><g class="pv-on">' + "".join(
        f'<rect x="{x * 10 + 1}" y="{y * 10 + 1}" width="8" height="8"/>' for x, y in
        [(1, 0), (2, 1), (0, 2), (1, 2), (2, 2), (6, 1), (7, 1), (6, 2), (7, 2), (10, 3), (11, 3), (12, 3), (15, 0), (16, 1), (14, 2), (15, 2), (16, 2), (5, 4), (6, 5), (4, 5), (7, 4), (5, 5)]) + "</g></svg>",
    # переписка из клеток: вопрос клиента справа, ответ консультанта слева, три точки «печатает»
    "chat": '<svg class="pv" viewBox="0 0 180 60" preserveAspectRatio="xMinYMid meet" aria-hidden="true">' + "".join(
        f'<path class="{cls}" d="' + "".join(f"M{x * 10 + 1} {y * 10 + 1}h8v8h-8z" for x in xs) + '"/>'
        for cls, y, xs in
        [("pv-dim", 0, range(9, 18)), ("pv-dim", 1, range(13, 18)), ("pv-on", 2, range(0, 12)), ("pv-on", 3, range(0, 9)),
         ("pv-on", 4, range(0, 5)), ("pv-cur", 5, (0, 2, 4))]) + "</svg>",
    "sort": '<svg class="pv" viewBox="0 0 180 60" preserveAspectRatio="xMinYMid meet" aria-hidden="true">' + "".join(
        f'<rect class="{"pv-on" if i < 7 else "pv-cur" if i == 7 else "pv-dim"}" x="{i * 10 + 1}" y="{60 - v * 3}" width="8" height="{v * 3}"/>'
        for i, v in enumerate([3, 5, 6, 8, 9, 11, 12, 17, 7, 14, 4, 16, 10, 18, 13, 15, 2, 19])) + "</svg>",
}


def project_card(c, p, big=False, heading="h3", searchable=False):
    title = c.tr(p["title"])
    # картинка берётся по демо проекта или по полю preview; под курсором оживают только картинки демо
    preview = PREVIEW.get(p.get("demo") or p.get("preview") or "", "") if big else ""
    if preview and p.get("demo") in ("life", "sort", "chat", "queue"):
        preview = preview.replace('class="pv"', f'class="pv" data-pv="{p["demo"]}"')
    filters = ""
    if searchable:
        text = " ".join([title, c.tr(p["summary"]), *p["stack"]]).lower()
        filters = f' data-tags="{e(" ".join(p["tags"]))}" data-text="{e(text)}"'
    return f"""<article class="card hue-{p['slug']}{' card-big' if big and preview else ''}"{filters}>
  <div class="card-top"><{heading} class="card-title"><a href="{e(c.page('projects/' + p['slug'] + '/'))}">{ph(title)}</a></{heading}>{badge(c, p)}</div>
  {preview}
  <p class="card-text">{ph(c.tr(p['summary']))}</p>
  <p class="card-meta">{e(', '.join(p['stack']))}</p>
</article>"""


def post_row(c, post, heading="h3"):
    m = post["meta"][c.lang]
    return f"""<article class="row">
  <time datetime="{e(post['date'])}">{e(date_text(post['date'], c.lang))}</time>
  <{heading} class="row-title"><a href="{e(c.page('journal/' + post['slug'] + '/'))}">{ph(m['title'])}</a></{heading}>
  <p class="row-text">{ph(m['summary'])}</p>
</article>"""


def crumbs(c, items):
    """Путь к странице: он же совпадает с путём в терминале."""
    home = c.page("")
    parts = [f'<a href="{e(home)}">lab</a>']
    for path, label in items[:-1]:
        parts.append(f'<a href="{e(c.page(path))}">{e(label)}</a>')
    parts.append(f'<span aria-current="page">{e(items[-1][1])}</span>')
    sep = '<span aria-hidden="true">/</span>'
    return f'<nav class="crumbs" aria-label="lab">{sep.join(parts)}</nav>'


def pager(c, base, prev_item, next_item, back_label, title_of, *, index=None):
    cell = lambda item, label, cls: (f'<a class="pager-{cls}" href="{e(c.page(base + item["slug"] + "/"))}"><span>{e(label)}</span>{ph(title_of(item))}</a>'
                                     if item else "<span></span>")
    return f"""<nav class="pager" aria-label="{e(back_label)}">{cell(prev_item, c.t['prev'], 'prev')}<a class="pager-all" href="{e(c.page(index or base))}">{e(back_label)}</a>{cell(next_item, c.t['next'], 'next')}</nav>"""


def cmd_label(c, command):
    """Над разделом стоит команда терминала, которая показывает то же самое. По нажатию она выполняется."""
    return (f'<button type="button" class="cmdline" data-run="{e(command)}" aria-label="{e(c.t["run_cmd"])} {e(command)}" disabled>'
            f'<span aria-hidden="true">$</span> {e(command)}</button>')


# ───────── страницы ─────────

def home(c, projects, posts, tints):
    t, site = c.t, c.site
    cards = "".join(project_card(c, p, big=True) for p in projects)
    rows = "".join(post_row(c, p) for p in posts[:3])
    main = f"""<section class="hero" data-hero>
  <div class="hero-grid" data-gl data-tints-light="{e(' '.join(tints['light']))}" data-tints-dark="{e(' '.join(tints['dark']))}" aria-hidden="true"><canvas></canvas></div>
  <div class="wrap hero-in">
    <h1 class="dot">{e(site['name'])}</h1>
    <div class="copy">
      <p class="lead">{e(c.tr(site['tagline']))}</p>
      <p>{ph(c.tr(site['author']))}. {e(c.tr(site['role']))}</p>
      <p>{ph(c.tr(site['about']))}</p>
      <p class="hint"><span class="hint-mouse">{e(t['hero_hint'])}</span><span class="hint-touch">{e(t['hero_hint_touch'])}</span></p>
    </div>
    {terminal(c)}
  </div>
</section>
<section class="wrap block" aria-labelledby="h-projects">
  {cmd_label(c, 'ls projects')}
  <div class="block-head"><h2 id="h-projects">{e(t['projects'])}</h2><a href="{e(c.page('projects/'))}">{e(t['all_projects'])}</a></div>
  <div class="cards cards-home">{cards}</div>
</section>
<section class="wrap block" aria-labelledby="h-journal">
  {cmd_label(c, 'ls journal')}
  <div class="block-head"><h2 id="h-journal">{e(t['journal'])}</h2><a href="{e(c.page('journal/'))}">{e(t['all_posts'])}</a></div>
  <div class="rows">{rows}</div>
</section>
<section class="wrap block block-site" aria-labelledby="h-site">
  {cmd_label(c, 'neofetch')}
  <h2 id="h-site">{e(t['site_head'])}</h2>
  <p class="site-text">{e(t['site_text'].format(pages=SITE_PAGES, kb=SITE_KB))}</p>
</section>"""
    return layout(c, title="", description=c.tr(site["description"]), main=main, page="home", current="", palette=False)


def projects_index(c, projects):
    t = c.t
    used = [tag for tag in c.site["tags"] if any(tag in p["tags"] for p in projects)]
    tags = f'<button type="button" class="chip" data-tag="" aria-pressed="true">{e(t["filter_all"])}</button>' + "".join(
        f'<button type="button" class="chip" data-tag="{e(tag)}" aria-pressed="false">{e(c.tr(c.site["tags"][tag]))}</button>' for tag in used)
    cards = "".join(f"<li>{project_card(c, p, big=True, heading='h2', searchable=True)}</li>" for p in projects)
    main = f"""<div class="wrap page">
  {crumbs(c, [('projects/', t['projects'])])}
  <h1>{e(t['projects'])}</h1>
  <p class="lead">{e(t['projects_lead'])}</p>
  <div class="filter" data-filter data-count="{e(t['filter_count'])}" hidden>
    <label class="field"><span>{e(t['filter_search'])}</span><input type="search" id="project-search" autocomplete="off" spellcheck="false" data-filter-q></label>
    <div class="filter-tags" role="group" aria-label="{e(t['filter_tags'])}">{tags}</div>
    <p class="filter-count" data-filter-count role="status"></p>
  </div>
  <ul class="cards cards-list" data-filter-list>{cards}</ul>
  <p class="filter-none" data-filter-none hidden>{e(t['filter_none'])} <button type="button" class="linklike" data-filter-reset>{e(t['filter_reset'])}</button></p>
</div>"""
    return layout(c, title=t["projects"], description=t["projects_lead"], main=main, page="projects", current="projects/")


def demo_block(c, name):
    t = c.t
    if name in extras.ICONS or name == "chat":
        return extras.block(c, name)
    if name == "queue":
        ru = c.lang == "ru"
        names = "АБВГДЕ" if ru else "ABCDEF"
        rows = "".join(f'<div data-place><b>{i}</b><svg viewBox="0 0 100 1" preserveAspectRatio="none" aria-hidden="true"><rect width="0" height="1"/></svg><span>—</span></div>' for i in range(1, 7))
        return f"""<section id="demo" class="demo" data-demo="queue" data-queue="{names}" aria-labelledby="h-demo">
  <h2 id="h-demo">{'Какое место достанется А?' if ru else 'Where will A land?'}</h2>
  <p>{'Шесть студентов разыгрывают шесть мест. Меняй бонус А и следи за тем, как часто ему выпадает каждое место. У остальных вес всегда равен 1.' if ru else 'Six students draw six places. Change A’s bonus to see how often A gets each place. Everyone else has weight 1.'}</p>
  <div class="demo-ctl">
    <label class="field">{'Бонус А' if ru else 'Bonus for A'}<select disabled><option value="1">×1</option><option value="2" selected>×2</option><option value="3">×3</option></select></label>
    <button type="button" class="btn" value="1" disabled>{'Одна жеребьёвка' if ru else 'Draw once'}</button>
    <button type="button" class="btn btn-main" value="10000" disabled>{'10 000 жеребьёвок' if ru else 'Run 10,000 draws'}</button>
  </div>
  <dl class="demo-read" aria-live="polite">
    <div><dt>{'Шанс А на первое место' if ru else 'Chance of A going first'}</dt><dd data-odds>—</dd></div>
    <div><dt>{'Последняя очередь' if ru else 'Last draw'}</dt><dd data-order>—</dd></div>
  </dl>
  <div><p class="demo-msg">{'Место А · число жеребьёвок' if ru else 'A’s position · draws'} <strong data-count>—</strong></p>{rows}</div>
  <p class="demo-msg" data-demo-msg data-failed="{e(t['demo_failed'])}">{'Для симуляции нужен JavaScript.' if ru else 'Enable JavaScript to simulate the draw.'}</p>
</section>"""
    head = f'<h2 id="h-demo">{e(t["live_demo"])}</h2>'
    msg = f'<p class="demo-msg" data-demo-msg data-failed="{e(t["demo_failed"])}">{e(t["demo_loading"])}</p><noscript><p class="demo-msg">{e(t["demo_nojs"])}</p></noscript>'
    common = f"""<button type="button" class="btn btn-main" data-act="toggle" data-play="{e(t['demo_play'])}" data-pause="{e(t['demo_pause'])}" disabled>{e(t['demo_play'])}</button>
      <button type="button" class="btn" data-act="step" disabled>{e(t['demo_step'])}</button>"""
    speed = f'<label class="field field-range"><span>{e(t["demo_speed"])}</span><input type="range" min="1" max="60" value="{{v}}" data-speed disabled></label>'
    if name == "life":
        return f"""<section id="demo" class="demo" data-demo="life" data-wasm="{e(c.assets)}wasm/life.wasm" aria-labelledby="h-demo">
  {head}
  <canvas class="demo-canvas demo-life" width="640" height="400" role="img" aria-label="{e(t['life_canvas'])}"></canvas>
  <div class="demo-ctl">
    {common}
      <button type="button" class="btn" data-act="random" disabled>{e(t['demo_random'])}</button>
      <button type="button" class="btn" data-act="gliders" disabled>{e(t['demo_gliders'])}</button>
      <button type="button" class="btn" data-act="gun" disabled>{e(t['demo_gun'])}</button>
      <button type="button" class="btn" data-act="clear" disabled>{e(t['demo_clear'])}</button>
      {speed.format(v=12)}
  </div>
  <dl class="demo-read"><div><dt>{e(t['demo_gen'])}</dt><dd data-out="gen">0</dd></div><div><dt>{e(t['demo_alive'])}</dt><dd data-out="alive">0</dd></div></dl>
  {msg}
</section>"""
    algos = "".join(f'<option value="{i}">{e(t["algo_" + key])}</option>' for i, key in enumerate(("bubble", "insertion", "selection", "shell", "quick")))
    return f"""<section id="demo" class="demo" data-demo="sort" data-wasm="{e(c.assets)}wasm/sort.wasm" data-names="{e('|'.join(t['algo_' + k] for k in ('bubble', 'insertion', 'selection', 'shell', 'quick')))}" aria-labelledby="h-demo">
  {head}
  <canvas class="demo-canvas demo-sort" width="640" height="300" role="img" aria-label="{e(t['sort_canvas'])}"></canvas>
  <div class="demo-ctl">
    {common}
      <button type="button" class="btn" data-act="shuffle" disabled>{e(t['demo_shuffle'])}</button>
      <button type="button" class="btn" data-act="race" data-on="{e(t['demo_race_stop'])}" data-off="{e(t['demo_race'])}" aria-pressed="false" disabled>{e(t['demo_race'])}</button>
      <label class="field"><span>{e(t['demo_algo'])}</span><select data-algo disabled>{algos}</select></label>
      <label class="field field-range"><span>{e(t['demo_size'])}</span><input type="range" min="8" max="128" value="48" data-size disabled></label>
      {speed.format(v=20)}
  </div>
  <dl class="demo-read"><div><dt>{e(t['demo_cmp'])}</dt><dd data-out="cmp">0</dd></div><div><dt>{e(t['demo_swaps'])}</dt><dd data-out="swaps">0</dd></div><div><dt>{e(t['demo_done'])}</dt><dd data-out="done">—</dd></div></dl>
  <table class="race" data-race hidden><thead><tr><th scope="col">{e(t['demo_algo'])}</th><th scope="col">{e(t['demo_cmp'])}</th><th scope="col">{e(t['demo_swaps'])}</th><th scope="col">{e(t['demo_place'])}</th></tr></thead><tbody></tbody></table>
  {msg}
</section>"""


def queue_figures(c, body):
    ru = c.lang == "ru"
    names = "ААБВГДЕ" if ru else "AABCDEF"
    tickets = "".join(f"<span>{letter}</span>" for letter in names)
    probability = f"""<figure class="formula">
      <div class="tickets" aria-hidden="true">{tickets}</div>
      <math display="block"><mi>P</mi><mo>(</mo><mi>A</mi><mo>)</mo><mo>=</mo>
        <mfrac><mn>2</mn><mrow><mn>2</mn><mo>+</mo><mn>5</mn></mrow></mfrac>
        <mo>=</mo><mfrac><mn>2</mn><mn>7</mn></mfrac><mo>≈</mo><mn>{'28,6' if ru else '28.6'}</mn><mo>%</mo></math>
      <figcaption>{'Первое место · два билета А из семи' if ru else 'First place · A holds two of seven tickets'}</figcaption>
    </figure>"""
    waiting = f"""<figure class="formula">
      <math display="block"><mi>T</mi><mo>=</mo><mfrac>
        <mrow><mo>−</mo><mi>ln</mi><mo>(</mo><mn>1</mn><mo>−</mo><mi>u</mi><mo>)</mo></mrow><mi>w</mi></mfrac></math>
      <figcaption>{'При u = 0,5 удвоение веса сокращает время вдвое' if ru else 'At u = 0.5, doubling the weight halves the waiting time'}</figcaption>
      <div class="times"><span>×1</span><i></i><span>{'0,693' if ru else '0.693'}</span>
      <span>×2</span><i></i><span>{'0,347' if ru else '0.347'}</span></div>
    </figure>"""
    for key, figure in (("probability", probability), ("waiting", waiting)):
        body = body.replace(f'<pre tabindex="0" data-lang="figure"><code>{key}</code></pre>', figure)
    return body.replace('<h2 id="что-изменилось-за-1-000-семестров">', '<h2 id="results">').replace('<h2 id="results-from-1-000-semesters">', '<h2 id="results">')


def queue_screens(c):
    ru = c.lang == "ru"
    captions = [
        ("schedule", "Расписание и запись на защиту" if ru else "Schedule and lab sign-up"),
        ("queue", "Место в очереди после жеребьёвки" if ru else "Queue position after the draw"),
    ]
    figures = ""
    for name, caption in captions:
        url = f"{e(c.assets)}krow/{name}.webp"
        figures += f"""<figure><a href="{url}"><img src="{url}" width="780" height="1492" alt="{caption}"></a>
          <figcaption>{caption}</figcaption></figure>"""
    return f"""<section class="screens"><h2>{'Krow в Telegram' if ru else 'Krow in Telegram'}</h2>
      <p class="demo-msg">{'Экраны мини-приложения с тестовыми данными' if ru else 'Mini App screens with sample data'}</p>
      <div>{figures}</div></section>"""


def project_page(c, p, prev_item, next_item):
    t = c.t
    section = "experiments" if p.get("experiment") else "projects"
    index = section + "/"
    title = c.tr(p["title"])
    links = "".join(f"<li>{e(c.tr(x['label']))}: {text_or_link(c.tr(x['text']), x['url'])}</li>" for x in p.get("links", []))
    body = p['html'][c.lang]
    screens = ""
    if p.get("demo") == "queue":
        body = queue_figures(c, body)
        screens = queue_screens(c)
    main = f"""<article class="wrap page hue-{p['slug']}">
  {crumbs(c, [(index, t[section]), ('', p['slug'])])}
  <div class="page-head"><h1>{ph(title)}</h1>{badge(c, p)}</div>
  <p class="lead">{ph(c.tr(p['summary']))}</p>
  <dl class="facts-dl">
    <div><dt>{e(t['date'])}</dt><dd><time datetime="{e(p['date'])}">{e(date_text(p['date'], c.lang))}</time></dd></div>
    <div><dt>{e(t['stack'])}</dt><dd>{e(', '.join(p['stack']))}</dd></div>
    <div><dt>{e(t['tags'])}</dt><dd><ul class="tags">{tag_list(c, p['tags'])}</ul></dd></div>
  </dl>
  {('<nav class="flow" aria-label="Krow"><a href="#demo">Демо</a><a href="#arch">Архитектура</a><a href="#comparison">Сравнение за семестр</a><a href="#results">Результаты</a></nav>' if c.lang == 'ru' else '<nav class="flow" aria-label="Krow"><a href="#demo">Demo</a><a href="#arch">Architecture</a><a href="#comparison">Semester comparison</a><a href="#results">Results</a></nav>') if screens else ""}
  {screens}
  {demo_block(c, p['demo']) if p.get('demo') else ''}
  {extras.architecture(c) if p.get("demo") == "queue" else ""}
  <div class="prose">{body}</div>
  {f'<h2>{e(t["links"])}</h2><ul class="plain">{links}</ul>' if links else ''}
  {pager(c, 'projects/', prev_item, next_item, t['back_' + section], lambda x: c.tr(x['title']), index=index)}
</article>"""
    return layout(c, title=title, description=c.tr(p["summary"]), main=main, page="project", current=index, og_type="article", wasm=p.get("demo") in ("life", "sort"))


def journal_index(c, posts):
    t = c.t
    rows = "".join(post_row(c, p, heading="h2") for p in posts)
    main = f"""<div class="wrap page">
  {crumbs(c, [('journal/', t['nav_journal'])])}
  <h1>{e(t['journal'])}</h1>
  <p class="lead">{e(t['journal_lead'])} <a href="{e(c.href(f'{c.lang}/journal/feed.xml'))}">{e(t['rss'])}</a></p>
  <div class="rows">{rows}</div>
</div>"""
    return layout(c, title=t["journal"], description=t["journal_lead"], main=main, page="journal", current="journal/")


def post_page(c, post, prev_item, next_item):
    t = c.t
    m = post["meta"][c.lang]
    main = f"""<article class="wrap page page-narrow">
  {crumbs(c, [('journal/', t['nav_journal']), ('', post['slug'])])}
  <h1>{ph(m['title'])}</h1>
  <p class="post-meta">{e(t['published'])} <time datetime="{e(post['date'])}">{e(date_text(post['date'], c.lang))}</time></p>
  <ul class="tags">{tag_list(c, post['tags'])}</ul>
  <div class="prose">{post['html'][c.lang]}</div>
  {pager(c, 'journal/', prev_item, next_item, t['back_journal'], lambda x: x['meta'][c.lang]['title'])}
</article>"""
    return layout(c, title=m["title"], description=m["summary"], main=main, page="post", current="journal/", og_type="article")


def more(c, experiments, now):
    key = c.path.rstrip("/")
    title = c.t[key]
    if key == "experiments":
        lead = "Меняй параметры, проверяй гипотезы и делись ссылкой на опыт." if c.lang == "ru" else "Change the inputs, test a hypothesis and share the experiment."
        cards = "".join(f"<li>{project_card(c, p, big=True, heading='h2')}</li>" for p in experiments)
        body = f'<p class="lead">{lead}</p><ul class="cards cards-list">{cards}</ul>'
    else:
        lead = "Учёба, проекты и рабочие инструменты" if c.lang == "ru" else "Studies, projects and tools"
        nav = "".join(f'<a href="#{slug}">{e(label)}</a>' for slug, label, _ in now)
        body = f'<nav class="flow" aria-label="{e(title)}">{nav}</nav>' + "".join(
            f'<section class="prose"><h2 id="{slug}">{e(label)}</h2>{md.render(body)}</section>' for slug,label,body in now)
    main = f'<div class="wrap page">{crumbs(c, [(c.path, title)])}<h1>{e(title)}</h1>{body}</div>'
    return layout(c,title=title,description=lead,main=main,page=key,current=c.path)


def resume_body(c, resume, projects):
    t, site = c.t, c.site
    contacts = "".join(f"<li><span>{e(c.tr(x['label']))}</span> {text_or_link(c.tr(x['text']), x['url'])}</li>" for x in site["contacts"])
    sections = ""
    for s in resume["sections"]:
        items = "".join(f"""<div class="cv-item"><h3>{ph(c.tr(i['title']))}</h3>{f'<p class="cv-period">{ph(c.tr(i["period"]))}</p>' if i.get('period') else ''}<p>{ph(c.tr(i['text']))}</p></div>""" for i in s["items"])
        sections += f'<section class="cv-sec"><h2>{e(c.tr(s["title"]))}</h2>{items}</section>'
    plist = "".join(f"""<div class="cv-item"><h3>{ph(c.tr(p['title']))}</h3><p class="cv-period">{e(', '.join(p['stack']))}</p><p>{ph(c.tr(p['summary']))}</p></div>""" for p in projects)
    return f"""<header class="cv-head">
    <h1>{ph(c.tr(site['author']))}</h1>
    <p class="cv-role">{ph(c.tr(resume['headline']))}</p>
    <ul class="cv-contacts" aria-label="{e(t['contacts'])}">{contacts}</ul>
  </header>
  <p class="cv-summary">{ph(c.tr(resume['summary']))}</p>
  {sections}
  <section class="cv-sec"><h2>{e(t['projects'])}</h2>{plist}</section>"""


def resume_page(c, resume, projects):
    t = c.t
    main = f"""<div class="wrap page page-narrow cv">
  {crumbs(c, [('resume/', t['nav_resume'])])}
  <p class="cv-actions"><a class="btn" href="{e(c.page('resume/print/'))}">{e(t['resume_print'])}</a></p>
  {resume_body(c, resume, projects)}
</div>"""
    return layout(c, title=t["resume"], description=f"{t['resume']}: {c.tr(c.site['author'])}", main=main, page="resume", current="resume/")


def resume_print(c, resume, projects):
    """Отдельная страница под печать и «Сохранить как PDF»: без шапки, меню и скриптов сайта."""
    t = c.t
    return f"""<!doctype html>
<html lang="{c.lang}" data-page="print">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{e(csp())}">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="same-origin">
<meta name="robots" content="noindex">
<title>{e(t['resume'])} · {e(c.tr(c.site['author']))}</title>
<meta name="description" content="{e(t['resume_print'])}">
<link rel="canonical" href="{e(c.url('resume/'))}">
<link rel="icon" href="{e(c.root)}assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{e(c.assets)}css/print.css">
<script type="module" src="{e(c.assets)}js/print.js"></script>
</head>
<body>
<p class="print-bar"><a href="{e(c.page('resume/'))}">{e(t['resume_back'])}</a><button type="button" data-print hidden>{e(t['print'])}</button><span>{e(t['print_hint'])}</span></p>
<main class="cv sheet">
  {resume_body(c, resume, projects)}
  <p class="cv-foot">{e(c.site['name'])} · {e(c.url('resume/'))}</p>
</main>
</body>
</html>
"""


def not_found(site, i18n, ver, base_path, index=""):
    """Одна страница 404 на оба языка. GitHub Pages отдаёт её по любому адресу,
    поэтому относительные ссылки здесь считаются от <base>, а не от адреса страницы."""
    blocks = "".join(f"""<section lang="{lang}"><h{1 if n == 0 else 2}>{e(i18n[lang]['e404_title'])}</h{1 if n == 0 else 2}><p>{e(i18n[lang]['e404_text'])} {e(i18n[lang]['e404_hint'])}</p><p><a class="btn btn-main" href="{lang}/{index}">{e(i18n[lang]['e404_home'])}</a></p></section>"""
                     for n, lang in enumerate(site["langs"]))
    d = site["default_lang"]
    return f"""<!doctype html>
<html lang="{d}" data-page="404">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{e(csp())}">
<base href="{e(base_path)}/">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="same-origin">
<meta name="robots" content="noindex">
<meta name="color-scheme" content="light dark">
<title>404 · {e(site['name'])}</title>
<meta name="description" content="{e(i18n[d]['e404_title'])}">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="assets/{ver}/css/site.css">
<script src="assets/{ver}/js/theme-init.js"></script>
<script type="module" src="assets/{ver}/js/e404.js"></script>
</head>
<body>
<header class="bar"><div class="wrap bar-in"><a class="brand" href="{d}/{index}">{mark()}{e(site['name'])}</a></div></header>
<main id="main" class="wrap page e404">
  <button type="button" class="e404-life" data-e404 aria-label="404" hidden><canvas width="460" height="160"></canvas></button>
  {blocks}
</main>
</body>
</html>
"""


def redirect(site, i18n, ver, index=""):
    """Корень сайта: отправляет на язык по умолчанию. Скрипт успевает раньше и учитывает прошлый выбор языка."""
    d = site["default_lang"]
    links = " · ".join(f'<a href="{lang}/{index}" lang="{lang}" hreflang="{lang}">{e(i18n[lang]["lang_name"])}</a>' for lang in site["langs"])
    return f"""<!doctype html>
<html lang="{d}">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{e(csp())}">
<meta http-equiv="refresh" content="0; url={d}/{index}">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<meta name="color-scheme" content="light dark">
<title>{e(site['name'])}</title>
<meta name="description" content="{e(site['description'][d])}">
<link rel="canonical" href="{e(site['site_url'].rstrip('/'))}/{d}/">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="assets/{ver}/css/site.css">
<script src="assets/{ver}/js/lang-redirect.js" data-langs="{e(' '.join(site['langs']))}" data-default="{d}" data-index="{index}"></script>
</head>
<body>
<main id="main" class="wrap page"><h1>{e(site['name'])}</h1><p>{e(i18n[d]['redirect'])}</p><p>{links}</p></main>
</body>
</html>
"""
