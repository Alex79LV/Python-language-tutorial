"""Запуск одной программы ученика — общий код для сервера и для браузера.

Один и тот же файл выполняют:
  * server.py — эталонный CPython 3.15 в отдельном процессе: `python -I -X utf8 -c <загрузчик>`;
  * web/js/pyworker.js — Pyodide в Web Worker браузера.
Поэтому программа видит одинаковое окружение (имя файла main.py, sys.argv, ввод из строки),
а traceback печатается одинаково: кадры самого запускателя из него вырезаны.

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
    sys.stdin = io.StringIO(stdin_text)
    sys.argv = [filename, *[str(a) for a in args]]

    # Свежий модуль __main__: dataclasses, pickle и `if __name__ == "__main__"` работают как у обычного скрипта.
    module = types.ModuleType("__main__")
    module.__file__ = filename
    module.__builtins__ = __builtins__
    sys.modules["__main__"] = module

    try:
        code = compile(source, filename, "exec")
    except SyntaxError as error:
        # У синтаксической ошибки нет кадров программы: печатаем как CPython при запуске файла.
        # Номер строки и стрелка ^ берутся из самого исключения.
        traceback.print_exception(type(error), error, None)
        return 1

    try:
        exec(code, module.__dict__)
    except SystemExit as stop:
        return _exit_code(stop, sys, traceback)
    except BaseException as error:  # noqa: BLE001 — печатаем любую ошибку программы, как интерпретатор
        # Первый кадр — эта функция run(); его убираем, остаются только строки main.py.
        tb = error.__traceback__.tb_next if error.__traceback__ else None
        traceback.print_exception(type(error), error, tb)
        return 1
    finally:
        # Буферы print() должны попасть в вывод до того, как вызывающий код его заберёт.
        for stream in (sys.stdout, sys.stderr):
            try:
                stream.flush()
            except Exception:  # noqa: BLE001 — закрытый программой поток не должен ломать запуск
                pass
    return 0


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
