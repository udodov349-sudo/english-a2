"""Сборка: один источник src/ + content/ -> две упаковки.

    python build.py

Результат:
    сборка/Репетитор.html      один файл целиком
    сборка/Тренажёр/           index.html, sw.js, manifest.json, icon.svg
"""

import json
import os
import re
import hashlib
import sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import консоль

консоль.настроить()

КОРЕНЬ = os.path.dirname(os.path.abspath(__file__))

ЯДРО = [
    "src/core/схема.js",
    "src/core/повторение.js",
    "src/core/день.js",
    "src/core/перенос.js",
    "src/core/ии.js",
]

ИНТЕРФЕЙС = [
    "src/ui/хранилище.js",
    "src/ui/приложение.js",
]

КОНТЕНТ = {
    "слова": ("слова.json", "слова"),
    "грамматика": ("грамматика.json", "темы"),
    "сценарии": ("сценарии.json", "сценарии"),
    "дневник": ("дневник.json", "вопросы"),
    "миссии": ("миссии.json", "миссии"),
    "тексты": ("тексты.json", "тексты"),
}


def читать(относительный):
    with open(os.path.join(КОРЕНЬ, относительный), encoding="utf-8") as файл:
        return файл.read()


def собрать_контент():
    итог = {}
    for ключ, (файл, поле) in КОНТЕНТ.items():
        данные = json.loads(читать(os.path.join("content", файл)))
        итог[ключ] = данные.get(поле, [])
    return итог


def вырезать_логи(код):
    return re.sub(r"^\s*console\.(log|debug|info)\(.*?\);\s*$\n?", "", код, flags=re.MULTILINE)


def версия(код):
    return hashlib.sha1(код.encode("utf-8")).hexdigest()[:8]


def общий_html(контент, код, для_pwa):
    css = читать("src/theme/theme.css")
    данные = json.dumps(контент, ensure_ascii=False)
    подключаемое = '<link rel="manifest" href="manifest.json">\n<link rel="apple-touch-icon" href="apple-touch-icon.png">' if для_pwa else ""
    значок = "data:image/svg+xml," + quote(ИКОНКА.strip(), safe="")
    шаблон = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#12141a">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Английский">
<title>Учёба по английскому</title>
<!--МАНИФЕСТ-->
<link rel="icon" href="<!--ЗНАЧОК-->">
<style>
<!--СТИЛИ-->
</style>
</head>
<body>
<div id="корень"><header class="шапка"><h1>Учёба по английскому</h1><p>загрузка…</p></header></div>
<script>window.КОНТЕНТ = <!--ДАННЫЕ-->;</script>
<script>
<!--КОД-->
</script>
</body>
</html>
"""
    return (шаблон
            .replace("<!--МАНИФЕСТ-->", подключаемое)
            .replace("<!--ЗНАЧОК-->", значок)
            .replace("<!--СТИЛИ-->", css)
            .replace("<!--ДАННЫЕ-->", данные)
            .replace("<!--КОД-->", код.replace("</script", "<\\/script")))


СЕРВИС_РАБОТНИК = """/* Офлайн-кэш Тренажёра. Версия меняется при сборке. */
const КЭШ = 'английский-{версия}';
const ФАЙЛЫ = ['./', './index.html', './manifest.json', './icon.svg'];

self.addEventListener('install', (событие) => {
  /* addAll падает целиком, если сервер отдал хоть один файл с Cache-Control: no-store
     или 404. Тогда офлайн не работает вовсе. Кладём по одному: что получилось — то и есть. */
  событие.waitUntil(
    caches.open(КЭШ)
      .then((кэш) => Promise.all(ФАЙЛЫ.map((файл) => кэш.add(файл).catch(() => null))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (событие) => {
  событие.waitUntil(
    caches.keys()
      .then((ключи) => Promise.all(ключи.filter((к) => к !== КЭШ).map((к) => caches.delete(к))))
      .then(() => self.clients.claim())
  );
});

/* Оболочка приложения: если сети нет, отдаём index.html на любой переход. */
function оболочка() {
  return caches.match('./index.html')
    .then((найдено) => найдено || caches.match('./'))
    .then((найдено) => найдено || Response.error());
}

self.addEventListener('fetch', (событие) => {
  if (событие.request.method !== 'GET') return;
  const переход = событие.request.mode === 'navigate';
  событие.respondWith(
    caches.match(событие.request).then((найдено) => {
      if (найдено) return найдено;
      return fetch(событие.request)
        .then((ответ) => {
          if (ответ && ответ.ok && ответ.type !== 'opaque') {
            const копия = ответ.clone();
            caches.open(КЭШ).then((кэш) => кэш.put(событие.request, копия)).catch(() => {});
          }
          return ответ;
        })
        .catch(() => (переход ? оболочка() : Response.error()));
    })
  );
});
"""

МАНИФЕСТ = {
    "name": "Учёба по английскому",
    "short_name": "Английский",
    "start_url": ".",
    "scope": ".",
    "display": "standalone",
    "orientation": "portrait",
    "background_color": "#12141a",
    "theme_color": "#12141a",
    "lang": "ru",
    "icons": [
        {"src": "icon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any"}
    ],
}

ИКОНКА = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
<rect width="512" height="512" rx="112" fill="#12141a"/>
<rect x="96" y="132" width="320" height="248" rx="28" fill="none" stroke="#6fa8ff" stroke-width="18"/>
<path d="M256 132v248" stroke="#6fa8ff" stroke-width="14"/>
<text x="176" y="292" font-family="Arial, sans-serif" font-size="96" font-weight="700" fill="#e8eaf0" text-anchor="middle">A</text>
<text x="336" y="292" font-family="Arial, sans-serif" font-size="96" font-weight="700" fill="#e8eaf0" text-anchor="middle">Б</text>
</svg>
"""


def записать(путь, текст):
    полный = os.path.join(КОРЕНЬ, путь)
    os.makedirs(os.path.dirname(полный), exist_ok=True)
    with open(полный, "w", encoding="utf-8", newline="\n") as файл:
        файл.write(текст)
    return полный


def main():
    контент = собрать_контент()
    части = [вырезать_логи(читать(ф)) for ф in ЯДРО]
    код_ядра = "\n\n".join(части)
    код_интерфейса = "\n\n".join(вырезать_логи(читать(ф)) for ф in ИНТЕРФЕЙС)
    код = код_ядра + "\n\n" + код_интерфейса

    if re.search(r"(?i)(anthropic|claude)", код):
        raise SystemExit("ОШИБКА: в собранном коде есть следы чужого ИИ-сервиса")

    # Версия = код + контент + шаблон оболочки: любая правка сбрасывает кэш service worker.
    основа = код + json.dumps(контент, ensure_ascii=False, sort_keys=True) + СЕРВИС_РАБОТНИК + ИКОНКА
    номер = версия(основа)
    html = общий_html(контент, код, False)
    путь_репетитор = записать("сборка/Репетитор.html", html)

    html_pwa = общий_html(контент, код, True)
    html_pwa = html_pwa.replace(
        "</body>",
        "<script>if ('serviceWorker' in navigator) { navigator.serviceWorker.register('sw.js').catch(() => {}); }</script>\n</body>",
    )
    путь_тренажёр = записать("сборка/Тренажёр/index.html", html_pwa)
    записать("сборка/Тренажёр/sw.js", СЕРВИС_РАБОТНИК.replace("{версия}", номер))
    записать("сборка/Тренажёр/manifest.json", json.dumps(МАНИФЕСТ, ensure_ascii=False, indent=2))
    записать("сборка/Тренажёр/icon.svg", ИКОНКА)

    размер_репетитор = os.path.getsize(путь_репетитор) / 1024
    размер_тренажёр = os.path.getsize(путь_тренажёр) / 1024
    print(f"версия: {номер}")
    print(f"Репетитор.html: {размер_репетитор:.0f} КБ")
    print(f"Тренажёр/index.html: {размер_тренажёр:.0f} КБ")
    print(f"слов в контенте: {len(контент['слова'])}, тем грамматики: {len(контент['грамматика'])}")
    if размер_репетитор > 900:
        print("ВНИМАНИЕ: файл больше 900 КБ — тяжело для артефакта и телефона")


if __name__ == "__main__":
    main()
