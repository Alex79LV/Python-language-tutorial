"""Локальный сервер учебника Python.

Раздаёт папку web/ и выполняет программы учеников настоящим (эталонным) CPython:
    GET  /api/ping — версия эталонного Python и список доступных версий (pythons);
    POST /api/run  — выполнить программу: {code, stdin, args, files, python?, timeout?}
                     → {ok, stdout, stderr, exitCode, files, ...}. python — "3.15" (эталон) или "3.14"
                     (раздел AI: пакеты тех же версий, что в Pyodide); timeout — секунды, не больше MAX_TIMEOUT.

Запуск:
    python server.py              # http://127.0.0.1:8770
    python server.py --port 8080

Каждая программа выполняется в отдельном процессе Python во временной папке, с ограничением
времени (RUN_TIMEOUT) и размера вывода. Сервер слушает только 127.0.0.1 и принимает запросы
/api/* только со своих страниц: программы выполняются на вашем компьютере.

Эталонный интерпретатор — тот, которым запущен сервер (sys.executable), либо переменная PYTUT_PYTHON.
Им же build.py проверяет уроки (функция run_python).
"""

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
RUNNER = WEB / "py" / "runner.py"    # общий с браузером запускатель программ

RUN_TIMEOUT = 5            # секунд на выполнение программы (по умолчанию)
MAX_TIMEOUT = 60           # больше этого страница попросить не может (раздел AI: импорт torch долгий)
MAX_OUTPUT = 64 * 1024     # больше этого вывод обрезается
MAX_REQUEST = 256 * 1024   # самый большой запрос /api/run (код и файлы)
MAX_OUT_FILES = 20         # сколько записанных программой файлов возвращать
MAX_OUT_BYTES = 64 * 1024  # и сколько байт от каждого текстового файла
MAX_OUT_IMAGE = 2 * 1024 * 1024   # картинки (графики, обработанные изображения) — до 2 МБ
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".gif", ".bmp")

PYTHON = os.environ.get("PYTUT_PYTHON") or sys.executable
COMPAT_VERSION = "3.14"    # версия Pyodide; эталон раздела AI (пакеты тех же версий, что в браузере)


def find_python(version):
    """Путь к интерпретатору Python нужной версии ("3.14") через запускатель py, или None.

    Переменная PYTUT_PYTHON_COMPAT задаёт путь к Python COMPAT_VERSION явно.
    """
    if version == COMPAT_VERSION and os.environ.get("PYTUT_PYTHON_COMPAT"):
        return os.environ["PYTUT_PYTHON_COMPAT"]
    try:
        r = subprocess.run(["py", f"-{version}", "-c", "import sys; print(sys.executable)"],
                           capture_output=True, text=True, timeout=30)
        return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None
    except (OSError, subprocess.TimeoutExpired):
        return None

SAFE_NAME = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")   # имена файлов урока: без папок и «..»

# Загрузчик, который выполняет дочерний процесс: читает runner.py (путь — первый аргумент),
# текст программы — из main.py в текущей папке, ввод — из своего stdin, и завершается кодом программы.
# -I (изолированный режим) не добавляет текущую папку в sys.path, поэтому добавляем её сами:
# так программа ученика может импортировать свои модули из файлов урока.
# newline="\n": на Windows текстовый stdout иначе превращает "\n" в "\r\n", а в Pyodide этого нет.
BOOT = (
    "import sys, os\n"
    "sys.stdout.reconfigure(newline='\\n'); sys.stderr.reconfigure(newline='\\n')\n"
    "sys.path.insert(0, os.getcwd())\n"
    "ns = {'__name__': 'pytut_runner'}\n"
    "exec(compile(open(sys.argv[1], encoding='utf-8').read(), 'runner.py', 'exec'), ns)\n"
    "src = open('main.py', encoding='utf-8').read()\n"
    "inp = sys.stdin.read()\n"
    "code = ns['run'](src, inp, sys.argv[2:])\n"
    "sys.stdout.flush(); sys.stderr.flush()\n"
    "os._exit(code & 0xFF if code >= 0 else 1)\n"
)


def python_version(python=PYTHON):
    """Возвращает строку версии интерпретатора python, например "3.15.2", или None, если его нет."""
    try:
        r = subprocess.run([python, "-c", "import sys; print(sys.version.split()[0])"],
                           capture_output=True, text=True, timeout=20)
        return r.stdout.strip() or None
    except (OSError, subprocess.TimeoutExpired):
        return None


def clip(text):
    """Обрезает слишком длинный вывод программы до MAX_OUTPUT символов с пометкой."""
    if len(text) > MAX_OUTPUT:
        return text[:MAX_OUTPUT] + "\n…[output truncated]"
    return text


DATA = WEB / "data"        # файлы данных для программ (тестовые изображения), см. web/data/README.md


def data_files_used(code):
    """Имена файлов из web/data, которые упоминаются в тексте программы code (кроме README и index.json)."""
    if not DATA.is_dir():
        return []
    return [p.name for p in sorted(DATA.iterdir())
            if p.is_file() and p.name not in ("README.md", "index.json") and p.name in code]


def changed_files(work, before):
    """Читает файлы, которые программа создала или изменила в папке work.

    before — {имя: текст или байты} файлов, положенных туда до запуска. Возвращает {имя: содержимое в base64};
    main.py и вложенные папки пропускаются, файлов не больше MAX_OUT_FILES. Текстовые файлы
    обрезаются до MAX_OUT_BYTES, картинки (IMAGE_EXT) — до MAX_OUT_IMAGE: страница их показывает.
    """
    out = {}
    for p in sorted(work.iterdir()):
        if not p.is_file() or p.name == "main.py" or len(out) >= MAX_OUT_FILES:
            continue
        data = p.read_bytes()
        if p.name in before:
            original = before[p.name]
            # Файлы урока — текст, файлы данных (web/data) — байты; неизменённые не возвращаются.
            if data == (original if isinstance(original, bytes) else str(original).encode("utf-8")):
                continue
        limit = MAX_OUT_IMAGE if p.name.lower().endswith(IMAGE_EXT) else MAX_OUT_BYTES
        out[p.name] = base64.b64encode(data[:limit]).decode("ascii")
    return out


def run_python(code, stdin="", args=None, files=None, python=None, hashseed="0", timeout=RUN_TIMEOUT):
    """Выполняет программу code интерпретатором python в отдельном процессе и возвращает словарь ответа.

    stdin — ввод программы (str); args — аргументы (sys.argv[1:]); files — {имя: текст}, файлы
    в текущей папке программы; python — путь к интерпретатору (по умолчанию эталонный PYTHON);
    hashseed — PYTHONHASHSEED: build.py запускает 3.15 и 3.14 с разными значениями, чтобы поймать
    вывод, зависящий от порядка элементов множества строк.

    Ответ: {ok: True, stdout, stderr, exitCode, files, timeMs} или {ok: False, stage, error}
    (stage "setup" — неверный запрос, "run" — превышено время). Исключения не выбрасывает.
    """
    python = python or PYTHON
    with tempfile.TemporaryDirectory(prefix="pytut_") as tmp:
        work = Path(tmp)
        for name, text in (files or {}).items():
            if not SAFE_NAME.match(name) or name in (".", "..", "main.py"):
                return {"ok": False, "stage": "setup", "error": f"bad file name: {name}"}
            (work / name).write_bytes(str(text).encode("utf-8"))
        # Файлы данных (web/data: тестовые изображения), имя которых встречается в тексте программы,
        # кладутся рядом с ней — так же делает pyworker.js в браузере. В changed_files они не попадут.
        before = dict(files or {})
        for name in data_files_used(code):
            if name not in before:
                before[name] = (DATA / name).read_bytes()
                (work / name).write_bytes(before[name])
        (work / "main.py").write_text(code, encoding="utf-8", newline="\n")
        # Один поток в numpy/OpenBLAS/PyTorch: как в Pyodide, и порядок сложения чисел с плавающей
        # точкой не зависит от числа ядер — вывод повторяется от запуска к запуску.
        env = dict(os.environ, PYTHONHASHSEED=str(hashseed), PYTHONIOENCODING="utf-8",
                   PYTHON_COLORS="0", NO_COLOR="1", PYTHONDONTWRITEBYTECODE="1", MPLBACKEND="Agg",
                   OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
        # -I — без пользовательских site-packages и переменных PYTHON*, -X utf8 — текст в UTF-8
        # независимо от кодовой страницы Windows.
        cmd = [python, "-I", "-X", "utf8", "-c", BOOT, str(RUNNER), *[str(a) for a in (args or [])]]
        t0 = time.time()
        try:
            # Ввод и вывод — байты: "\n" не превращается в "\r\n", как в Pyodide.
            r = subprocess.run(cmd, input=stdin.encode("utf-8"), capture_output=True,
                               timeout=timeout, cwd=work, env=env)
        except subprocess.TimeoutExpired:
            return {"ok": False, "stage": "run",
                    "error": f"The program ran longer than {timeout} s and was stopped "
                             "(an endless loop?)."}
        except OSError as e:
            return {"ok": False, "stage": "setup", "error": f"cannot start Python: {e}"}
        return {"ok": True, "stdout": clip(r.stdout.decode("utf-8", errors="replace")),
                "stderr": clip(r.stderr.decode("utf-8", errors="replace")),
                "exitCode": r.returncode, "files": changed_files(work, before),
                "timeMs": int((time.time() - t0) * 1000)}


class Handler(SimpleHTTPRequestHandler):
    """Обработчик HTTP: статика из web/ и /api/*."""

    # Явные типы: на Windows модуль mimetypes берёт их из реестра, где .mjs и .wasm часто нет,
    # а модульный воркер и WebAssembly.instantiateStreaming без верного типа не загружаются.
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                      ".js": "text/javascript", ".mjs": "text/javascript", ".wasm": "application/wasm",
                      ".json": "application/json", ".zip": "application/zip", ".py": "text/plain; charset=utf-8",
                      ".css": "text/css", ".html": "text/html; charset=utf-8", ".md": "text/plain; charset=utf-8"}

    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(WEB), **kw)

    def log_message(self, fmt, *args):
        """Печатает в консоль только запросы /api/* — иначе загрузка страницы засыпает её строками."""
        if args and "/api/" in str(args[0]):
            sys.stderr.write("%s\n" % (fmt % args))

    def end_headers(self):
        """Запрещает кэширование: после правки уроков браузер сразу видит новый content.js.

        Файлы Pyodide (≈13 МБ) — исключение: они не меняются, кэш ускоряет перезагрузку страницы.
        """
        if "/vendor/" in self.path:
            self.send_header("Cache-Control", "max-age=86400")
        else:
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_json(self, obj, status=200):
        """Отправляет obj в виде JSON (UTF-8) с кодом status."""
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/api/ping":
            return self.send_json({"python": VERSION, "pythons": {k: v[1] for k, v in PYTHONS.items()}})
        return super().do_GET()

    def from_this_site(self):
        """Пришёл ли запрос со страниц самого учебника.

        Сервер выполняет присланный код, поэтому чужой сайт, открытый в том же браузере, не должен
        иметь возможности отправить ему запрос. Origin браузер ставит сам, подделать его страница не может;
        проверка Host защищает от подмены DNS (чужое имя, указывающее на 127.0.0.1).
        """
        host = self.headers.get("Host", "")
        if host.rsplit(":", 1)[0] not in ("127.0.0.1", "localhost"):
            return False
        origin = self.headers.get("Origin")
        return origin is None or origin == "http://" + host

    def do_POST(self):
        if self.path != "/api/run":
            return self.send_json({"error": "not found"}, 404)
        if not self.from_this_site():
            return self.send_json({"ok": False, "error": "forbidden"}, 403)
        n = int(self.headers.get("Content-Length", 0))
        if n > MAX_REQUEST:
            return self.send_json({"ok": False, "stage": "setup", "error": "The request is too large."}, 413)
        try:
            req = json.loads(self.rfile.read(n).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return self.send_json({"error": "bad json"}, 400)
        files = req.get("files") if isinstance(req.get("files"), dict) else {}
        args = req.get("args") if isinstance(req.get("args"), list) else []
        # python — версия из PYTHONS ("3.15" или "3.14"; раздел AI просит 3.14), иначе эталон.
        python = PYTHONS.get(str(req.get("python") or ""), (PYTHON, VERSION))[0]
        try:
            timeout = min(MAX_TIMEOUT, max(1, int(req.get("timeout") or RUN_TIMEOUT)))
        except (TypeError, ValueError):
            timeout = RUN_TIMEOUT
        self.send_json(run_python(str(req.get("code", "")), str(req.get("stdin", "")), args, files,
                                  python=python, timeout=timeout))


VERSION = python_version()


def _pythons():
    """Интерпретаторы, которые страница может выбрать: {"3.15": (путь, "3.15.2"), "3.14": (…)}.

    Ключ — версия без последней цифры. Эталон есть всегда; Python COMPAT_VERSION — если найден.
    """
    found = {}
    if VERSION:
        found[".".join(VERSION.split(".")[:2])] = (PYTHON, VERSION)
    compat = find_python(COMPAT_VERSION)
    if compat and COMPAT_VERSION not in found:
        version = python_version(compat)
        if version:
            found[COMPAT_VERSION] = (compat, version)
    return found


PYTHONS = _pythons()


class TutorialServer(ThreadingHTTPServer):
    """HTTP-сервер: каждый запрос в своём потоке; очередь соединений длиннее стандартных 5,
    иначе Windows отказывает в соединении, когда страница запрашивает много файлов подряд."""

    request_queue_size = 128
    daemon_threads = True


def main():
    """Разбирает --port, запускает сервер на 127.0.0.1 и работает до Ctrl+C."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8770)
    args = ap.parse_args()
    srv = TutorialServer(("127.0.0.1", args.port), Handler)
    print(f"Tutorial: http://127.0.0.1:{args.port}/")
    print(f"Reference Python: {VERSION or 'not found'} ({PYTHON})")
    for key, (path, version) in PYTHONS.items():
        print(f"  available: Python {version} ({path})")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
