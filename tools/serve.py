"""Локальный сервер для проверки сборки.

    python tools/serve.py [порт]

Открыть http://localhost:8777/ — корень указывает на папку «сборка».
Скрипт намеренно лежит по пути из латиницы: PowerShell ломает кириллицу
в аргументах командной строки.
"""

import functools
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import консоль

консоль.настроить()

КОРЕНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ПАПКА = os.path.join(КОРЕНЬ, "сборка")
ПОРТ = int(sys.argv[1]) if len(sys.argv) > 1 else 8777


class Обработчик(SimpleHTTPRequestHandler):
    def log_message(self, формат, *аргументы):
        pass

    def end_headers(self):
        # no-cache, не no-store: браузер перепроверяет файл (правки видны сразу),
        # но service worker может положить его в кэш — иначе офлайн не работает.
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


if __name__ == "__main__":
    обработчик = functools.partial(Обработчик, directory=ПАПКА)
    print(f"http://localhost:{ПОРТ}/  ->  {ПАПКА}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", ПОРТ), обработчик).serve_forever()
