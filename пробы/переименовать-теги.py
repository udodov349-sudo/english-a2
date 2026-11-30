import re

ПУТЬ = "src/ui/приложение.js"
s = open(ПУТЬ, encoding="utf-8").read()

s = re.sub(r'<ответ class="([^"]*)">', r'<div class="ответ \1">', s)
s = re.sub(r'<чип class="([^"]*)">', r'<span class="чип \1">', s)
s = s.replace('<a чип href=', '<a class="чип" href=')

m = [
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

for тег, открытие, закрытие in m:
    s = re.sub("<" + re.escape(тег) + r"(?=[\s>/])", открытие[:-1], s)
    s = re.sub("</" + re.escape(тег) + r"\s*>", закрытие, s)

open(ПУТЬ, "w", encoding="utf-8", newline="\n").write(s)

осталось = [т for т, _, _ in m if "<" + т in s or "</" + т in s]
print("осталось своих тегов:", осталось)
print("header:", s.count('<header class="шапка">'), "section:", s.count('<section class="карточка">'))
print("div.ответ:", s.count('class="ответ'), "span.чип:", s.count('class="чип'))
