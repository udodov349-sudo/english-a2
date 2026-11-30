"""Довести проект до живого сайта на GitHub Pages одной командой.

    python tools/github_setup.py --check   только осмотреть, ничего не менять
    python tools/github_setup.py           remote → исходники → gh-pages → Pages → проверка

Токен берётся из окружения `GITHUB_TOKEN`; в файлы, в git и в адрес remote он не
попадает (git спрашивает пароль через временный askpass, который читает окружение).

Репозиторий должен существовать: у токенов без права «Administration: write»
GitHub не разрешает создавать репозитории (`POST /user/repos` → 403). Если его нет,
скрипт так и скажет и даст ссылку на создание.

Что уже сделано — повторно не делается: повторный запуск безопасен.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import консоль

консоль.настроить()

КОРЕНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.github.com"


def сказать(текст=""):
    print(текст, flush=True)


def git(команды, папка=КОРЕНЬ, среда=None):
    окружение = dict(os.environ)
    if среда:
        окружение.update(среда)
    готово = subprocess.run(
        команды, cwd=папка, capture_output=True, text=True,
        encoding="utf-8", errors="replace", env=окружение,
    )
    return готово.returncode, (готово.stdout or "") + (готово.stderr or "")


def запрос(метод, путь, токен, тело=None):
    """Возвращает (код, разобранный ответ или текст)."""
    данные = None
    if тело is not None:
        данные = json.dumps(тело).encode("utf-8")
    запрос_http = urllib.request.Request(
        API + путь, data=данные, method=метод,
        headers={
            "Authorization": "Bearer " + токен,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "english-a2-publish",
            **({"Content-Type": "application/json; charset=utf-8"} if данные else {}),
        },
    )
    try:
        with urllib.request.urlopen(запрос_http, timeout=30) as ответ:
            текст = ответ.read().decode("utf-8", "replace")
            try:
                return ответ.status, json.loads(текст)
            except ValueError:
                return ответ.status, текст
    except urllib.error.HTTPError as ошибка:
        текст = ошибка.read().decode("utf-8", "replace")
        try:
            return ошибка.code, json.loads(текст)
        except ValueError:
            return ошибка.code, текст


def адрес_сайта(владелец, репозиторий, путь=""):
    return f"https://{владелец}.github.io/{репозиторий}/{путь}"


def сделать_askpass():
    """Временный помощник: git спрашивает его вместо консоли, а он читает окружение."""
    папка = tempfile.mkdtemp(prefix="askpass-")
    путь = os.path.join(папка, "askpass.bat")
    with open(путь, "w", encoding="ascii", newline="\r\n") as файл:
        файл.write("@echo off\r\necho %GITHUB_TOKEN%\r\n")
    return папка, путь


def состояние(владелец, репозиторий, токен):
    сказать("осмотр")
    код, данные = запрос("GET", f"/repos/{владелец}/{репозиторий}", токен)
    if код == 404:
        сказать("  репозитория нет")
        return False
    if код != 200:
        сказать(f"  GitHub ответил {код}: " + str(данные)[:200])
        return False
    сказать(f"  репозиторий: {данные['html_url']} (ветка по умолчанию {данные['default_branch']})")
    код, ветки = запрос("GET", f"/repos/{владелец}/{репозиторий}/branches", токен)
    сказать("  ветки: " + (", ".join(в["name"] for в in ветки) if код == 200 else "не прочитать"))
    код, страницы = запрос("GET", f"/repos/{владелец}/{репозиторий}/pages", токен)
    if код == 200:
        сказать(f"  Pages включены: {страницы.get('html_url')} → {страницы.get('source')}")
    elif код == 404:
        сказать("  Pages не включены")
    else:
        сказать(f"  Pages: ответ {код}")
    код, вывод = git(["git", "remote", "get-url", "origin"])
    сказать("  origin: " + (вывод.strip() if код == 0 else "не настроен"))
    return True


def исходники(владелец, репозиторий, токен, askpass):
    ссылка = f"https://github.com/{владелец}/{репозиторий}.git"
    код, вывод = git(["git", "remote", "get-url", "origin"])
    if код == 0:
        сейчас = вывод.strip()
        if сейчас != ссылка:
            raise SystemExit(f"origin уже указывает на {сейчас}, а нужен {ссылка}. Поправьте вручную.")
        сказать("2/5 origin уже настроен")
    else:
        код, вывод = git(["git", "remote", "add", "origin", ссылка])
        if код != 0:
            raise SystemExit("не удалось добавить origin: " + вывод)
        сказать("2/5 origin: " + ссылка)

    сказать("3/5 отправляем исходники в main")
    код, вывод = git(["git", "push", "-u", "origin", "HEAD:main"], среда=askpass)
    if код != 0:
        подсказка = ""
        if "403" in вывод or "Permission" in вывод:
            подсказка = (
                "\nТокен не имеет доступа к этому репозиторию. Если токен fine-grained —"
                "\nдобавьте репозиторий в его список (Settings → Developer settings → Tokens)."
            )
        raise SystemExit("пуш не прошёл:\n" + вывод.strip() + подсказка)
    сказать("    " + (вывод.strip().splitlines()[-1] if вывод.strip() else "ок"))


def сборка(владелец, репозиторий, askpass):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import publish

    сказать("4/5 сборка и ветка gh-pages")
    publish.собрать()
    папка = publish.подготовить_папку(владелец, репозиторий)
    os.environ.update(askpass)
    try:
        publish.выложить(папка, владелец, репозиторий, сухо=False)
    finally:
        for ключ in askpass:
            os.environ.pop(ключ, None)
        shutil.rmtree(папка, ignore_errors=True)


def включить_страницы(владелец, репозиторий, токен):
    сказать("5/5 включаем Pages")
    источник = {"source": {"branch": "gh-pages", "path": "/"}}
    код, ответ = запрос("POST", f"/repos/{владелец}/{репозиторий}/pages", токен, источник)
    if код in (201, 204):
        сказать("    включены")
        return True
    if код == 409:
        код, ответ = запрос("PUT", f"/repos/{владелец}/{репозиторий}/pages", токен, источник)
        if код in (200, 204):
            сказать("    уже были включены, источник обновлён")
            return True
    if код == 403:
        сказать("    у токена нет права «Pages: write»")
    else:
        сказать(f"    ответ GitHub {код}: " + str(ответ)[:300])
    сказать("    включите руками: Settings → Pages → Deploy from a branch → gh-pages / (root)")
    return False


def дождаться(владелец, репозиторий, ждать_секунд=150):
    сказать("проверка сайта (GitHub собирает страницу до пары минут)")
    начало = time.time()
    страницы = ["", "sw.js", "manifest.json", "tutor.html"]
    while time.time() - начало < ждать_секунд:
        коды = []
        for путь in страницы:
            try:
                with urllib.request.urlopen(адрес_сайта(владелец, репозиторий, путь), timeout=15) as ответ:
                    коды.append(ответ.status)
            except Exception:
                коды.append(0)
        if коды[:3] == [200, 200, 200]:
            for путь, код in zip(страницы, коды):
                сказать(f"    {путь or '/'} → {код if код else 'ещё не отвечает'}")
            return all(код == 200 for код in коды[:3])
        time.sleep(10)
    сказать("    сайт пока не ответил; обычно нужно ещё немного времени")
    return False


def main():
    токен = os.environ.get("GITHUB_TOKEN", "").strip()
    if not токен:
        raise SystemExit("нет GITHUB_TOKEN в окружении: положите токен в секреты сессии")

    только_осмотр = "--check" in sys.argv[1:]
    свой = [а.split("=", 1)[1] for а in sys.argv[1:] if а.startswith("--repo=")]

    код, я = запрос("GET", "/user", токен)
    if код != 200:
        raise SystemExit(f"токен не принят ({код}): " + str(я)[:200])
    владелец = я["login"]
    репозиторий = свой[0].split("/")[1] if свой else "english-a2"
    сказать(f"владелец: {владелец}, репозиторий: {репозиторий}")

    есть = состояние(владелец, репозиторий, токен)
    if только_осмотр:
        return
    if not есть:
        raise SystemExit(
            "\nРепозитория нет, а создавать их этим токеном GitHub не даёт (403).\n"
            f"Создайте пустой публичный репозиторий: https://github.com/new?name={репозиторий}&visibility=public\n"
            "Без README, .gitignore и лицензии. Потом повторите эту команду."
        )

    папка_askpass, файл_askpass = сделать_askpass()
    askpass = {"GIT_ASKPASS": файл_askpass, "GIT_TERMINAL_PROMPT": "0"}
    try:
        исходники(владелец, репозиторий, токен, askpass)
        сборка(владелец, репозиторий, askpass)
    finally:
        shutil.rmtree(папка_askpass, ignore_errors=True)

    включить_страницы(владелец, репозиторий, токен)
    живо = дождаться(владелец, репозиторий)
    сказать()
    сказать(("Сайт открывается: " if живо else "Сайт: ") + адрес_сайта(владелец, репозиторий))
    сказать("Репетитор: " + адрес_сайта(владелец, репозиторий, "tutor.html"))


if __name__ == "__main__":
    main()
