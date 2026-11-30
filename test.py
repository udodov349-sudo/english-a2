"""Запуск всех тестов проекта.

    python test.py

Ищет файлы *.test.js и *.test.py в папке тесты и запускает их по одному.
Код выхода 0 — все прошли.
"""

import glob
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import консоль

консоль.настроить()

КОРЕНЬ = os.path.dirname(os.path.abspath(__file__))


def main():
    файлы = sorted(glob.glob(os.path.join(КОРЕНЬ, "тесты", "*.test.js")))
    файлы += sorted(glob.glob(os.path.join(КОРЕНЬ, "тесты", "*.test.py")))
    if not файлы:
        print("Файлов *.test.js / *.test.py не найдено")
        return 1

    провалено = 0
    for файл in файлы:
        имя = os.path.basename(файл)
        print(f"\n=== {имя}")
        команда = [sys.executable, файл] if файл.endswith(".py") else ["node", файл]
        результат = subprocess.run(команда, cwd=КОРЕНЬ)
        if результат.returncode != 0:
            провалено += 1

    print(f"\nФайлов: {len(файлы)}, с провалами: {провалено}")
    return 1 if провалено else 0


if __name__ == "__main__":
    sys.exit(main())
