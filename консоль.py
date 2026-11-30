"""Кириллица в выводе на любой машине.

Консоль чистой Windows и GitHub Actions отдаёт cp1252/cp866 — первый же print
с русским текстом падает с UnicodeEncodeError. Поэтому каждый входной скрипт
зовёт настроить() до первого вывода, а дочерние процессы получают UTF-8
через окружение. Раньше это держалось на `$env:PYTHONIOENCODING` в консоли
владельца и разваливалось на любой другой машине.
"""

import os
import sys


def настроить():
    os.environ["PYTHONIOENCODING"] = "utf-8"
    os.environ.setdefault("PYTHONUTF8", "1")
    for поток in (sys.stdout, sys.stderr):
        if hasattr(поток, "reconfigure"):
            поток.reconfigure(encoding="utf-8", errors="replace")
