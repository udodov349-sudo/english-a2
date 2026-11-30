"""Проверка собранной страницы через настоящий HTTP.

    python tools/smoke.py [порт]

Если сервер ещё не запущен, скрипт поднимет tools/serve.py сам и погасит его
после проверки. Скрипт находит папку тренажёра сам, поэтому кириллица
не проходит через аргументы PowerShell.
"""

import os
import re
import socket
import subprocess
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import консоль

консоль.настроить()

КОРЕНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ПАПКА_СБОРКИ = os.path.join(КОРЕНЬ, "сборка")
ПОРТ = int(sys.argv[1]) if len(sys.argv) > 1 else 8777


def порт_открыт():
    with socket.socket() as гнездо:
        гнездо.settimeout(0.5)
        return гнездо.connect_ex(("127.0.0.1", ПОРТ)) == 0


def поднять_сервер():
    процесс = subprocess.Popen(
        [sys.executable, os.path.join(КОРЕНЬ, "tools", "serve.py"), str(ПОРТ)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(50):
        if порт_открыт():
            return процесс
        time.sleep(0.2)
    процесс.terminate()
    raise SystemExit(f"сервер на порту {ПОРТ} не поднялся")



def найти_тренажёр():
    for имя in os.listdir(ПАПКА_СБОРКИ):
        полный = os.path.join(ПАПКА_СБОРКИ, имя)
        if os.path.isdir(полный) and os.path.exists(os.path.join(полный, "index.html")):
            return имя
    raise SystemExit("не нашёл папку тренажёра в сборке")


def получить(путь):
    адрес = f"http://localhost:{ПОРТ}/" + urllib.parse.quote(путь)
    with urllib.request.urlopen(адрес, timeout=10) as ответ:
        return ответ.status, ответ.read().decode("utf-8")


def main():
    свой_сервер = None
    if not порт_открыт():
        свой_сервер = поднять_сервер()
    try:
        return проверить()
    finally:
        if свой_сервер:
            свой_сервер.terminate()
            свой_сервер.wait(timeout=5)


def проверить():
    папка = найти_тренажёр()
    статус, html = получить(f"{папка}/index.html")
    print(f"страница: {статус}, {len(html)} символов")

    проблемы = []
    свои_теги = ["шапка", "карточка", "подпись", "список-строк", "навигация", "чип", "ряд"]
    for тег in свои_теги:
        if f"<{тег}" in html or f"</{тег}" in html:
            проблемы.append(f"остался свой тег <{тег}>")

    for обязательный in ["<header class=", "<nav class=", "<button", "<section class="]:
        if обязательный not in html:
            проблемы.append(f"нет обязательной разметки: {обязательный}")

    if not re.search(r"window\.КОНТЕНТ\s*=", html):
        проблемы.append("нет встроенного контента")
    if "manifest.json" not in html:
        проблемы.append("нет ссылки на manifest.json")
    if "sw.js" not in html:
        проблемы.append("нет регистрации service worker")

    статус_sw, sw = получить(f"{папка}/sw.js")
    if статус_sw != 200 or "caches.open" not in sw:
        проблемы.append("sw.js не отдаётся или пустой")
    статус_manifest, манифест = получить(f"{папка}/manifest.json")
    if статус_manifest != 200 or '"start_url"' not in манифест:
        проблемы.append("manifest.json не отдаётся или неверный")

    адрес_иконки = f"http://localhost:{ПОРТ}/" + urllib.parse.quote(f"{папка}/apple-touch-icon.png")
    try:
        with urllib.request.urlopen(адрес_иконки, timeout=10) as ответ:
            значок = ответ.read()
            if ответ.status != 200 or not значок.startswith(b"\x89PNG"):
                проблемы.append("apple-touch-icon.png не отдаётся или это не PNG")
    except Exception:
        проблемы.append("apple-touch-icon.png отсутствует — iOS покажет пустой значок")

    if проблемы:
        print("ПРОБЛЕМЫ:")
        for проблема in проблемы:
            print(" -", проблема)
        return 1
    print("страница, sw.js и manifest.json отдаются, своих тегов нет")
    return 0


if __name__ == "__main__":
    sys.exit(main())
