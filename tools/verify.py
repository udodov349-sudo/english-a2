"""Проверка проекта одной командой.

    python tools/verify.py

Порядок: check.py (контент, секреты, код, структура) → test.py (все наборы
тестов) → build.py (пересборка; видно, была ли сборка устаревшей) →
tools/smoke.py (настоящий HTTP: страница, sw.js, manifest, иконка).

Возвращает 0, только если всё зелёное. Любой другой код — есть что чинить.
Скрипт сам обходит ловушку PowerShell с кириллицей в путях: дочерние
процессы запускаются через sys.executable с cwd = корень проекта.
"""

import hashlib
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import консоль

консоль.настроить()

КОРЕНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
СБОРКА = os.path.join(КОРЕНЬ, "сборка")

СРЕДА = dict(os.environ)
СРЕДА["PYTHONIOENCODING"] = "utf-8"
СРЕДА["PYTHONUTF8"] = "1"


def запустить(сценарий, *аргументы):
    """Запуск дочернего скрипта из корня проекта, вывод — строкой."""
    готово = subprocess.run(
        [sys.executable, сценарий, *аргументы],
        cwd=КОРЕНЬ,
        env=СРЕДА,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=600,
    )
    return готово.returncode, готово.stdout


def отпечаток_сборки():
    """Хеши всех файлов сборки: по ним видно, менялась ли она при пересборке."""
    итог = {}
    for папка, _, файлы in os.walk(СБОРКА):
        for имя in sorted(файлы):
            путь = os.path.join(папка, имя)
            with open(путь, "rb") as файл:
                итог[os.path.relpath(путь, СБОРКА)] = hashlib.sha1(файл.read()).hexdigest()
    return итог


def хвост(текст, строк=25):
    строки = [строка for строка in текст.splitlines() if строка.strip()]
    важные = [строка for строка in строки if "ПРОВАЛ" in строка or "ПРОБЛЕМА" in строка or "ОШИБКА" in строка]
    return "\n".join((важные or строки)[-строк:])


def main():
    беды = []
    заметки = []

    print("1/4 check.py — контент, секреты, код, синтаксис, структура")
    код, вывод = запустить("check.py")
    if код != 0:
        беды.append(("check.py", хвост(вывод)))
    else:
        print("    ок")

    print("2/4 build.py — пересборка обеих упаковок")
    до = отпечаток_сборки()
    код, вывод = запустить("build.py")
    if код != 0:
        беды.append(("build.py", хвост(вывод)))
    else:
        после = отпечаток_сборки()
        if до != после:
            заметки.append("Сборка была устаревшей — пересобрана. Это и есть «привести в порядок»: "
                           "в репозиторий надо класть свежую сборку.")
        версия = re.search(r"версия:\s*(\S+)", вывод)
        print("    ок" + (f" — версия {версия.group(1)}" if версия else ""))

    print("3/4 test.py — наборы тестов (по свежей сборке)")
    код, вывод = запустить("test.py")
    сводка = [строка.strip() for строка in вывод.splitlines() if "Файлов:" in строка or "файлов:" in строка]
    if код != 0:
        беды.append(("test.py", хвост(вывод)))
    else:
        print("    ок" + (" — " + сводка[-1] if сводка else ""))

    print("4/4 tools/smoke.py — настоящий HTTP")
    код, вывод = запустить(os.path.join("tools", "smoke.py"))
    if код != 0:
        беды.append(("tools/smoke.py", хвост(вывод)))
    else:
        print("    ок")

    print()
    for заметка in заметки:
        print("ЗАМЕТКА:", заметка)
    if беды:
        print("\nЕСТЬ ЧТО ЧИНИТЬ:")
        for имя, подробности in беды:
            print(f"\n--- {имя}")
            print(подробности)
        print("\nИтог: проект НЕ готов. Причина выше.")
        return 1

    print("Итог: проект готов. Проверки, тесты, сборка и HTTP — зелёные.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
