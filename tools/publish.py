"""Публикация сборки на GitHub Pages.

    python tools/publish.py            собрать и выложить
    python tools/publish.py --dry-run  только собрать и показать, что уйдёт

Что делает: собирает `сборка/` через build.py, кладёт в отдельную ветку `gh-pages`
только то, что нужно телефону (приложение, service worker, манифест, иконки),
и отправляет эту ветку в origin. Исходники, документы и личные материалы
в публикацию не попадают: в открытом репозитории лежат только эти пять файлов.

Адрес сайта: https://<владелец>.github.io/<репозиторий>/
Репетитор (один файл с ИИ): https://<владелец>.github.io/<репозиторий>/tutor.html

Ветку `gh-pages` собирает временный репозиторий в системной папке temp —
рабочее дерево проекта не переключается и не засоряется.
"""

import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import консоль

консоль.настроить()

КОРЕНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
СБОРКА = os.path.join(КОРЕНЬ, "сборка")
ТРЕНАЖЁР = os.path.join(СБОРКА, "Тренажёр")

# Что попадает на сайт: имя в сборке → имя на сайте (латиница: адрес без %D0%...).
ФАЙЛЫ = [
    ("index.html", "index.html"),
    ("sw.js", "sw.js"),
    ("manifest.json", "manifest.json"),
    ("icon.svg", "icon.svg"),
    ("apple-touch-icon.png", "apple-touch-icon.png"),
]
РЕПЕТИТОР = ("Репетитор.html", "tutor.html")

ЗАПИСКА = """# Тренажёр английского

Собранная версия приложения. Исходники — в основной ветке репозитория.

- Приложение: https://{владелец}.github.io/{репозиторий}/
- Репетитор одним файлом: https://{владелец}.github.io/{репозиторий}/tutor.html

Правки этой ветки затираются при следующей публикации: `python tools/publish.py`.
"""


def запустить(команды, папка, среда=None):
    готово = subprocess.run(
        команды, cwd=папка, capture_output=True, text=True,
        encoding="utf-8", errors="replace", env=среда or os.environ,
    )
    if готово.returncode != 0:
        raise SystemExit(
            "команда не выполнена: " + " ".join(команды) + "\n"
            + (готово.stdout or "") + (готово.stderr or "")
        )
    return (готово.stdout or "").strip()


def адрес_репозитория():
    явный = [а.split("=", 1)[1] for а in sys.argv[1:] if а.startswith("--repo=")]
    if явный:
        части = явный[0].split("/")
        if len(части) != 2:
            raise SystemExit("--repo ждёт вид владелец/репозиторий")
        return части[0], части[1]
    try:
        ссылка = запустить(["git", "remote", "get-url", "origin"], КОРЕНЬ)
    except SystemExit:
        raise SystemExit("не настроен origin: сначала добавьте репозиторий (git remote add origin ...)")
    чистая = ссылка.replace("https://", "").replace("http://", "")
    if "@" in чистая:
        чистая = чистая.split("@", 1)[1]
    части = чистая.replace(".git", "").rstrip("/").split("/")
    if len(части) < 2:
        raise SystemExit("не разобрать адрес репозитория: " + ссылка)
    return части[-2], части[-1]


def подготовить_папку(владелец, репозиторий):
    папка = tempfile.mkdtemp(prefix="публикация-")
    for имя_в_сборке, имя_на_сайте in ФАЙЛЫ:
        исходник = os.path.join(ТРЕНАЖЁР, имя_в_сборке)
        if not os.path.exists(исходник):
            raise SystemExit("в сборке нет " + имя_в_сборке + ": сначала python build.py")
        shutil.copy2(исходник, os.path.join(папка, имя_на_сайте))
    shutil.copy2(os.path.join(СБОРКА, РЕПЕТИТОР[0]), os.path.join(папка, РЕПЕТИТОР[1]))
    # GitHub Pages по умолчанию прогоняет сайт через Jekyll; пустой .nojekyll это отключает.
    open(os.path.join(папка, ".nojekyll"), "w", encoding="utf-8").close()
    with open(os.path.join(папка, "README.md"), "w", encoding="utf-8", newline="\n") as файл:
        файл.write(ЗАПИСКА.format(владелец=владелец, репозиторий=репозиторий))
    return папка


def собрать():
    print("1/3 build.py")
    вывод = запустить([sys.executable, "build.py"], КОРЕНЬ)
    for строка in вывод.splitlines():
        print("    " + строка)


def выложить(папка, владелец, репозиторий, сухо):
    print(f"2/3 готовим ветку gh-pages для {владелец}/{репозиторий}")
    for имя in sorted(os.listdir(папка)):
        размер = os.path.getsize(os.path.join(папка, имя))
        print(f"    {имя} — {размер // 1024} КБ")

    if сухо:
        print("3/3 сухой прогон: ничего не отправлено")
        print(f"сайт будет: https://{владелец}.github.io/{репозиторий}/")
        return

    готово = ["git", "-c", "user.name=openhands", "-c", "user.email=openhands@all-hands.dev"]
    запустить(["git", "init", "-q", "-b", "gh-pages"], папка)
    запустить(готово + ["add", "-A"], папка)
    запустить(готово + ["commit", "-q", "-m", "Сборка для GitHub Pages"], папка)
    print("3/3 отправляем в origin/gh-pages")
    ссылка = запустить(["git", "remote", "get-url", "origin"], КОРЕНЬ)
    запустить(["git", "push", "--force", ссылка, "HEAD:refs/heads/gh-pages"], папка)
    print(f"готово: https://{владелец}.github.io/{репозиторий}/")
    print(состояние_страниц(владелец, репозиторий))


def состояние_страниц(владелец, репозиторий):
    import github_setup  # локально: github_setup сам импортирует publish

    токен = os.environ.get("GITHUB_TOKEN")
    if not токен:
        return "Pages не проверены: нет GITHUB_TOKEN. Включить — Settings → Pages → ветка gh-pages"
    код, ответ = github_setup.запрос("GET", f"/repos/{владелец}/{репозиторий}/pages", токен)
    if код == 404:
        return "Pages выключены: Settings → Pages → Deploy from a branch → gh-pages / (root)"
    if код != 200:
        return f"Pages: GitHub ответил {код}"
    return f"Pages: {ответ.get('status', '?')}, источник {ответ.get('source', {}).get('branch', '?')}"


def main():
    сухо = "--dry-run" in sys.argv[1:]
    собрать()
    владелец, репозиторий = адрес_репозитория()
    папка = подготовить_папку(владелец, репозиторий)
    try:
        выложить(папка, владелец, репозиторий, сухо)
    finally:
        shutil.rmtree(папка, ignore_errors=True)


if __name__ == "__main__":
    main()
