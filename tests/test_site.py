"""Тесты сайта: python -m unittest discover -s tests -v

Сайт один раз собирается во временную папку, дальше каждый тест проверяет результат сборки.
Нужна только стандартная библиотека Python.
"""
import json
import gzip
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import urldefrag, urlparse

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sitegen import lab, md, site  # noqa: E402

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
# бюджет веса, байты
BUDGET = {"html": 32_000, "css": 40_000, "js_total": 60_000, "wasm": 16_000, "fonts": 120_000, "first_load": 220_000}


class Doc(HTMLParser):
    """Разбирает страницу и собирает всё, что нужно тестам: теги, ссылки, id, ошибки вложенности."""

    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.tags, self.stack, self.errors, self.ids, self.text = [], [], [], [], []
        self.doctype = None
        self.raw = text
        self.feed(text)
        self.close()
        if self.stack:
            self.errors.append(f"не закрыты теги: {self.stack}")

    def handle_decl(self, decl):
        self.doctype = decl

    def handle_starttag(self, tag, attrs):
        names = [k for k, _ in attrs]
        if len(names) != len(set(names)):
            self.errors.append(f"<{tag}>: повтор атрибута")
        a = dict(attrs)
        self.tags.append((tag, a))
        if "id" in a:
            self.ids.append(a["id"])
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):                # <rect/> внутри SVG
        self.tags.append((tag, dict(attrs)))
        if "id" in dict(attrs):
            self.ids.append(dict(attrs)["id"])

    def handle_endtag(self, tag):
        if tag in VOID:
            self.errors.append(f"закрывающий тег у пустого элемента </{tag}>")
        elif not self.stack or self.stack[-1] != tag:
            self.errors.append(f"</{tag}> не на месте, открыт {self.stack[-1:] or 'ничего'}")
            if tag in self.stack:
                while self.stack.pop() != tag:
                    pass
        else:
            self.stack.pop()

    def handle_data(self, data):
        self.text.append(data)

    def all(self, tag):
        return [a for t, a in self.tags if t == tag]


def luminance(hex_color):
    n = int(hex_color.lstrip("#"), 16)
    chans = [((n >> s) & 255) / 255 for s in (16, 8, 0)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in chans]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


class Built(unittest.TestCase):
    """Общая сборка для всех тестов."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lab-test-"))
        cls.info = site.build(out=cls.tmp / "dist", quiet=True)
        cls.dist = cls.info["out"]
        cls.html = {p: (cls.dist / p).read_text(encoding="utf-8") for p in cls.info["pages"]}
        cls.docs = {p: Doc(text) for p, text in cls.html.items()}
        cls.assets = cls.dist / "assets" / cls.info["ver"]

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)


class TestBuild(Built):
    def test_build_produces_all_pages(self):
        langs = self.info["langs"]
        for lang in langs:
            for path in ("", "projects/", "journal/", "resume/", "resume/print/", "projects/life-wasm/", "projects/sort-lab/"):
                self.assertIn(f"{lang}/{path}index.html", self.html)
        for extra in ("index.html", "404.html"):
            self.assertIn(extra, self.html)
        for name in ("sitemap.xml", "robots.txt", "sw.js", ".nojekyll", "assets/og.png", "assets/favicon.svg"):
            self.assertTrue((self.dist / name).exists(), name)

    def test_labs_and_project_images(self):
        images = set()
        for lang in self.info["langs"]:
            listing = self.html[f"{lang}/experiments/index.html"]
            self.assertIn(f"{lang}/now/index.html", self.html)
            for slug in ("graph", "hash", "memory", "numerical", "neural", "fractal"):
                self.assertIn(f"/projects/{slug}-lab/", listing)
            for path, doc in self.docs.items():
                if not path.startswith(lang + "/projects/") or path.count("/") != 3:
                    continue
                name = path.split("/")[2]
                demos = [a["data-demo"] for _, a in doc.tags if "data-demo" in a]
                for demo in demos:
                    self.assertTrue((self.assets / "js" / f"demo-{demo}.js").is_file())
                    self.assertIn("demo", doc.ids)
                image = next(a["content"] for a in doc.all("meta") if a.get("property") == "og:image")
                self.assertTrue(image.endswith(f"/assets/og/{name}.png"))
                picture = (self.dist / "assets" / "og" / f"{name}.png").read_bytes()
                self.assertEqual(picture[:8], bytes.fromhex("89504e470d0a1a0a"))
                images.add(picture)
        self.assertEqual(len(images), len(list((ROOT / "content/projects").glob("*/meta.json"))))

    def test_separate_projects_and_experiments(self):
        for lang in self.info["langs"]:
            data = json.loads((self.assets / "data" / f"{lang}.json").read_text(encoding="utf-8"))
            tree = {node["n"]: node for node in data["tree"]["c"]}
            for section in ("projects", "experiments"):
                folder = tree[section]
                items = {item["u"] for item in folder["c"]}
                cards = {a["href"].removeprefix("../../") for a in self.docs[folder["u"] + "index.html"].all("a")
                         if a["href"].startswith(f"../../{lang}/projects/") and a["href"].count("/") == 5}
                self.assertEqual(cards, items)
                self.assertEqual(items, {doc["u"] for doc in data["docs"] if "experiment" in doc and doc["kind"] == folder["h"]})
                for url in items:
                    links = self.docs[url + "index.html"].all("a")
                    pager = {a.get("class"): a["href"].removeprefix("../../../") for a in links if a.get("class", "").startswith("pager-")}
                    self.assertEqual(pager.pop("pager-all"), folder["u"])
                    self.assertTrue(set(pager.values()) <= items)
            self.assertTrue({p["u"] for p in tree["projects"]["c"]}.isdisjoint(p["u"] for p in tree["experiments"]["c"]))

    def test_lazy_search_has_all_bodies(self):
        for lang in self.info["langs"]:
            data = json.loads((self.assets / "data" / f"{lang}.json").read_text(encoding="utf-8"))
            bodies = json.loads((self.assets / "data" / f"{lang}-text.json").read_text(encoding="utf-8"))
            for doc in data["docs"]:
                self.assertTrue(doc.get("text") or bodies.get(doc["u"]), doc["u"])
            self.assertIn("SQLite", bodies[f"{lang}/now/"])

    def test_build_is_stable(self):
        """Вторая сборка тех же данных даёт ту же версию ассетов: хеш зависит только от содержимого."""
        again = site.build(out=self.tmp / "dist2", quiet=True)
        self.assertEqual(again["ver"], self.info["ver"])

    def test_both_languages_have_the_same_pages(self):
        sets = {lang: {p[len(lang) + 1:] for p in self.html if p.startswith(lang + "/")} for lang in self.info["langs"]}
        first = sets[self.info["langs"][0]]
        self.assertTrue(first)
        for lang, pages in sets.items():
            self.assertEqual(pages, first, f"набор страниц {lang} отличается")

    def test_language_markup(self):
        for path, doc in self.docs.items():
            lang = path.split("/")[0]
            if lang not in self.info["langs"]:
                continue
            self.assertEqual(doc.all("html")[0].get("lang"), lang, path)
            if "/print/" in path:
                continue
            alternates = {a.get("hreflang") for a in doc.all("link") if a.get("rel") == "alternate" and a.get("hreflang")}
            self.assertEqual(alternates, set(self.info["langs"]) | {"x-default"}, path)
            other = [a for a in doc.all("a") if a.get("data-lang")]
            self.assertEqual(len(other), 1, f"{path}: нужен один переключатель языка")

    def test_i18n_has_no_untranslated_strings(self):
        i18n = json.loads((ROOT / "content" / "i18n.json").read_text(encoding="utf-8"))
        self.assertEqual(set(i18n["ru"]), set(i18n["en"]))
        cyrillic = re.compile("[а-яё]", re.I)
        for key, value in i18n["en"].items():
            if key != "other_lang_label":                 # подпись ссылки на русскую версию
                self.assertIsNone(cyrillic.search(value), f"en.{key} содержит кириллицу")


class TestLinks(Built):
    def test_no_broken_internal_links(self):
        base_404 = pathlib.PurePosixPath(urlparse(self.info["site"]["site_url"]).path)
        broken = []
        for path, doc in self.docs.items():
            here = pathlib.PurePosixPath(path).parent
            for tag, attrs in doc.tags:
                for key in ("href", "src"):
                    url = attrs.get(key)
                    if not url or tag == "base" or url.startswith(("http://", "https://", "mailto:")):
                        continue
                    target, fragment = urldefrag(url)
                    target = urlparse(target).path
                    if path == "404.html" and not target.startswith("/"):
                        resolved = pathlib.PurePosixPath(target)        # на 404 ссылки считаются от <base>, то есть от корня сайта
                    else:
                        resolved = here / target
                    parts = []
                    for piece in resolved.parts:
                        if piece == "..":
                            parts.pop() if parts else broken.append(f"{path}: {url} выходит за корень")
                        elif piece != ".":
                            parts.append(piece)
                    file = self.dist.joinpath(*parts) if parts else self.dist
                    if target == "" and fragment:
                        file = self.dist / path
                    if file.is_dir():
                        file = file / "index.html"
                    if not file.exists():
                        broken.append(f"{path}: {url}")
                    elif fragment and file.suffix == ".html":
                        rel = file.relative_to(self.dist).as_posix()
                        if rel in self.docs and fragment not in self.docs[rel].ids:
                            broken.append(f"{path}: нет якоря #{fragment}")
        self.assertEqual(broken, [])
        self.assertTrue(str(base_404))

    def test_sitemap(self):
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        root = ET.parse(self.dist / "sitemap.xml").getroot()
        locs = [u.find("s:loc", ns).text for u in root.findall("s:url", ns)]
        base = self.info["site"]["site_url"].rstrip("/")
        expected = {f"{base}/{p[:-len('index.html')]}" for p in self.html if "/" in p and "/print/" not in p}
        self.assertEqual(set(locs), expected)
        self.assertEqual(len(locs), len(set(locs)))

    def test_rss(self):
        for lang in self.info["langs"]:
            root = ET.parse(self.dist / lang / "journal" / "feed.xml").getroot()
            items = root.findall("./channel/item")
            self.assertEqual(len(items), len([p for p in self.html if p.startswith(f"{lang}/journal/") and p.count("/") == 3]))
            for item in items:
                self.assertTrue(item.find("title").text and item.find("link").text.startswith("http") and item.find("pubDate").text)

    def test_search_index_and_terminal_data(self):
        for lang in self.info["langs"]:
            data = json.loads((self.assets / "data" / f"{lang}.json").read_text(encoding="utf-8"))
            urls = {d["u"] for d in data["docs"]}
            self.assertIn(f"{lang}/projects/life-wasm/", urls)
            self.assertEqual(len(urls), len(data["docs"]))
            names = [c["n"] for c in data["tree"]["c"]]
            self.assertEqual(names, ["about.md", "projects", "journal", "experiments", "now.md", "resume.md"])

            def walk(node):
                self.assertTrue((self.dist / node["u"] / "index.html").exists(), node["u"])
                for child in node.get("c", []):
                    walk(child)
            walk(data["tree"])
            for key in ("term_help", "term_unknown", "term_cmd_ls", "theme_dark"):
                self.assertIn(key, data["strings"])

    def test_service_worker_precache(self):
        sw = (self.dist / "sw.js").read_text(encoding="utf-8")
        self.assertNotIn("__VERSION__", sw)
        files = json.loads(re.search(r"const FILES = (\[.*?\]);", sw, re.S).group(1))
        self.assertGreater(len(files), 20)
        for f in files:
            target = self.dist / f
            self.assertTrue((target / "index.html").exists() if f.endswith("/") else target.exists(), f)
        for page in self.html:                               # каждая страница доступна без сети
            if page != "index.html":
                self.assertIn(page[:-len("index.html")] if page.endswith("/index.html") else page, files)


class TestHtml(Built):
    def test_html_is_well_formed(self):
        for path, doc in self.docs.items():
            self.assertEqual(doc.errors, [], path)
            self.assertEqual((doc.doctype or "").lower(), "doctype html", path)
            self.assertTrue(self.html[path].lower().startswith("<!doctype html>"), path)
            dupes = {i for i in doc.ids if doc.ids.count(i) > 1}
            self.assertEqual(dupes, set(), f"{path}: повторяются id")

    def test_required_head_elements(self):
        for path, doc in self.docs.items():
            metas = doc.all("meta")
            self.assertEqual(metas[0].get("charset"), "utf-8", path)
            self.assertEqual(len(doc.all("title")), 1, path)
            self.assertTrue(any(m.get("name") == "viewport" for m in metas), path)
            self.assertTrue(any(m.get("name") == "description" and m.get("content") for m in metas), path)
            self.assertEqual(len([t for t, _ in doc.tags if t == "h1"]), 1, f"{path}: нужен ровно один h1")
            self.assertEqual(len(doc.all("main")), 1, path)

    def test_social_previews(self):
        for path, doc in self.docs.items():
            if "/" not in path or "/print/" in path:
                continue
            props = {m.get("property"): m.get("content") for m in doc.all("meta") if m.get("property")}
            for key in ("og:title", "og:description", "og:url", "og:image", "og:type", "og:locale"):
                self.assertTrue(props.get(key), f"{path}: нет {key}")
            self.assertTrue(props["og:image"].startswith("http"), path)
            self.assertTrue(any(l.get("rel") == "canonical" for l in doc.all("link")), path)
        png = (self.dist / "assets" / "og.png").read_bytes()
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual((int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big")), (1200, 630))

    def test_accessibility_basics(self):
        for path, doc in self.docs.items():
            ids = set(doc.ids)
            for tag, a in doc.tags:
                if tag == "img":
                    self.assertTrue(a.get("alt"), f"{path}: img без alt")
                if tag == "a":
                    self.assertTrue(a.get("href"), f"{path}: ссылка без href")
                if tag == "button":
                    self.assertEqual(a.get("type"), "button", f"{path}: у кнопки нет type=button")
                if tag == "label" and "for" in a:
                    self.assertIn(a["for"], ids, f"{path}: label for={a['for']}")
                if tag in ("nav", "dialog"):
                    self.assertTrue(a.get("aria-label") or a.get("aria-labelledby"), f"{path}: <{tag}> без названия")
                if "aria-labelledby" in a:
                    self.assertIn(a["aria-labelledby"], ids, f"{path}: aria-labelledby={a['aria-labelledby']}")
                if tag == "canvas" and a.get("role") == "img":
                    self.assertTrue(a.get("aria-label"), f"{path}: canvas без описания")
                if tag == "svg":
                    self.assertEqual(a.get("aria-hidden"), "true", f"{path}: декоративный svg не скрыт")
            if "/" in path and "/print/" not in path:
                self.assertTrue(any(a.get("class") == "skip" for a in doc.all("a")), f"{path}: нет ссылки «к содержимому»")

    def test_page_size_line_is_filled(self):
        for path, text in self.html.items():
            self.assertNotIn("@@", text, path)


class TestSecurity(Built):
    def test_csp_meta_on_every_page(self):
        for path, doc in self.docs.items():
            csp = [m["content"] for m in doc.all("meta") if m.get("http-equiv") == "Content-Security-Policy"]
            self.assertEqual(len(csp), 1, path)
            policy = dict((part.split(" ", 1) + [""])[:2] for part in csp[0].split("; "))
            self.assertEqual(policy["default-src"], "'none'", path)
            self.assertEqual(policy["style-src"], "'self'", path)
            self.assertEqual(policy["form-action"], "'none'", path)
            self.assertEqual(policy["base-uri"], "'self'", path)
            self.assertNotIn("unsafe-inline", csp[0], path)
            self.assertNotIn("'unsafe-eval'", csp[0], path)
            self.assertNotIn("*", csp[0], path)
            self.assertNotIn("data:", csp[0], path)
            has_demo = any(a.get("data-demo") in ("sort", "life") for _, a in doc.tags)
            self.assertEqual("'wasm-unsafe-eval'" in policy["script-src"], has_demo, f"{path}: wasm разрешён только на страницах с демо")
            # политика должна стоять раньше любых ресурсов
            first_resource = min(i for i, (t, a) in enumerate(doc.tags) if t in ("script", "link") and (a.get("src") or a.get("rel") == "stylesheet"))
            csp_at = next(i for i, (t, a) in enumerate(doc.tags) if t == "meta" and a.get("http-equiv") == "Content-Security-Policy")
            self.assertLess(csp_at, first_resource, path)

    def test_no_inline_scripts_styles_or_handlers(self):
        for path, doc in self.docs.items():
            for tag, a in doc.tags:
                self.assertNotEqual(tag, "style", f"{path}: встроенный <style>")
                self.assertNotIn("style", a, f"{path}: атрибут style у <{tag}>")
                self.assertFalse([k for k in a if k.startswith("on")], f"{path}: обработчик в атрибуте у <{tag}>")
                if tag == "script":
                    self.assertTrue(a.get("src"), f"{path}: встроенный <script>")
                if tag in ("form", "iframe", "object", "embed"):
                    self.fail(f"{path}: <{tag}> на сайте не используется")
                for key in ("href", "src", "action"):
                    self.assertFalse(str(a.get(key, "")).strip().lower().startswith(("javascript:", "data:", "vbscript:")), f"{path}: {key}={a.get(key)}")
            self.assertNotRegex(self.html[path], r"<script[^>]*>[^<]", path)

    def test_no_third_party_resources(self):
        external = re.compile(r"^(https?:)?//", re.I)
        for path, doc in self.docs.items():
            for tag, a in doc.tags:
                if tag in ("script", "img", "source", "video", "audio", "iframe"):
                    self.assertFalse(external.match(a.get("src", "")), f"{path}: чужой ресурс {a.get('src')}")
                if tag == "link" and a.get("rel") in ("stylesheet", "icon", "preload", "modulepreload", "manifest"):
                    self.assertFalse(external.match(a.get("href", "")), f"{path}: чужой ресурс {a.get('href')}")
                if tag == "a" and external.match(a.get("href", "")):
                    self.assertEqual(set(a.get("rel", "").split()), {"noopener", "noreferrer"}, f"{path}: внешняя ссылка без rel")
        for css in self.assets.glob("css/*.css"):
            text = css.read_text(encoding="utf-8")
            self.assertNotIn("@import", text, css.name)
            for url in re.findall(r"url\(([^)]+)\)", text):
                self.assertFalse(external.match(url.strip("'\" ")) or url.strip("'\" ").startswith("data:"), f"{css.name}: {url}")
        for js in list(self.assets.glob("js/*.js")) + [self.dist / "sw.js"]:
            code = re.sub(r"//.*", "", js.read_text(encoding="utf-8"))
            self.assertNotRegex(code, r"https?://", f"{js.name}: адрес чужого сервера в коде")

    def test_scripts_avoid_dangerous_apis(self):
        banned = [r"\beval\s*\(", r"new\s+Function", r"\.innerHTML", r"\.outerHTML", r"insertAdjacentHTML", r"document\.write", r"setAttribute\(\s*['\"](on|style)"]
        for js in list(self.assets.glob("js/*.js")) + [self.dist / "sw.js"]:
            code = js.read_text(encoding="utf-8")
            for pattern in banned:
                self.assertNotRegex(code, pattern, f"{js.name}: {pattern}")

    def test_no_secrets_in_repository(self):
        patterns = re.compile(r"(-----BEGIN [A-Z ]*PRIVATE KEY-----|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,})")
        for p in ROOT.rglob("*"):
            if p.is_file() and not {"dist", ".git", "__pycache__", "node_modules"} & set(p.parts) and p.suffix not in (".woff2", ".wasm", ".png"):
                self.assertIsNone(patterns.search(p.read_text(encoding="utf-8", errors="ignore")), f"похоже на секрет: {p}")
        ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        for line in (".env", "dist/", "*.pem"):
            self.assertIn(line, ignore)

    def test_wasm_modules_have_no_imports(self):
        """Разбираем двоичный формат: у модуля не должно быть секции импорта (id 2), экспорт — только ожидаемые функции."""
        expected = {"life.wasm": {"memory", "life_width", "life_height", "life_cells", "life_generation", "life_alive", "life_clear", "life_random", "life_set", "life_get", "life_gliders", "life_gun", "life_step"},
                    "sort.wasm": {"memory", "sort_data", "sort_n", "sort_done", "sort_mark_a", "sort_mark_b", "sort_comparisons", "sort_swaps", "sort_init", "sort_restart", "sort_step"}}

        def leb(data, pos):
            value = shift = 0
            while True:
                byte = data[pos]
                pos += 1
                value |= (byte & 0x7F) << shift
                shift += 7
                if not byte & 0x80:
                    return value, pos

        for name, names in expected.items():
            data = (self.assets / "wasm" / name).read_bytes()
            self.assertEqual(data[:8], b"\0asm\x01\0\0\0", name)
            pos, sections, exports = 8, set(), set()
            while pos < len(data):
                sid = data[pos]
                size, pos = leb(data, pos + 1)
                sections.add(sid)
                if sid == 7:
                    count, p = leb(data, pos)
                    for _ in range(count):
                        length, p = leb(data, p)
                        exports.add(data[p:p + length].decode())
                        p += length + 1
                        _, p = leb(data, p)
                pos += size
            self.assertNotIn(2, sections, f"{name}: есть импорты")
            self.assertEqual(exports, names, name)


class TestEscaping(unittest.TestCase):
    """Вредоносные строки в данных не должны стать разметкой ни на одной странице."""

    PAYLOADS = ['<script>alert("xss-1")</script>', '"><img src=x onerror=alert("xss-2")>', "'-alert('xss-3')-'", "</title><svg onload=alert('xss-4')>", "{{7*7}}${7*7}"]

    @classmethod
    def setUpClass(cls):
        cls.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lab-xss-"))
        content = cls.tmp / "content"
        shutil.copytree(ROOT / "content", content)
        evil = " ".join(cls.PAYLOADS)

        def poison(value):
            """Дописывает вредоносную строку ко всем текстам в данных; адреса ссылок заменяет на javascript:."""
            if isinstance(value, dict):
                return {k: ("javascript:alert('xss-url')" if k == "url" else v if k in ("site_url", "date", "demo", "preview", "order", "langs", "default_lang", "tags", "placeholder")
                            else poison(v)) for k, v in value.items()}
            if isinstance(value, list):
                return [poison(v) for v in value]
            return f"{value} {evil}" if isinstance(value, str) else value

        for name in ("site.json", "resume.json"):
            data = json.loads((content / name).read_text(encoding="utf-8"))
            tags = data.get("tags")
            data = poison(data)
            if tags:
                data["tags"] = {k: {lang: f"{label} {evil}" for lang, label in v.items()} for k, v in tags.items()}
            (content / name).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        for meta in content.glob("projects/*/meta.json"):
            meta.write_text(json.dumps(poison(json.loads(meta.read_text(encoding="utf-8"))), ensure_ascii=False), encoding="utf-8")
        for text in list(content.glob("projects/*/*.md")) + list(content.glob("journal/*/*.md")):
            body = text.read_text(encoding="utf-8")
            body = re.sub(r"^(title|summary): (.*)$", lambda m: f"{m.group(1)}: {m.group(2)} {evil}", body, flags=re.M)
            body += f"\n\n{evil}\n\n## {evil}\n\n- {evil}\n\n[{evil}](javascript:alert('xss-md'))\n\n![alt {evil}](javascript:alert('xss-img'))\n\n`{evil}`\n\n```{evil}\n{evil}\n```\n\n<iframe src=\"https://evil.example\"></iframe>\n"
            text.write_text(body, encoding="utf-8")
        cls.info = site.build(out=cls.tmp / "dist", content=content, quiet=True)
        cls.dist = cls.info["out"]

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_payloads_are_escaped_in_html(self):
        for page in self.info["pages"]:
            text = (self.dist / page).read_text(encoding="utf-8")
            doc = Doc(text)
            self.assertEqual(doc.errors, [], page)
            self.assertNotIn("<script>alert", text, page)
            self.assertNotIn("<iframe", text, page)
            self.assertNotIn("<svg onload", text, page)
            for tag, a in doc.tags:
                self.assertFalse([k for k in a if k.startswith("on")], f"{page}: <{tag}> получил обработчик")
                if tag == "script":
                    self.assertTrue(a.get("src", "").endswith(".js") and "alert" not in a["src"], page)
                if tag == "img":
                    self.assertNotEqual(a.get("src"), "x", page)
                for key in ("href", "src"):
                    self.assertNotIn("javascript:", a.get(key, "").lower(), f"{page}: {key}")
            self.assertEqual(len(doc.all("title")), 1, page)
        # текст при этом не потерян: он виден как текст
        home = Doc((self.dist / "ru" / "index.html").read_text(encoding="utf-8"))
        self.assertIn('<script>alert("xss-1")</script>', "".join(home.text))

    def test_payloads_are_escaped_in_feeds_and_data(self):
        for lang in self.info["langs"]:
            root = ET.parse(self.dist / lang / "journal" / "feed.xml").getroot()       # разбирается, значит XML не сломан
            self.assertIn("xss-1", root.find("./channel/item/title").text)
            data = json.loads((self.dist / "assets" / self.info["ver"] / "data" / f"{lang}.json").read_text(encoding="utf-8"))
            self.assertIn("xss-1", data["docs"][0]["text"])
        ET.parse(self.dist / "sitemap.xml")


class TestTheme(unittest.TestCase):
    def test_contrast_passes_wcag_aa(self):
        theme = json.loads((ROOT / "theme.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(theme["pairs"]), 12)
        for name in ("light", "dark"):
            for fg, bg, minimum in theme["pairs"]:
                ratio = contrast(theme[name][fg], theme[name][bg])
                self.assertGreaterEqual(ratio, minimum, f"{name}: {fg} на {bg} = {ratio:.2f}, нужно {minimum}")

    def test_both_themes_define_the_same_tokens(self):
        theme = json.loads((ROOT / "theme.json").read_text(encoding="utf-8"))
        self.assertEqual(set(theme["light"]), set(theme["dark"]))
        css = site.tokens_css(theme)
        for key, value in theme["dark"].items():
            self.assertEqual(css.count(f"--{key}:{value};"), 2 if theme["light"][key] != value else 3)

    def test_project_hues_keep_contrast_for_any_angle(self):
        # цвет проекта считается из угла; на любом угле он обязан читаться на всех трёх фонах
        theme = json.loads((ROOT / "theme.json").read_text(encoding="utf-8"))
        for name in ("light", "dark"):
            for hue in range(360):
                color = lab.color(hue, name)
                self.assertRegex(color, r"^#[0-9A-F]{6}$")
                for bg in ("bg", "bg2", "win"):
                    ratio = contrast(color, theme[name][bg])
                    self.assertGreaterEqual(ratio, 4.5, f"{name}: оттенок {hue} ({color}) на {bg} = {ratio:.2f}")

    def test_css_uses_only_defined_tokens(self):
        theme = json.loads((ROOT / "theme.json").read_text(encoding="utf-8"))
        allowed = set(theme["light"]) | {"sans", "mono", "dot", "hue", "gut", "gut-r", "bar-h"}
        for css in (ROOT / "static" / "css").glob("*.css"):
            for name in re.findall(r"var\(--([\w-]+)", css.read_text(encoding="utf-8")):
                self.assertIn(name, allowed, f"{css.name}: неизвестная переменная --{name}")


class TestBudget(Built):
    def test_page_weight(self):
        for path, text in self.html.items():
            self.assertLessEqual(len(text.encode("utf-8")), BUDGET["html"], f"{path}: HTML тяжелее бюджета")
        css = (self.assets / "css" / "site.css").stat().st_size
        # Демо подгружаются отдельно. Считаем все общие зависимости и самый тяжёлый маршрут.
        sizes = {p.name: p.stat().st_size for p in self.assets.glob("js/*.js")}
        demo_sizes = [size + (sizes["semester.js"] if name == "demo-queue.js" else 0)
                      for name, size in sizes.items() if name.startswith("demo-")]
        common = sum(size for name,size in sizes.items() if not name.startswith("demo-") and name != "semester.js")
        js = common + max(demo_sizes)
        compressed = sum(len(gzip.compress(p.read_bytes())) for p in self.assets.glob("js/*.js"))
        self.assertLessEqual(compressed, BUDGET["js_total"])
        fonts = sum(p.stat().st_size for p in (self.dist / "assets" / "fonts").glob("*.woff2"))
        self.assertLessEqual(css, BUDGET["css"])
        self.assertLessEqual(js, BUDGET["js_total"])
        self.assertLessEqual(fonts, BUDGET["fonts"])
        for wasm in self.assets.glob("wasm/*.wasm"):
            self.assertLessEqual(wasm.stat().st_size, BUDGET["wasm"], wasm.name)
        # Главная, стили, загружаемые модули, данные терминала и все шрифты до фоновой офлайн-загрузки.
        js = sum(sizes[name + ".js"] for name in ("main","theme-init","theme","terminal","store","gl","pv","cells"))
        home = len(self.html["ru/index.html"].encode("utf-8")) + css + js + fonts + (self.assets / "data" / "ru.json").stat().st_size
        self.assertLessEqual(home, BUDGET["first_load"], f"первый визит: {home} байт")


class TestMarkdown(unittest.TestCase):
    def test_blocks(self):
        html = md.render("# Заголовок\n\nАбзац **жирный** и *курсив*.\n\n- раз\n- два\n\n1. один\n2. два\n\n> цитата\n\n---\n\n```c\nint x = 1 < 2;\n```")
        for piece in ('<h2 id="заголовок">Заголовок</h2>', "<strong>жирный</strong>", "<em>курсив</em>", "<ul><li>раз</li><li>два</li></ul>",
                      "<ol><li>один</li><li>два</li></ol>", "<blockquote><p>цитата</p></blockquote>", "<hr>", 'data-lang="c"', "int x = 1 &lt; 2;"):
            self.assertIn(piece, html)

    def test_raw_html_is_escaped(self):
        self.assertEqual(md.render("<b>x</b> & <script>"), "<p>&lt;b&gt;x&lt;/b&gt; &amp; &lt;script&gt;</p>")

    def test_links(self):
        self.assertEqual(md.inline("[a](https://example.com/?a=1&b=2)"), '<a href="https://example.com/?a=1&amp;b=2" rel="noopener noreferrer">a</a>')
        self.assertEqual(md.inline("[a](../x/)"), '<a href="../x/">a</a>')
        for bad in ("javascript:alert(1)", "JaVaScRiPt:alert(1)", "data:text/html,x", "vbscript:x", "//evil.example"):
            self.assertIn('href="#"', md.inline(f"[a]({bad})"), bad)

    def test_images_need_alt(self):
        self.assertIn('alt="схема"', md.inline("![схема](a.png)"))
        with self.assertRaises(md.MarkdownError):
            md.inline("![](a.png)")

    def test_front_matter_and_plain(self):
        meta, body = md.front_matter("---\ntitle: Привет: мир\ndate: 2026-01-02\n---\nТекст")
        self.assertEqual((meta["title"], meta["date"], body), ("Привет: мир", "2026-01-02", "Текст"))
        self.assertEqual(md.plain("## Заг\n\n**a** [b](c) `d`\n\n```\ncode\n```"), "Заг a b d")

    def test_heading_ids_are_unique(self):
        html = md.render("## A\n\n## A")
        self.assertIn('id="a"', html)
        self.assertIn('id="a-2"', html)


class TestContentErrors(unittest.TestCase):
    def test_broken_content_stops_the_build_with_a_message(self):
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="lab-bad-"))
        try:
            shutil.copytree(ROOT / "content", tmp / "content")
            (tmp / "content" / "projects" / "life-wasm" / "en.md").unlink()
            with self.assertRaises(site.BuildError) as caught:
                site.build(out=tmp / "dist", content=tmp / "content", quiet=True)
            self.assertIn("en.md", str(caught.exception))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestHues(Built):
    def test_every_project_gets_its_colour(self):
        css = (self.assets / "css" / "site.css").read_text(encoding="utf-8")
        for meta in (ROOT / "content" / "projects").glob("*/meta.json"):
            slug, hue = meta.parent.name, json.loads(meta.read_text(encoding="utf-8"))["hue"]
            self.assertIn(f".hue-{slug}{{--hue:{lab.color(hue, 'light')}}}", css)
            self.assertIn(f'[data-theme="dark"] .hue-{slug}{{--hue:{lab.color(hue, "dark")}}}', css)
            self.assertIn(f'hue-{slug}', self.html[f"ru/projects/{slug}/index.html"])

    def test_bad_hue_stops_the_build(self):
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="lab-hue-"))
        try:
            shutil.copytree(ROOT / "content", tmp / "content")
            path = tmp / "content" / "projects" / "sort-lab" / "meta.json"
            meta = json.loads(path.read_text(encoding="utf-8"))
            meta["hue"] = 400
            path.write_text(json.dumps(meta), encoding="utf-8")
            with self.assertRaises(site.BuildError) as caught:
                site.build(out=tmp / "dist", content=tmp / "content", quiet=True)
            self.assertIn("hue", str(caught.exception))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_build_numbers_are_filled_in(self):
        # вес сайта и число страниц подставляются в текст и в данные терминала; меток-заготовок остаться не должно
        for path in self.dist.rglob("*"):
            if path.suffix in (".html", ".json", ".xml", ".js", ".css"):
                self.assertNotIn("@@", path.read_text(encoding="utf-8"), path.name)
        data = json.loads((self.assets / "data" / "ru.json").read_text(encoding="utf-8"))
        pages = len([p for p in self.html if p.startswith(("ru/", "en/"))])
        self.assertEqual(data["meta"]["pages"], str(pages))
        self.assertRegex(data["meta"]["kb"], r"^\d+ КБ$")
        total = sum(p.stat().st_size for p in self.dist.rglob("*") if p.is_file()) / 1024
        self.assertAlmostEqual(int(data["meta"]["kb"].split()[0]), total, delta=2)


class TestNativeC(unittest.TestCase):
    def test_c_programs_with_host_compiler(self):
        """Логика «Жизни» и сортировок проверяется обычным компилятором, если он есть."""
        cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
        if not cc:
            self.skipTest("нет компилятора C")
        with tempfile.TemporaryDirectory() as tmp:
            exe = pathlib.Path(tmp) / "t"
            subprocess.run([cc, "-std=c11", "-Wall", "-Wextra", "-Werror", "-o", str(exe), str(ROOT / "wasm" / "test_native.c")], check=True)
            result = subprocess.run([str(exe)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
