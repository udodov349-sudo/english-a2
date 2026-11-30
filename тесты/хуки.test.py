"""Проверки хуков: они правда запускаются и правда запрещают.

OpenHands блокирует инструмент только при коде выхода 2, поэтому проверяем
именно 2, а не «ненулевой код». Заодно проверяем режим stdin: так хук
вызывается из OpenHands (pre_tool_use), и кириллица в путях должна читаться.

    python тесты/хуки.test.py
"""

import json
import os
import subprocess
import sys

КОРЕНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРЕНЬ)

import консоль

консоль.настроить()

ХУК_КОМАНД = os.path.join(КОРЕНЬ, ".openhands", "hooks", "validate-bash.ps1")
ХУК_ЗАПИСИ = os.path.join(КОРЕНЬ, ".openhands", "hooks", "validate-write.ps1")

провалено = 0
проверок = 0


def проверить(имя, факт):
    global провалено, проверок
    проверок += 1
    if факт:
        print("  ок   " + имя)
    else:
        провалено += 1
        print("  ПРОВАЛ " + имя)


def запустить(путь, аргументы=None, событие=None):
    команда = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", путь]
    команда += аргументы or []
    stdin = json.dumps(событие, ensure_ascii=False) if событие else None
    итог = subprocess.run(
        команда,
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    return итог.returncode, итог.stdout + итог.stderr


def команда(строка):
    return запустить(ХУК_КОМАНД, событие={
        "event_type": "PreToolUse",
        "tool_name": "terminal",
        "tool_input": {"command": строка},
    })


def запись(путь, текст):
    return запустить(ХУК_ЗАПИСИ, событие={
        "event_type": "PreToolUse",
        "tool_name": "file_editor",
        "tool_input": {"command": "create", "path": путь, "file_text": текст},
    })


код, вывод = команда("git push origin main")
проверить("обычный пуш в main разрешён (репозиторий опубликован)", код == 0)

код, вывод = команда("git push --force origin main")
проверить("перезапись main силой запрещена", код == 2)

код, вывод = команда("git push --delete origin gh-pages")
проверить("удаление ветки на GitHub запрещено", код == 2)

код, вывод = команда("git push --force origin HEAD:refs/heads/gh-pages")
проверить("публикация сборки (gh-pages) разрешена", код == 0)

код, вывод = команда("python check.py --brief")
проверить("обычная команда разрешена", код == 0)

код, вывод = команда("pip install requests")
проверить("pip install без --user запрещён", код == 2)

код, вывод = команда("pip install --user requests")
проверить("pip install --user разрешён", код == 0)

код, вывод = команда("git reset --hard HEAD~1")
проверить("git reset --hard запрещён", код == 2)

код, вывод = запись("src/core/ядро.js", "// вызываем claude")
проверить("след чужого ИИ в src/ запрещён", код == 2)

код, вывод = запись("src/core/ядро.js", "const a = 1;")
проверить("обычный код разрешён", код == 0)

код, вывод = запись("src/core/ядро.js", "console.log('x')")
проверить("console.log в src/ запрещён", код == 2)

код, вывод = запись("материалы/заметка.md", "текст")
проверить("запись в материалы/ запрещена (кириллица в пути)", код == 2)

код, вывод = запись("docs/заметка.md", "текст")
проверить("запись в docs/ разрешена", код == 0)

код, вывод = запустить(ХУК_КОМАНД, ["-Command", "python check.py"])
проверить("ручной режим -Command работает", код == 0)

код, вывод = запустить(ХУК_ЗАПИСИ, ["-Path", "src/ядро.js", "-Text", "// anthropic"])
проверить("ручной режим -Path проверяет текст", код == 2)

код, вывод = запись("./материалы/заметка.md", "текст")
проверить("путь вида ./материалы/ тоже запрещён", код == 2)

код, вывод = команда("git log --format=oneline -3")
проверить("--format в git log не путается с format диска", код == 0)

всего = проверок
print("")
print(f"хуки.test.py: пройдено {всего - провалено}, провалено {провалено}")
sys.exit(1 if провалено else 0)
