"""Проверка структуры проекта: обязательные узлы схемы, settings.json, навыки,
роли, сценарии, хуки, устаревшие имена.

    python tools/structure_check.py
    python tools/structure_check.py --brief

Код выхода 0 — всё на месте, 1 — есть расхождения.
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import консоль

консоль.настроить()

КОРЕНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ПРОПУСК = {".git", "node_modules", "__pycache__", "graphify-out", "материалы", "сборка"}

ОБЯЗАТЕЛЬНЫЕ_ПАПКИ = [
    ".openhands",
    ".openhands/rules",
    ".openhands/commands",
    ".openhands/agents",
    ".openhands/hooks",
    ".agents/skills",
    ".github",
    "content",
    "src/core",
    "src/ui",
    "src/theme",
    "тесты",
    "tools",
    "docs",
]

# В схему не входят личные пути владельца — их нет на чистом клоне: `отчёты/`,
# `AGENTS.local.md`, `.openhands/settings.local.json`, `материалы/`, `сборка/`.
# Проверка обязана быть зелёной и в git-клоне, и на GitHub Actions.

ОБЯЗАТЕЛЬНЫЕ_ФАЙЛЫ = [
    "AGENTS.md",
    ".mcp.json",
    ".openhands/settings.json",
    ".openhands/rules/code-style.md",
    ".openhands/rules/testing.md",
    ".openhands/rules/content.md",
    ".openhands/rules/data.md",
    ".openhands/rules/api-conventions.md",
    ".openhands/commands/review.md",
    ".openhands/commands/fix-issue.md",
    ".openhands/commands/add-words.md",
    ".openhands/commands/release.md",
    ".openhands/agents/code-reviewer.md",
    ".openhands/agents/content-auditor.md",
    ".openhands/agents/security-auditor.md",
    ".openhands/hooks.json",
    ".openhands/hooks/validate-bash.ps1",
    ".openhands/hooks/validate-write.ps1",
    ".github/workflows/verify.yml",
    ".agents/skills/lesson-builder/SKILL.md",
    ".agents/skills/content-check/SKILL.md",
    ".agents/skills/ai-provider/SKILL.md",
    ".agents/skills/deploy/SKILL.md",
    ".agents/skills/deploy/deploy-config.md",
    "docs/описание-проекта.md",
    "docs/план-работы.md",
    "docs/факты-среды.md",
    "docs/установка.md",
    "docs/публикация.md",
    "README.md",
    "консоль.py",
    "build.py",
    "check.py",
    "test.py",
    "tools/serve.py",
    "tools/smoke.py",
    "tools/publish.py",
    "tools/github_setup.py",
    "tools/structure_check.py",
]

УСТАРЕВШИЕ_ИМЕНА = {
    "проверка.py": "check.py",
    "сборка.py": "build.py",
    "команда.py": "сценарий из .openhands/commands/",
    "ai.js": "ии.js",
}

# Гейт 4 в AGENTS.md: эти два файла правит только владелец, поэтому старые имена
# в них — замечание, а не ошибка проверки.
ЗАКРЫТЫЕ_ДОКУМЕНТЫ = {"docs/план-работы.md", "docs/описание-проекта.md"}

ошибки = []
замечания = []


def есть(относительный):
    return os.path.exists(os.path.join(КОРЕНЬ, относительный))


def проверить_узлы():
    for папка in ОБЯЗАТЕЛЬНЫЕ_ПАПКИ:
        if not os.path.isdir(os.path.join(КОРЕНЬ, папка)):
            ошибки.append(f"нет папки схемы: {папка}")
    for файл in ОБЯЗАТЕЛЬНЫЕ_ФАЙЛЫ:
        if not есть(файл):
            ошибки.append(f"нет файла схемы: {файл}")
    if os.path.isdir(os.path.join(КОРЕНЬ, ".openhands", "skills")):
        ошибки.append("навыки лежат в .openhands/skills — OpenHands читает .agents/skills")
    if os.path.isdir(os.path.join(КОРЕНЬ, ".claude")):
        замечания.append("остался .claude/ — снести можно только через карантин и по «да» владельца")


def прочитать_json(относительный):
    try:
        with open(os.path.join(КОРЕНЬ, относительный), encoding="utf-8") as файл:
            return json.load(файл), None
    except (OSError, ValueError) as ошибка:
        return None, str(ошибка)


def проверить_settings():
    данные, ошибка = прочитать_json(".openhands/settings.json")
    if ошибка:
        ошибки.append(".openhands/settings.json не читается: " + ошибка)
        return
    for путь in данные.get("rules", []):
        if not есть(путь):
            ошибки.append(f"settings.json: правило {путь} не существует")
    hooks = данные.get("hooks", {})
    for ключ, команда in hooks.items():
        for путь_скрипта in re.findall(r"[\w./\\-]+\.ps1", str(команда)):
            if not есть(путь_скрипта.replace("\\", "/")):
                ошибки.append(f"settings.json: хук {ключ} указывает на {путь_скрипта}, файла нет")
    for правило in данные.get("permissions", {}).get("allow", []):
        находка = re.match(r"Bash\(python ([^\s*]+)", правило)
        if находка and not есть(находка.group(1)):
            ошибки.append(f"settings.json: разрешение на {находка.group(1)}, файла нет")
    запреты = данные.get("permissions", {}).get("deny", [])
    for нужный in ("Write(материалы/**)", "Bash(git push --force*)", "Bash(git push --delete*)"):
        if нужный not in запреты:
            ошибки.append(f"settings.json: в deny нет {нужный}")


def проверить_заголовки(папка, обязательные_поля):
    полный = os.path.join(КОРЕНЬ, папка)
    if not os.path.isdir(полный):
        return
    for имя in sorted(os.listdir(полный)):
        if not имя.endswith(".md"):
            continue
        with open(os.path.join(полный, имя), encoding="utf-8") as файл:
            текст = файл.read()
        шапка = re.match(r"^---\n(.*?)\n---", текст, re.S)
        if not шапка:
            ошибки.append(f"{папка}/{имя}: нет шапки с полями")
            continue
        for поле in обязательные_поля:
            if not re.search(rf"^{поле}\s*:", шапка.group(1), re.M):
                ошибки.append(f"{папка}/{имя}: в шапке нет поля «{поле}»")


def проверить_хуки():
    """PowerShell 5.1 читает .ps1 без BOM как ANSI: кириллица внутри превращается в мусор."""
    папка = os.path.join(КОРЕНЬ, ".openhands", "hooks")
    if not os.path.isdir(папка):
        return
    for имя in sorted(os.listdir(папка)):
        if not имя.endswith(".ps1"):
            continue
        путь = os.path.join(папка, имя)
        with open(путь, "rb") as файл:
            первые = файл.read(3)
        if первые != b"\xef\xbb\xbf":
            ошибки.append(f".openhands/hooks/{имя}: нет BOM UTF-8 — PowerShell 5.1 сломает кириллицу")
        with open(путь, encoding="utf-8-sig", errors="ignore") as файл:
            текст = файл.read()
        if re.search(r"\$[А-Яа-яЁё]", текст):
            ошибки.append(f".openhands/hooks/{имя}: кириллица в имени переменной — пишите латиницей")


def проверить_hooks_json():
    """OpenHands читает хуки только из .openhands/hooks.json — settings.json он не смотрит."""
    данные, ошибка = прочитать_json(".openhands/hooks.json")
    if ошибка:
        ошибки.append(".openhands/hooks.json не читается: " + ошибка)
        return
    события = ("pre_tool_use", "post_tool_use", "user_prompt_submit",
               "session_start", "session_end", "stop")
    for ключ in данные:
        if ключ not in события:
            ошибки.append(f"hooks.json: неизвестное событие {ключ} — OpenHands его не прочитает")
    подключено = 0
    for событие in события:
        for группа in данные.get(событие, []):
            if not isinstance(группа, dict) or "hooks" not in группа:
                ошибки.append(f"hooks.json: в {событие} группа без ключа hooks")
                continue
            if not группа.get("matcher"):
                ошибки.append(f"hooks.json: в {событие} пустой matcher — хук не привяжется к инструменту")
            for хук in группа["hooks"]:
                подключено += 1
                команда = str(хук.get("command", ""))
                if хук.get("type", "command") != "command":
                    continue
                if not команда:
                    ошибки.append(f"hooks.json: в {событие} хук без команды")
                    continue
                for путь_скрипта in re.findall(r"[\w./\\-]+\.ps1", команда):
                    if not есть(путь_скрипта.replace("\\", "/")):
                        ошибки.append(f"hooks.json: команда ссылается на {путь_скрипта}, файла нет")
    if not подключено:
        замечания.append("hooks.json пуст — защиты от пуша и записи в материалы нет")


def проверить_навыки():
    корень_навыков = os.path.join(КОРЕНЬ, ".agents", "skills")
    for имя in sorted(os.listdir(корень_навыков)):
        путь = os.path.join(корень_навыков, имя)
        if not os.path.isdir(путь):
            continue
        файл = os.path.join(путь, "SKILL.md")
        if not os.path.exists(файл):
            ошибки.append(f".agents/skills/{имя}: нет SKILL.md")
            continue
        with open(файл, encoding="utf-8") as поток:
            текст = поток.read()
        шапка = re.match(r"^---\n(.*?)\n---", текст, re.S)
        if not шапка:
            ошибки.append(f".agents/skills/{имя}/SKILL.md: нет шапки name/description")
            continue
        if not re.search(r"^name\s*:\s*" + re.escape(имя), шапка.group(1), re.M):
            ошибки.append(f".agents/skills/{имя}/SKILL.md: name не совпадает с папкой")
        if not re.search(r"^description\s*:\s*\S", шапка.group(1), re.M):
            ошибки.append(f".agents/skills/{имя}/SKILL.md: пустое description")


def проверить_имена():
    шаблон = re.compile("|".join(re.escape(имя) for имя in УСТАРЕВШИЕ_ИМЕНА))
    for папка, подпапки, файлы in os.walk(КОРЕНЬ):
        подпапки[:] = [п for п in подпапки if п not in ПРОПУСК]
        for имя in файлы:
            if not имя.lower().endswith((".md", ".json", ".py", ".ps1", ".js")):
                continue
            путь = os.path.join(папка, имя)
            относительный = os.path.relpath(путь, КОРЕНЬ).replace("\\", "/")
            with open(путь, encoding="utf-8", errors="ignore") as файл:
                for номер, строка in enumerate(файл, 1):
                    найдено = шаблон.search(строка)
                    if not найдено:
                        continue
                    старое = найдено.group(0)
                    if относительный == "tools/structure_check.py":
                        continue
                    запись = (
                        f"{относительный}:{номер}: устаревшее имя {старое} → {УСТАРЕВШИЕ_ИМЕНА[старое]}"
                    )
                    if относительный in ЗАКРЫТЫЕ_ДОКУМЕНТЫ:
                        замечания.append(запись + " (правка — только по «да» владельца)")
                    else:
                        ошибки.append(запись)


def проверить_ci():
    """Гейт на GitHub — часть схемы: если workflow перестанет звать verify.py, проект тихо поедет."""
    относительный = ".github/workflows/verify.yml"
    if not есть(относительный):
        return
    with open(os.path.join(КОРЕНЬ, относительный), encoding="utf-8") as файл:
        текст = файл.read()
    if "tools/verify.py" not in текст:
        ошибки.append("verify.yml: workflow не запускает python tools/verify.py")
    if "windows-latest" not in текст:
        замечания.append("verify.yml: не windows-latest — хуки на PowerShell в CI не проверятся")


def проверить_команды():
    """Команды из AGENTS.md раздел 0 должны быть разрешены в settings.json, иначе агент упрётся в отказ."""
    данные, ошибка = прочитать_json(".openhands/settings.json")
    if ошибка:
        return
    разрешено = " ".join(данные.get("permissions", {}).get("allow", []))
    for команда in ("check.py", "build.py", "test.py", "tools/verify.py",
                    "tools/smoke.py", "tools/serve.py", "tools/publish.py",
                    "tools/github_setup.py"):
        if f"python {команда}" not in разрешено:
            ошибки.append(f"settings.json: команда «python {команда}» не разрешена, а описана в AGENTS.md")


def main():
    кратко = "--brief" in sys.argv[1:]
    проверить_узлы()
    проверить_settings()
    проверить_ci()
    проверить_команды()
    проверить_заголовки(".openhands/agents", ["роль"])
    проверить_заголовки(".openhands/commands", ["команда", "что делает"])
    проверить_хуки()
    проверить_hooks_json()
    проверить_навыки()
    проверить_имена()

    for замечание in замечания:
        print("ЗАМЕЧАНИЕ:", замечание)

    if ошибки:
        for ошибка in ошибки:
            print("ОШИБКА:", ошибка)
        print(f"\nРасхождений со схемой: {len(ошибки)}")
        return 1
    if not кратко:
        print(f"Папок схемы: {len(ОБЯЗАТЕЛЬНЫЕ_ПАПКИ)}, файлов схемы: {len(ОБЯЗАТЕЛЬНЫЕ_ФАЙЛЫ)}")
        print("Навыки, роли, сценарии, settings.json — на месте.")
        if замечания:
            print(f"Закрытых документов с устаревшими именами: {len(замечания)} — не блокирует.")
    print("Структура соответствует схеме.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
