"""Запуск одной программы ученика — общий код для сервера и для браузера.

Один и тот же файл выполняют:
  * server.py — эталонный CPython 3.15 в отдельном процессе: `python -I -X utf8 -c <загрузчик>`;
  * web/js/pyworker.js — Pyodide в Web Worker браузера.
Поэтому программа видит одинаковое окружение (имя файла main.py, sys.argv, ввод из строки),
а traceback печатается одинаково: кадры самого запускателя из него вырезаны.

Графики matplotlib сохраняются в файлы figure_N.png в папке программы (см. _prepare_matplotlib):
окна для рисунков нет ни на сервере, ни в браузере.

Функция run() ничего не знает о процессе вокруг: она получает текст программы и ввод,
выполняет программу в новом модуле __main__ и возвращает код завершения.
Вывод программа пишет в текущие sys.stdout / sys.stderr — их подменяет тот, кто вызывает run().

Имена внутри функции начинаются с подчёркивания или спрятаны в её локальных переменных,
чтобы не попасть в пространство имён программы ученика.
"""


def run(source, stdin_text="", args=(), filename="main.py"):
    """Выполняет программу source как модуль __main__ и возвращает код завершения (int).

    source     — текст программы (str);
    stdin_text — весь ввод программы одной строкой: input() и sys.stdin читают из неё;
    args       — аргументы командной строки, программа видит их в sys.argv[1:];
    filename   — имя файла в traceback и в __file__.

    Побочные эффекты: заменяет sys.stdin, sys.argv и sys.modules['__main__'] на время запуска
    (и не возвращает: процесс сервера на этом завершается, а воркер вызывает run() заново).
    Ошибки программы не выбрасываются наружу: traceback печатается в sys.stderr, код — 1.
    SystemExit обрабатывается как в CPython: None → 0, число → оно само, иное → печать и 1.
    """
    import io
    import sys
    import traceback
    import types

    # input() пишет приглашение в sys.stdout и читает строку из sys.stdin, если sys.stdin — не консоль.
    # Так ведут себя и CPython с перенаправленным вводом, и Pyodide: введённый текст на экран не попадает.
    # linecache помнит строки main.py прошлой программы (в браузере воркер один на все запуски),
    # и traceback показал бы чужой код: файл того же имени и размера в ту же секунду кэш не проверит.
    import linecache
    linecache.clearcache()

    sys.stdin = io.StringIO(stdin_text)
    sys.argv = [filename, *[str(a) for a in args]]

    # Свежий модуль __main__: dataclasses, pickle и `if __name__ == "__main__"` работают как у обычного скрипта.
    module = types.ModuleType("__main__")
    module.__file__ = filename
    module.__builtins__ = __builtins__
    sys.modules["__main__"] = module

    # Предупреждения библиотек (sklearn, numpy…) печатаются с коротким путём к файлу — см. _short_path.
    import warnings
    warnings.showwarning = _show_warning

    try:
        code = compile(source, filename, "exec")
    except SyntaxError as error:
        # У синтаксической ошибки нет кадров программы: печатаем как CPython при запуске файла.
        # Номер строки и стрелка ^ берутся из самого исключения.
        _print_exception(error, None)
        return 1

    # Графики matplotlib: окна на сервере и в браузере нет, поэтому plt.show() сохраняет
    # открытые рисунки в файлы figure_1.png, figure_2.png… в папке программы (их показывает страница).
    # matplotlib импортируется заранее, только если программа его упоминает: импорт долгий.
    if "matplotlib" in source:
        _prepare_matplotlib()

    try:
        exec(code, module.__dict__)
    except SystemExit as stop:
        return _exit_code(stop, sys, traceback)
    except BaseException as error:  # noqa: BLE001 — печатаем любую ошибку программы, как интерпретатор
        # Первый кадр — эта функция run(); его убираем, остаются только строки main.py.
        tb = error.__traceback__.tb_next if error.__traceback__ else None
        _print_exception(error, tb)
        return 1
    finally:
        # Рисунки, которые программа построила, но не показала через plt.show(), тоже сохраняются.
        if "matplotlib.pyplot" in sys.modules:
            _save_figures(sys.modules["matplotlib.pyplot"])
        # Буферы print() должны попасть в вывод до того, как вызывающий код его заберёт.
        for stream in (sys.stdout, sys.stderr):
            try:
                stream.flush()
            except Exception:  # noqa: BLE001 — закрытый программой поток не должен ломать запуск
                pass
    return 0


def _short_path(filename):
    """Короткий одинаковый путь к файлу библиотеки для traceback и предупреждений.

    На компьютере путь вида C:\\...\\Python314\\Lib\\site-packages\\sklearn\\x.py, в Pyodide —
    /lib/python3.14/site-packages/sklearn/x.py. Оба превращаются в <site-packages>/sklearn/x.py,
    файлы стандартной библиотеки — в <stdlib>/имя.py. Так вывод браузера и сервера совпадает.
    main.py и другие файлы программы не меняются.
    """
    import re
    import sysconfig
    p = str(filename).replace("\\", "/")
    if "/site-packages/" in p:
        return "<site-packages>/" + p.split("/site-packages/", 1)[1]
    zipped = re.match(r"/lib/python3\d+\.zip/(.+)", p)     # стандартная библиотека Pyodide — в zip-архиве
    if zipped:
        return "<stdlib>/" + zipped.group(1)
    stdlib = sysconfig.get_paths()["stdlib"].replace("\\", "/").rstrip("/") + "/"
    if p.lower().startswith(stdlib.lower()):
        return "<stdlib>/" + p[len(stdlib):]
    return filename


def _print_exception(error, tb):
    """Печатает traceback в sys.stderr, как интерпретатор, но с короткими путями к файлам библиотек."""
    import re
    import sys
    import traceback
    text = "".join(traceback.format_exception(type(error), error, tb))
    text = re.sub(r'File "([^"]+)"', lambda m: f'File "{_short_path(m.group(1))}"', text)
    sys.stderr.write(text)


def _show_warning(message, category, filename, lineno, file=None, line=None):
    """Замена warnings.showwarning: тот же вид предупреждения, но с коротким путём к файлу.

    Строку кода берём по настоящему пути (linecache), а печатаем короткий путь.
    Предупреждение самого Pyodide о JsProxy.as_object_map (из threadpoolctl) пропускаем:
    в CPython его нет, к программе ученика оно не относится.
    """
    import linecache
    import sys
    import warnings
    if "JsProxy" in str(message):
        return
    if line is None:
        line = linecache.getline(filename, lineno)
    out = file if file is not None else sys.stderr
    try:
        out.write(warnings.formatwarning(message, category, _short_path(filename), lineno, line))
    except OSError:
        pass


_figure_count = [0]   # сквозной номер сохранённого рисунка в пределах одного запуска


def _prepare_matplotlib():
    """Включает безоконный движок Agg и подменяет plt.show() сохранением рисунков в PNG.

    Вызывается до выполнения программы. Если matplotlib не установлен, ничего не делает:
    программа сама получит ModuleNotFoundError на своей строке import.
    """
    import os
    os.environ["MPLBACKEND"] = "Agg"
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    _figure_count[0] = 0
    plt.close("all")                       # в браузере могли остаться рисунки прошлой программы

    def show(*args, **kwargs):
        """Замена plt.show(): сохраняет все открытые рисунки в figure_N.png и закрывает их."""
        _save_figures(plt)

    plt.show = show


def _save_figures(plt):
    """Сохраняет открытые рисунки в figure_1.png, figure_2.png… (по порядку) и закрывает их.

    dpi=72 — небольшой размер файла: страница показывает картинку под выводом программы.
    """
    for num in plt.get_fignums():
        _figure_count[0] += 1
        plt.figure(num).savefig(f"figure_{_figure_count[0]}.png", dpi=72)
    plt.close("all")


def _exit_code(stop, sys, traceback):
    """Переводит SystemExit в код завершения так же, как это делает интерпретатор CPython.

    sys.exit() или sys.exit(None) → 0; sys.exit(3) → 3; sys.exit("text") → текст в stderr и 1.
    """
    value = stop.code
    if value is None:
        return 0
    if isinstance(value, int):
        return value
    print(value, file=sys.stderr)
    return 1
