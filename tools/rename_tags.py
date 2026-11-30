"""Перевод разметки со своих тегов на стандартные HTML. Запуск: python tools/rename_tags.py"""

import os
import re

КОРЕНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ПУТЬ = os.path.join(КОРЕНЬ, "src", "ui", "приложение.js")

ЗАМЕНЫ = [
    ("шапка", '<header class="шапка">', "</header>"),
    ("карточка", '<section class="карточка">', "</section>"),
    ("подпись", '<p class="подпись">', "</p>"),
    ("ряд", '<div class="ряд">', "</div>"),
    ("слово-карточка", '<div class="слово-карточка">', "</div>"),
    ("чипы", '<div class="чипы">', "</div>"),
    ("чип", '<span class="чип">', "</span>"),
    ("список-строк", '<div class="строка">', "</div>"),
    ("ответ", '<div class="ответ">', "</div>"),
    ("навигация", '<nav class="навигация">', "</nav>"),
    ("шпаргалка", '<p class="шпаргалка">', "</p>"),
    ("метка", '<label class="метка">', "</label>"),
    ("кнопка", "<button>", "</button>"),
]


def main():
    with open(ПУТЬ, encoding="utf-8") as файл:
        текст = файл.read()

    текст = re.sub(r'<ответ class="([^"]*)">', r'<div class="ответ \1">', текст)
    текст = re.sub(r'<чип class="([^"]*)">', r'<span class="чип \1">', текст)
    текст = текст.replace("<a чип href=", '<a class="чип" href=')

    for тег, открытие, закрытие in ЗАМЕНЫ:
        текст = re.sub("<" + re.escape(тег) + r"(?=[\s>/])", открытие[:-1], текст)
        текст = re.sub("</" + re.escape(тег) + r"\s*>", закрытие, текст)

    with open(ПУТЬ, "w", encoding="utf-8", newline="\n") as файл:
        файл.write(текст)

    осталось = [т for т, _, _ in ЗАМЕНЫ if "<" + т in текст or "</" + т in текст]
    print("осталось своих тегов:", осталось)


if __name__ == "__main__":
    main()
