# Безопасность: что сделано и чего на GitHub Pages сделать нельзя

[English](SECURITY.md) · **Русский**

Сайт статический: нет сервера, базы данных, входа и пользовательских данных. Поэтому главные риски другие:
чужой код на странице, разметка из контента и утечка лишнего в репозиторий.

## Что сделано

| Мера | Где | Чем проверяется |
|---|---|---|
| Никаких сторонних скриптов, шрифтов, CDN и аналитики | весь сайт | тест `test_no_third_party_resources` |
| Content-Security-Policy в `<meta>` на каждой странице: `default-src 'none'`, скрипты и стили только свои, без `unsafe-inline` и `unsafe-eval` | `sitegen/pages.py`, функция `csp` | `test_csp_meta_on_every_page` |
| `'wasm-unsafe-eval'` только на двух страницах с демо | там же | тот же тест |
| Нет встроенных скриптов, стилей, атрибутов `style` и обработчиков `on…` | шаблоны | `test_no_inline_scripts_styles_or_handlers` |
| Весь текст из данных экранируется при сборке; Markdown не пропускает сырой HTML; адреса ссылок проверяются по списку схем | `sitegen/md.py`, `sitegen/pages.py` | `TestEscaping`, `TestMarkdown` |
| Скрипты выводят текст через `textContent`; `innerHTML`, `eval`, `document.write` не используются | `static/js/` | `test_scripts_avoid_dangerous_apis` |
| Модули WebAssembly ничего не импортируют: у кода на C нет доступа к странице и сети | `wasm/` | `test_wasm_modules_have_no_imports` |
| Нет форм с отправкой данных; `form-action 'none'` | шаблоны, CSP | тесты CSP |
| Внешние ссылки с `rel="noopener noreferrer"`; `<meta name="referrer" content="same-origin">` | шаблоны | `test_no_third_party_resources` |
| В CI у задач минимальные права, публикация только из `main` и только после тестов | `.github/workflows/deploy.yml` | — |

## Чего это не даёт

- CSP в `<meta>` слабее CSP в заголовке. Директивы `frame-ancestors`, `report-uri`, `report-to` и `sandbox` в `<meta>` не работают.
  Значит, сайт можно встроить в чужую страницу во фрейме, а о нарушениях политики никто не сообщит.
- Проверки ловят ошибки в шаблонах и данных. Они не защищают от того, кто получил доступ на запись в репозиторий
  или к аккаунту GitHub: он может опубликовать что угодно.
- Service worker кеширует сайт у посетителя. Если опубликовать ошибку, у части людей она останется до следующего визита с сетью.

## Что невозможно на GitHub Pages

GitHub Pages не позволяет задавать свои HTTP-заголовки и правила сервера. Поэтому нельзя:

| Чего нет | Зачем это бывает нужно | Что есть взамен |
|---|---|---|
| `Content-Security-Policy` в заголовке, `frame-ancestors`, отчёты о нарушениях | полная CSP, запрет встраивания во фрейм | CSP в `<meta>` (без этих директив) |
| `X-Frame-Options` | защита от кликджекинга | на сайте нет действий, которые можно выполнить обманным кликом; полной защиты нет |
| `Strict-Transport-Security` со своими параметрами, preload | принудительный HTTPS | настройка «Enforce HTTPS»; для `*.github.io` HSTS задаёт сам GitHub |
| `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, `Cross-Origin-*` | запрет угадывания типов, отключение камеры и геолокации, изоляция | `<meta name="referrer">`; остальное не заменить |
| Свой `Cache-Control` | долгий кеш для файлов с хешем в имени | service worker и папка `assets/<хеш>/` |
| Перенаправления и правила на сервере | переезд страниц, канонический домен | `<meta http-equiv="refresh">` и `404.html` |
| Закрытые разделы, вход по паролю | черновики, личные страницы | всё в репозитории Pages публично; закрытого контента на сайте быть не должно |
| Свои журналы доступа | разбор инцидентов | нет |

## Альтернативы, если этого станет мало

- **Cloudflare перед GitHub Pages** (свой домен, бесплатный тариф): заголовки добавляются правилами Transform Rules.
- **Cloudflare Pages или Netlify** вместо GitHub Pages: заголовки задаются файлом `_headers` в корне сайта. Сборка та же, `python build.py`, публикуется папка `dist/`.
- **Свой сервер** с nginx или Caddy: полный контроль и полная ответственность за обновления.

Пример `_headers` для Cloudflare Pages или Netlify, если будете переезжать:

```
/*
  Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self'; worker-src 'self'; base-uri 'self'; form-action 'none'; frame-ancestors 'none'
  X-Content-Type-Options: nosniff
  Referrer-Policy: same-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=()
  Strict-Transport-Security: max-age=31536000
/ru/projects/life-wasm/*
  Content-Security-Policy: default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self'; worker-src 'self'; base-uri 'self'; form-action 'none'; frame-ancestors 'none'
```

Пример не проверялся на живом хостинге: сверьте синтаксис с документацией выбранной площадки.

## Что стоит сделать в настройках GitHub

- Включить двухфакторную аутентификацию в аккаунте: это главная защита сайта.
- В репозитории включить защиту ветки `main` (запрет force push), если будете работать не один.
- В Settings → Actions → General оставить для `GITHUB_TOKEN` права только на чтение (workflow сам запрашивает нужное).
- Закрепить версии actions по хешу коммита вместо тега, если нужна защита от подмены тега. Сейчас в workflow стоят теги `v4`, `v5`.
