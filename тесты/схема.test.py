"""Проверки самой схемы: она должна ловить поломку, а не только молчать.

    python тесты/схема.test.py
"""

import importlib.util
import json
import os
import shutil
import sys
import tempfile

КОРЕНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРЕНЬ)

import консоль

консоль.настроить()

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


def загрузить(корень):
    путь = os.path.join(корень, "tools", "structure_check.py")
    описание = importlib.util.spec_from_file_location("схема_" + str(abs(hash(корень))), путь)
    модуль = importlib.util.module_from_spec(описание)
    описание.loader.exec_module(модуль)
    return модуль


КОПИЯ = tempfile.mkdtemp(prefix="схема-")
try:
    for папка in ("tools", ".openhands/hooks", ".openhands/rules", ".github/workflows",
                  ".agents/skills/x", "docs", "content", "src/core", "src/ui", "src/theme", "тесты"):
        os.makedirs(os.path.join(КОПИЯ, папка.replace("/", os.sep)), exist_ok=True)
    for файл in ("AGENTS.md", ".mcp.json", "README.md", "build.py", "check.py", "test.py", "консоль.py"):
        открыть = open(os.path.join(КОПИЯ, файл), "w", encoding="utf-8")
        открыть.write("")
        открыть.close()
    shutil.copy(os.path.join(КОРЕНЬ, "tools", "structure_check.py"),
                os.path.join(КОПИЯ, "tools", "structure_check.py"))

    # 1. Рабочий settings.json без verify.py и без запретов — обе беды должны всплыть.
    слепок = {
        "permissions": {"allow": ["Bash(python check.py*)"], "deny": []},
        "hooks": {},
        "rules": [],
    }
    with open(os.path.join(КОПИЯ, ".openhands", "settings.json"), "w", encoding="utf-8") as поток:
        json.dump(слепок, поток, ensure_ascii=False)
    with open(os.path.join(КОПИЯ, ".openhands", "hooks.json"), "w", encoding="utf-8") as поток:
        json.dump({"PreToolUse": []}, поток)  # так писать нельзя: ключ не тот
    with open(os.path.join(КОПИЯ, ".openhands", "settings.local.json"), "w", encoding="utf-8") as поток:
        поток.write("{}")
    with open(os.path.join(КОПИЯ, ".openhands", "hooks", "validate-bash.ps1"), "wb") as поток:
        поток.write(b"\xef\xbb\xbf$command")
    shutil.copy(os.path.join(КОРЕНЬ, ".openhands", "hooks", "validate-bash.ps1"),
                os.path.join(КОПИЯ, ".openhands", "hooks", "validate-bash.ps1"))
    shutil.copy(os.path.join(КОРЕНЬ, ".openhands", "hooks", "validate-write.ps1"),
                os.path.join(КОПИЯ, ".openhands", "hooks", "validate-write.ps1"))
    with open(os.path.join(КОПИЯ, ".github", "workflows", "verify.yml"), "w", encoding="utf-8") as поток:
        поток.write("on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n")
    with open(os.path.join(КОПИЯ, ".agents", "skills", "x", "SKILL.md"), "w", encoding="utf-8") as поток:
        поток.write("---\nname: x\ndescription: d\n---\n")

    модуль = загрузить(КОПИЯ)
    модуль.ошибки.clear()
    модуль.замечания.clear()
    модуль.проверить_settings()
    модуль.проверить_ci()
    модуль.проверить_команды()
    модуль.проверить_hooks_json()
    все = " | ".join(модуль.ошибки)

    проверить("deny без запрета пуша найден", "в deny нет" in все)
    проверить("неразрешённая команда verify.py найдена", "tools/verify.py» не разрешена" in все)
    проверить("чужой ключ PreToolUse в hooks.json найден", "неизвестное событие PreToolUse" in все)
    проверить("workflow без verify.py найден", "не запускает python tools/verify.py" in все)
    проверить("ubuntu-latest — замечание, а не тишина",
              any("windows-latest" in з for з in модуль.замечания))

    # 2. Положительный контроль: настоящий проект проверку проходит.
    настоящий = загрузить(КОРЕНЬ)
    настоящий.ошибки.clear()
    настоящий.замечания.clear()
    настоящий.проверить_settings()
    настоящий.проверить_ci()
    настоящий.проверить_команды()
    проверить("настоящий settings.json проходит", not настоящий.ошибки)
finally:
    shutil.rmtree(КОПИЯ, ignore_errors=True)

print(f"\nпроверок: {проверок}, провалено: {провалено}")
sys.exit(1 if провалено else 0)
