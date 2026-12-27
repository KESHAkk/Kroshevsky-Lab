"""Сборка сайта: читает content/, пишет готовый сайт в dist/.

Порядок: данные → проверка → ассеты (у них общий хеш-версия) → страницы обоих языков →
поисковый индекс и данные терминала → sitemap, RSS, robots → service worker.
"""
import argparse
import datetime
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
from email.utils import format_datetime
from urllib.parse import urlparse
from xml.sax.saxutils import escape as x

from . import lab, md, pages, png, extras

ROOT = pathlib.Path(__file__).resolve().parent.parent
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]*$")
CSS_ORDER = ["base.css", "layout.css", "components.css", "terminal.css", "pages.css"]   # склеиваются в один site.css


class BuildError(Exception):
    """Ошибка в данных: сборка останавливается с понятным сообщением."""


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        raise BuildError(f"{path}: ошибка JSON: {err}") from err


def need(cond, message):
    if not cond:
        raise BuildError(message)


def both(value, langs, where):
    need(isinstance(value, dict) and all(isinstance(value.get(l), str) and value[l].strip() for l in langs), f"{where}: нужен текст на всех языках {langs}")


# ───────── данные ─────────

def load(content):
    site = read_json(content / "site.json")
    i18n = read_json(content / "i18n.json")
    langs = site["langs"]
    need(site["default_lang"] in langs, "site.json: default_lang должен быть в списке langs")
    need(urlparse(site["site_url"]).scheme in ("http", "https"), "site.json: site_url должен начинаться с http:// или https://")
    for key in ("author", "role", "about", "tagline", "description"):
        both(site[key], langs, f"site.json: {key}")
    for tag in site["tags"]:
        need(SLUG.match(tag), f"site.json: тег {tag!r}: только латиница, цифры и дефис")
    keys = set(i18n[langs[0]])
    for l in langs:
        need(set(i18n[l]) == keys, f"i18n.json: набор ключей в {l} отличается: {sorted(set(i18n[l]) ^ keys)}")

    projects = []
    for d in sorted(p for p in (content / "projects").iterdir() if p.is_dir()):
        need(SLUG.match(d.name), f"projects/{d.name}: имя папки — только латиница, цифры и дефис")
        meta = read_json(d / "meta.json")
        both(meta["title"], langs, f"{d.name}: title")
        both(meta["summary"], langs, f"{d.name}: summary")
        need(re.match(r"^\d{4}-\d{2}(-\d{2})?$", meta["date"]), f"{d.name}: date в виде 2026-11 или 2026-11-08")
        need(meta.get("demo") in (None, *extras.LABELS), f"{d.name}: неизвестное демо")
        need(meta.get("preview") in (None, "chat", "queue"), f"{d.name}: preview может быть chat, queue или отсутствовать")
        need(isinstance(meta.get("hue", 0), int) and 0 <= meta.get("hue", 0) < 360, f"{d.name}: hue — целое число от 0 до 359 (угол на цветовом круге)")
        for tag in meta["tags"]:
            need(SLUG.match(tag), f"{d.name}: тег {tag!r}: только латиница, цифры и дефис")
        meta.update(slug=d.name, html={}, text={})
        for l in langs:
            need((d / f"{l}.md").exists(), f"{d.name}: нет файла {l}.md")
            body = (d / f"{l}.md").read_text(encoding="utf-8")
            meta["html"][l], meta["text"][l] = render(body, f"projects/{d.name}/{l}.md"), md.plain(body)
        projects.append(meta)
    projects.sort(key=lambda p: (p.get("order", 99), p["slug"]))

    posts = []
    for d in sorted(p for p in (content / "journal").iterdir() if p.is_dir()):
        m = re.match(r"^(\d{4}-\d{2}-\d{2})-([a-z0-9][a-z0-9-]*)$", d.name)
        need(m, f"journal/{d.name}: имя папки в виде 2026-11-08-nazvanie")
        post = {"slug": d.name, "date": m.group(1), "meta": {}, "html": {}, "text": {}, "tags": []}
        datetime.date.fromisoformat(post["date"])
        for l in langs:
            need((d / f"{l}.md").exists(), f"{d.name}: нет файла {l}.md")
            try:
                head, body = md.front_matter((d / f"{l}.md").read_text(encoding="utf-8"))
            except md.MarkdownError as err:
                raise BuildError(f"journal/{d.name}/{l}.md: {err}") from err
            for key in ("title", "summary"):
                need(head.get(key), f"journal/{d.name}/{l}.md: в шапке нет поля {key}")
            post["meta"][l] = head
            post["tags"] = [t.strip() for t in head.get("tags", "").split(",") if t.strip()]
            post["html"][l], post["text"][l] = render(body, f"journal/{d.name}/{l}.md"), md.plain(body)
        for tag in post["tags"]:
            need(SLUG.match(tag), f"{d.name}: тег {tag!r}: только латиница, цифры и дефис")
        posts.append(post)
    posts.sort(key=lambda p: p["slug"], reverse=True)       # новые сверху

    resume = read_json(content / "resume.json")
    return site, i18n, projects, posts, resume


def render(body, where):
    try:
        return md.render(body)
    except md.MarkdownError as err:
        raise BuildError(f"{where}: {err}") from err


# ───────── ассеты ─────────

def tokens_css(theme):
    """CSS-переменные обеих тем из theme.json. Тёмная тема включается системной настройкой
    или явным выбором (data-theme на <html>), поэтому её блок повторён дважды."""
    block = lambda t: "".join(f"--{k}:{v};" for k, v in t.items())
    return (f":root{{color-scheme:light;{block(theme['light'])}}}\n"
            f"@media (prefers-color-scheme:dark){{:root:not([data-theme=\"light\"]){{color-scheme:dark;{block(theme['dark'])}}}}}\n"
            f":root[data-theme=\"dark\"]{{color-scheme:dark;{block(theme['dark'])}}}\n")


def hues_css(projects):
    """У каждого проекта свой цвет: класс hue-<папка> задаёт переменную --hue для обеих тем."""
    out = ""
    for p in projects:
        if "hue" in p:
            light, dark = lab.color(p["hue"], "light"), lab.color(p["hue"], "dark")
            out += (f".hue-{p['slug']}{{--hue:{light}}}\n"
                    f"@media (prefers-color-scheme:dark){{:root:not([data-theme=\"light\"]) .hue-{p['slug']}{{--hue:{dark}}}}}\n"
                    f":root[data-theme=\"dark\"] .hue-{p['slug']}{{--hue:{dark}}}\n")
    return out


def collect_assets(static, theme, projects):
    """Возвращает {путь внутри assets/<версия>/: байты}. CSS склеивается в один файл."""
    files = {}
    css = tokens_css(theme) + hues_css(projects) + "".join((static / "css" / name).read_text(encoding="utf-8") for name in CSS_ORDER)
    files["css/site.css"] = css.encode("utf-8")
    files["css/print.css"] = (static / "css" / "print.css").read_bytes()
    for p in sorted((static / "krow").glob("*.webp")):
        files[f"krow/{p.name}"] = p.read_bytes()
    for p in sorted((static / "js").glob("*.js")):
        source = p.read_bytes()
        files[f"js/{p.name}"] = re.sub(rb"^(?://[^\n]*\n)+", b"", source)
    for p in sorted((static / "wasm").glob("*.wasm")) if (static / "wasm").exists() else []:
        files[f"wasm/{p.name}"] = p.read_bytes()
    return files


def site_data(site, i18n, lang, projects, experiments, posts, plain_urls, stamp):
    """Данные для терминала и поиска на одном языке: подписи, дерево «файлов», поисковый индекс."""
    t = i18n[lang]
    tr = lambda v: v[lang]
    labels = lambda tags: [tr(site["tags"][tag]) if tag in site["tags"] else tag for tag in tags]
    cut = lambda s, n=3000: s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "…"
    about = f"{tr(site['author'])}. {tr(site['role'])} {tr(site['about'])}"
    tree = {"n": "", "k": "d", "u": f"{lang}/", "c": [
        {"n": "about.md", "k": "f", "u": f"{lang}/", "h": t["nav_home"], "t": about},
        {"n": "projects", "k": "d", "u": f"{lang}/projects/", "h": t["projects"], "c": [
            {"n": p["slug"], "k": "d", "u": f"{lang}/projects/{p['slug']}/", "h": tr(p["title"]), "demo": bool(p.get("demo")),
             "c": []} for p in projects]},
        {"n": "journal", "k": "d", "u": f"{lang}/journal/", "h": t["journal"], "c": [
            {"n": f"{p['slug']}.md", "k": "f", "u": f"{lang}/journal/{p['slug']}/", "h": p["meta"][lang]["title"]} for p in posts]},
        {"n": "experiments", "k": "d", "u": f"{lang}/experiments/", "h": t["experiments"], "c": [
            {"n": p["slug"], "k": "f", "u": f"{lang}/projects/{p['slug']}/", "h": tr(p["title"])} for p in experiments]},
        {"n": "now.md", "k": "f", "u": f"{lang}/now/", "h": t["now"]},
        {"n": "resume.md", "k": "f", "u": f"{lang}/resume/", "h": t["resume"], "t": f"{t['resume']}: {tr(site['author'])}. {tr(site['role'])}"},
    ]}
    docs = [{"u": f"{lang}/", "title": site["name"], "kind": t["nav_home"], "tags": [], "text": about},
            {"u": f"{lang}/resume/", "title": t["resume"], "kind": t["resume"], "tags": [], "text": tr(site["role"])}]
    for section, items in (("projects", projects), ("experiments", experiments)):
        docs += [{"u": f"{lang}/projects/{p['slug']}/", "title": tr(p["title"]), "kind": t[section],
                  "experiment": section == "experiments", "tags": p["tags"] + labels(p["tags"]) + p["stack"],
                  "text": cut(f"{tr(p['summary'])} {p['text'][lang]}", 3000)} for p in items]
    docs += [{"u": f"{lang}/journal/{p['slug']}/", "title": p["meta"][lang]["title"], "kind": t["journal"], "tags": p["tags"] + labels(p["tags"]),
              "text": cut(f"{p['meta'][lang]['summary']} {p['text'][lang]}", 3000)} for p in posts]
    docs += [{"u": f"{lang}/{key}/", "title": t[key], "kind": t[key], "tags": [], "text": t[key]} for key in ("experiments", "now")]
    strings = {k: v for k, v in t.items() if k.startswith(("term_", "theme", "nf_"))}
    meta = {"name": site["name"], "date": stamp["date"], "rev": stamp["rev"], "pages": pages.SITE_PAGES, "kb": f"{pages.SITE_KB} {t['foot_kb']}"}
    return {"lang": lang, "langs": site["langs"], "plain": plain_urls, "strings": strings, "meta": meta, "tree": tree, "docs": docs}


# ───────── ленты ─────────

def sitemap(site, entries):
    """entries: [(путь внутри языка, дата или None)]. У каждой страницы перечислены языковые версии."""
    base = site["site_url"].rstrip("/")
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for path, date in entries:
        for lang in site["langs"]:
            alts = "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{x(f"{base}/{l}/{path}")}"/>' for l in site["langs"])
            mod = f"<lastmod>{date}</lastmod>" if date else ""
            out.append(f"<url><loc>{x(f'{base}/{lang}/{path}')}</loc>{mod}{alts}</url>")
    out.append("</urlset>")
    return "\n".join(out) + "\n"


def rss(site, i18n, lang, posts, stamp):
    base = site["site_url"].rstrip("/")
    when = lambda iso: format_datetime(datetime.datetime.fromisoformat(iso).replace(tzinfo=datetime.timezone.utc))
    items = "".join(f"""
    <item>
      <title>{x(p['meta'][lang]['title'])}</title>
      <link>{x(f"{base}/{lang}/journal/{p['slug']}/")}</link>
      <guid isPermaLink="true">{x(f"{base}/{lang}/journal/{p['slug']}/")}</guid>
      <pubDate>{when(p['date'])}</pubDate>
      <description>{x(p['meta'][lang]['summary'])}</description>
    </item>""" for p in posts)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{x(site['name'])}: {x(i18n[lang]['journal'])}</title>
    <link>{x(f"{base}/{lang}/journal/")}</link>
    <description>{x(site['description'][lang])}</description>
    <language>{lang}</language>
    <lastBuildDate>{when(stamp['date'])}</lastBuildDate>
    <atom:link href="{x(f"{base}/{lang}/journal/feed.xml")}" rel="self" type="application/rss+xml"/>{items}
  </channel>
</rss>
"""


# ───────── сборка ─────────

def build_stamp():
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    date = datetime.datetime.fromtimestamp(int(epoch), datetime.timezone.utc).date() if epoch else datetime.datetime.now(datetime.timezone.utc).date()
    try:
        rev = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=5, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        rev = ""
    return {"date": date.isoformat(), "rev": rev or "local"}


def build(out=None, content=None, static=None, site_url=None, plain_urls=False, quiet=False):
    """Собирает сайт и возвращает сводку: список страниц, версию ассетов и т.п. (ей пользуются тесты)."""
    out = pathlib.Path(out or ROOT / "dist")
    content = pathlib.Path(content or ROOT / "content")
    static = pathlib.Path(static or ROOT / "static")
    say = (lambda *a: None) if quiet else print

    site, i18n, all_items, posts, resume = load(content)
    projects = [p for p in all_items if not p.get("experiment")]
    experiments = [p for p in all_items if p.get("experiment")]
    if site_url or os.environ.get("SITE_URL"):
        site["site_url"] = site_url or os.environ["SITE_URL"]
    theme = read_json(ROOT / "theme.json")
    stamp = build_stamp()
    langs = site["langs"]

    # ассеты и данные: от их содержимого зависит версия, она же имя папки
    assets = collect_assets(static, theme, all_items)
    now_data = read_json(content / "now.json")
    for lang in langs:
        data = site_data(site, i18n, lang, projects, experiments, posts, plain_urls, stamp)
        data["docs"][-1]["text"] = " ".join(md.plain(" ".join(sec[lang])) for sec in now_data)
        bodies = {doc["u"]: doc.pop("text") for doc in data["docs"][2:]}
        for filename, payload in [(lang, data), (f"{lang}-text", bodies)]:
            assets[f"data/{filename}.json"] = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256()
    for name in sorted(assets):
        digest.update(name.encode() + b"\0" + assets[name] + b"\0")
    ver = digest.hexdigest()[:10]

    if out.exists():
        shutil.rmtree(out)
    files = {}                                              # путь в dist → байты

    def ctx(lang, path):
        depth = 1 + path.count("/")
        return pages.Ctx(site=site, t=i18n[lang], lang=lang, path=path, root="../" * depth, ver=ver, stamp=stamp, plain_urls=plain_urls)

    html_pages, map_entries = {}, []
    hued = [p["hue"] for p in all_items if "hue" in p]
    tints = {name: [lab.color(h, name) for h in hued] for name in ("light", "dark")}
    for lang in langs:
        now = [(sec["id"],sec[lang][0],sec[lang][1]) for sec in now_data]
        for slug,_,_ in now:
            need(SLUG.match(slug), "now: invalid section id")
        put = lambda path, html: html_pages.__setitem__(f"{lang}/{path}index.html", html)
        put("", pages.home(ctx(lang, ""), projects, posts, tints))
        for extra in ("now/", "experiments/"):
            put(extra, pages.more(ctx(lang, extra), experiments, now))
        put("projects/", pages.projects_index(ctx(lang, "projects/"), projects))
        # Сохраняем адреса демо, но листаем страницы только внутри своего раздела.
        for items in (projects, experiments):
            for i, p in enumerate(items):
                path = f"projects/{p['slug']}/"
                put(path, pages.project_page(ctx(lang, path), p, items[i - 1] if i else None, items[i + 1] if i + 1 < len(items) else None))
        put("journal/", pages.journal_index(ctx(lang, "journal/"), posts))
        for i, p in enumerate(posts):
            path = f"journal/{p['slug']}/"
            put(path, pages.post_page(ctx(lang, path), p, posts[i + 1] if i + 1 < len(posts) else None, posts[i - 1] if i else None))
        put("resume/", pages.resume_page(ctx(lang, "resume/"), resume, projects))
        put("resume/print/", pages.resume_print(ctx(lang, "resume/print/"), resume, projects))
    map_entries = [("", None), ("now/", None), ("experiments/", None), ("projects/", None)] + [(f"projects/{p['slug']}/", None) for p in all_items] \
        + [("journal/", None)] + [(f"journal/{p['slug']}/", p["date"]) for p in posts] + [("resume/", None)]

    base_path = urlparse(site["site_url"]).path.rstrip("/")
    index = "index.html" if plain_urls else ""
    html_pages["404.html"] = pages.not_found(site, i18n, ver, base_path, index)
    html_pages["index.html"] = pages.redirect(site, i18n, ver, index)
    for path, html in html_pages.items():
        # вес страницы вписывается в неё же: число меняет размер на несколько байт, округление это прячет
        kb = len(html.encode("utf-8")) / 1024
        lang = path.split("/")[0]
        files[path] = html.replace(pages.SIZE_MARK, f"{kb:.1f}".replace(".", "," if lang == "ru" else ".")).encode("utf-8")

    for name, data in assets.items():
        files[f"assets/{ver}/{name}"] = data
    for p in sorted((static / "fonts").glob("*")):
        files[f"assets/fonts/{p.name}"] = p.read_bytes()
    files["assets/favicon.svg"] = png.favicon_svg(theme).encode("utf-8")
    files["assets/og.png"] = png.og_image(theme)
    for project in all_items:
        slug = project["slug"]
        title = extras.LABELS.get(project.get("demo"), slug.upper()[:14])
        files[f"assets/og/{slug}.png"] = png.project_image(theme,title,lab.color(project.get("hue",180),"dark"))
    files["sitemap.xml"] = sitemap(site, map_entries).encode("utf-8")
    files["robots.txt"] = f"User-agent: *\nAllow: /\nSitemap: {site['site_url'].rstrip('/')}/sitemap.xml\n".encode("utf-8")
    files[".nojekyll"] = b""                                # GitHub Pages: не пропускать сайт через Jekyll
    for lang in langs:
        files[f"{lang}/journal/feed.xml"] = rss(site, i18n, lang, posts, stamp).encode("utf-8")

    # service worker: список всего, что нужно для работы без сети
    def cache_url(path):
        if path.endswith("index.html") and not plain_urls:
            return path[:-len("index.html")] or "./"
        return path
    precache = sorted(cache_url(p) for p in files if p.endswith((".html", ".css", ".js", ".json", ".wasm", ".woff2", ".svg", ".webp")) and p != "index.html")
    sw_digest = hashlib.sha256()
    for p in sorted(files):
        sw_digest.update(p.encode() + b"\0" + files[p] + b"\0")
    sw = (static / "sw.js").read_text(encoding="utf-8")
    need("__VERSION__" in sw and "__FILES__" in sw, "static/sw.js: нет меток __VERSION__ и __FILES__")
    files["sw.js"] = sw.replace("__VERSION__", sw_digest.hexdigest()[:12]).replace('"__FILES__"', json.dumps(precache, ensure_ascii=False)).encode("utf-8")

    total_kb = f"{sum(len(d) for d in files.values()) / 1024:.0f}"
    for path in files:
        if path.endswith((".html", ".json")):
            files[path] = files[path].replace(pages.SITE_KB.encode(), total_kb.encode()).replace(pages.SITE_PAGES.encode(), str(len(html_pages) - 2).encode())
    for path, data in files.items():
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    wasm = sorted(n for n in assets if n.endswith(".wasm"))
    if "example.invalid" in site["site_url"]:
        say("  внимание: site_url в content/site.json ещё заглушка; canonical, sitemap и RSS указывают на неё")
    if len(wasm) < 2:
        say("  внимание: в static/wasm нет собранных .wasm, демо не запустятся (см. wasm/README.md)")
    total = sum(len(d) for d in files.values())
    say(f"готово: {len(html_pages)} страниц, {len(files)} файлов, {total / 1024:.0f} КБ → {out}  (версия ассетов {ver})")
    return {"out": out, "ver": ver, "pages": sorted(html_pages), "files": sorted(files), "langs": langs, "site": site, "precache": precache}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Сборка сайта Kroshevsky lab")
    ap.add_argument("--out", default=str(ROOT / "dist"), help="куда писать готовый сайт")
    ap.add_argument("--content", default=str(ROOT / "content"), help="папка с данными")
    ap.add_argument("--site-url", help="адрес сайта (иначе берётся из site.json или переменной SITE_URL)")
    ap.add_argument("--plain-urls", action="store_true", help="ссылки с index.html: для просмотра без веб-сервера")
    ap.add_argument("--placeholders", action="store_true", help="показать, где в данных остались заглушки, и выйти")
    args = ap.parse_args(argv)
    if args.placeholders:
        found = 0
        for path in sorted(pathlib.Path(args.content).rglob("*")):
            if path.suffix in (".json", ".md"):
                for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                    for text in re.findall(r"\[(?:ЗАГЛУШКА|PLACEHOLDER)[^\]]*\]", line):
                        found += 1
                        print(f"{path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}:{n}: {text}")
        print(f"заглушек: {found}")
        return
    try:
        build(out=args.out, content=args.content, site_url=args.site_url, plain_urls=args.plain_urls)
    except BuildError as err:
        sys.exit(f"Ошибка сборки: {err}")
