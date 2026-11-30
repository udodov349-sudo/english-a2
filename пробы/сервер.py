"""Локальный сервер для проверки сборки в браузере.

    python пробы/сервер.py
Затем открыть http://localhost:8777/
"""

import functools
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

КОРЕНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ПАПКА = os.path.join(КОРЕНЬ, "сборка")
ПОРТ = int(sys.argv[1]) if len(sys.argv) > 1 else 8777


class Обработчик(SimpleHTTPRequestHandler):
    def log_message(self, формат, *аргументы):
        pass


if __name__ == "__main__":
    обработчик = functools.partial(Обработчик, directory=ПАПКА)
    print(f"слушаю http://localhost:{ПОРТ}/ папка {ПАПКА}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", ПОРТ), обработчик).serve_forever()
