"""Небольшой разборщик Markdown: ровно тот объём, который нужен журналу и описаниям проектов.

Поддерживается: заголовки (#…####), абзацы, списки (- и 1.), цитаты (>), блоки кода (```),
горизонтальная линия (---), а в строке: **полужирный**, *курсив*, `код`, [ссылки](url), ![картинки](url).

Сырой HTML не поддерживается намеренно: весь текст экранируется, поэтому разметка из контента
не может попасть на страницу. Адреса ссылок проверяются по списку разрешённых схем.
"""
import html
import re

SAFE_SCHEMES = ("http://", "https://", "mailto:")
INLINE = re.compile(
    r"(?P<code>`+)(?P<code_text>.+?)(?P=code)"
    r"|!\[(?P<alt>[^\]]*)\]\((?P<img>[^)\s]+)\)"
    r"|\[(?P<text>[^\]]+)\]\((?P<url>[^)\s]+)\)"
    r"|\*\*(?P<strong>[^*]+)\*\*"
    r"|\*(?P<em>[^*\s][^*]*)\*"
)


class MarkdownError(ValueError):
    pass


def esc(text):
    return html.escape(text, quote=True)


def safe_url(url):
    """Пропускает относительные адреса и http(s)/mailto. Остальное (javascript:, data: и т.п.) заменяет на #."""
    u = url.strip()
    low = u.lower()
    if low.startswith(SAFE_SCHEMES):
        return u
    if re.match(r"^[a-z][a-z0-9+.\-]*:", low) or low.startswith("//"):
        return "#"
    return u


def is_external(url):
    return url.lower().startswith(("http://", "https://"))


def link(url, inner_html):
    """Ссылка с уже экранированным содержимым. Внешним ссылкам добавляется rel."""
    url = safe_url(url)
    rel = ' rel="noopener noreferrer"' if is_external(url) else ""
    return f'<a href="{esc(url)}"{rel}>{inner_html}</a>'


def inline(text):
    """Разметка внутри строки. Всё, что не попало в разметку, экранируется."""
    out, pos = [], 0
    for m in INLINE.finditer(text):
        out.append(esc(text[pos:m.start()]))
        pos = m.end()
        if m.group("code"):
            out.append(f"<code>{esc(m.group('code_text').strip())}</code>")
        elif m.group("img"):
            if not m.group("alt").strip():
                raise MarkdownError(f"у картинки {m.group('img')} нет alt-текста")
            out.append(f'<img src="{esc(safe_url(m.group("img")))}" alt="{esc(m.group("alt"))}" loading="lazy" decoding="async">')
        elif m.group("url"):
            out.append(link(m.group("url"), inline(m.group("text"))))
        elif m.group("strong"):
            out.append(f"<strong>{inline(m.group('strong'))}</strong>")
        else:
            out.append(f"<em>{inline(m.group('em'))}</em>")
    out.append(esc(text[pos:]))
    return "".join(out)


def slugify(text, used):
    """Якорь заголовка: буквы и цифры через дефис, повторы получают номер."""
    base = re.sub(r"[^\w]+", "-", text.lower(), flags=re.UNICODE).strip("-") or "section"
    slug, n = base, 2
    while slug in used:
        slug, n = f"{base}-{n}", n + 1
    used.add(slug)
    return slug


def render(text):
    """Markdown → HTML. Заголовок первого уровня занят названием страницы, поэтому и #, и ## дают <h2>."""
    lines = text.replace("\r\n", "\n").split("\n")
    out, used = [], set()
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("```"):                                   # блок кода
            lang = re.sub(r"[^\w+#-]", "", line[3:].strip())
            i += 1
            body = []
            while i < n and not lines[i].startswith("```"):
                body.append(lines[i])
                i += 1
            if i >= n:
                raise MarkdownError("блок кода не закрыт")
            i += 1
            attr = f' data-lang="{esc(lang)}"' if lang else ""
            out.append(f'<pre tabindex="0"{attr}><code>{esc(chr(10).join(body))}</code></pre>')
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", line)                     # заголовок
        if m:
            level = max(2, len(m.group(1)))
            title = m.group(2).strip()
            out.append(f'<h{level} id="{esc(slugify(title, used))}">{inline(title)}</h{level}>')
            i += 1
            continue
        if re.match(r"^(-{3,}|\*{3,})\s*$", line):                    # линия
            out.append("<hr>")
            i += 1
            continue
        if line.startswith(">"):                                     # цитата
            body = []
            while i < n and lines[i].startswith(">"):
                body.append(lines[i][1:].lstrip())
                i += 1
            out.append(f"<blockquote>{render(chr(10).join(body))}</blockquote>")
            continue
        item = re.match(r"^(\s*)([-*]|\d+[.)])\s+(.*)$", line)        # список
        if item:
            tag = "ul" if item.group(2) in "-*" else "ol"
            items = []
            while i < n:
                m = re.match(r"^(\s*)([-*]|\d+[.)])\s+(.*)$", lines[i])
                if m and (m.group(2) in "-*") == (tag == "ul"):
                    items.append(m.group(3))
                elif lines[i].startswith("  ") and lines[i].strip() and items:
                    items[-1] += " " + lines[i].strip()               # продолжение пункта с отступом
                else:
                    break
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
            continue
        para = []                                                    # абзац
        while i < n and lines[i].strip() and not re.match(r"^(```|#{1,4}\s|>|\s*([-*]|\d+[.)])\s|(-{3,}|\*{3,})\s*$)", lines[i]):
            para.append(lines[i].strip())
            i += 1
        out.append(f"<p>{inline(' '.join(para))}</p>")
    return "\n".join(out)


def plain(text):
    """Текст без разметки: для поискового индекса, описаний и команды cat в терминале."""
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"^\s*(#{1,4}|>|[-*]|\d+[.)])\s+", "", text, flags=re.M)
    text = re.sub(r"^(-{3,}|\*{3,})\s*$", "", text, flags=re.M)
    text = re.sub(r"[*`]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def front_matter(text):
    """Отделяет шапку «ключ: значение» между строками --- от тела записи."""
    if not text.startswith("---"):
        return {}, text
    head, sep, body = text[3:].partition("\n---")
    if not sep:
        raise MarkdownError("шапка записи не закрыта строкой ---")
    meta = {}
    for raw in head.strip().split("\n"):
        if raw.strip():
            key, colon, value = raw.partition(":")
            if not colon:
                raise MarkdownError(f"в шапке нет двоеточия: {raw!r}")
            meta[key.strip()] = value.strip()
    return meta, body.lstrip("\n")
