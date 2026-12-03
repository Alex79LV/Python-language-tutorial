"""Пошаговый отладчик учебника: запись выполнения программы ученика по строкам.

Как это устроено. Страница (web/js/debugger.js) не меняет запускатель: она склеивает текст этого
файла с вызовом `_pytut_debug("<текст программы>")` и отправляет получившуюся программу обычным
путём — в Pyodide (web/js/pyworker.js) или эталонному CPython (server.py). Обе стороны выполняют её
через web/py/runner.py, поэтому ввод (`input()` читает поле stdin), sys.argv и файлы урока работают
как при обычном запуске.

`_pytut_debug` выполняет программу ученика под `sys.settrace` и после каждого события записывает
шаг: номер строки, функцию, стек вызовов, переменные текущего кадра (короткими repr) и сколько
символов программа к этому моменту напечатала. Сам вывод программы перехватывается в строку и не
попадает в настоящий stdout. В конце в stdout печатается ОДНА строка `PYTUT_TRACE:{json}` —
её разбирает страница.

Ограничения (их показывает и страница):
  * не больше MAX_STEPS шагов — дальше программа останавливается (исключение _PytutStop из
    функции трассировки прерывает выполнение);
  * JSON не длиннее MAX_JSON символов (вывод программы ограничен 64 КБ — MAX_OUTPUT в server.py):
    если запись длиннее, остаются только первые шаги;
  * трассируется только код самой программы (файл "<program>"), не библиотеки.

Все имена — с префиксом _pytut / подчёркиванием: они видны программе ученика как глобальные.
"""

_PYTUT_FILENAME = "<program>"     # имя файла программы ученика в compile(): по нему отличаем её кадры
_PYTUT_MAX_STEPS = 1000
_PYTUT_MAX_JSON = 60000


def _pytut_debug(source, max_steps=_PYTUT_MAX_STEPS):
    """Выполняет source по шагам и печатает запись выполнения одной строкой JSON.

    source    — текст программы ученика (str);
    max_steps — сколько шагов записать до остановки.
    Формат записи: {"steps": [...], "vars": [...], "stacks": [...], "out": "весь вывод",
    "error": "Тип: сообщение" | null, "errorLine": n | null, "truncated": bool}.
    Шаг: [событие, строка, номер набора переменных, номер стека, длина вывода, значение return].
    Наборы переменных и стеки хранятся в таблицах без повторов: соседние шаги часто совпадают.
    Ошибки программы не выбрасываются наружу, а записываются в "error".
    """
    import io
    import json
    import reprlib
    import sys
    import types

    class _PytutStop(BaseException):
        """Прерывание программы после max_steps шагов (BaseException: `except Exception` его не ловит)."""

    short = reprlib.Repr()                 # короткие repr: длинные списки и строки обрезаются с «...»
    short.maxstring = 40
    short.maxother = 40
    short.maxlist = short.maxtuple = short.maxset = short.maxdict = 8
    short.maxlevel = 3

    def show(value):
        """Короткое текстовое представление значения; ошибка в __repr__ программы не ломает запись."""
        if isinstance(value, types.FunctionType):
            return f"<function {value.__name__}>"
        if isinstance(value, type):
            return f"<class {value.__name__}>"
        try:
            return short.repr(value)
        except Exception:                  # noqa: BLE001 — __repr__ ученика может упасть
            return f"<{type(value).__name__} object>"

    def variables(frame):
        """Переменные кадра: имена программы без служебных (__name__, модули, наши _pytut_)."""
        result = []
        for name, value in frame.f_locals.items():
            if name.startswith("__") or name.startswith("_pytut") or isinstance(value, types.ModuleType):
                continue
            result.append([name, show(value)])
        return result

    def call_stack(frame):
        """Стек вызовов программы снизу вверх: [[имя функции, строка], ...]."""
        stack = []
        while frame is not None:
            if frame.f_code.co_filename == _PYTUT_FILENAME:
                stack.append([frame.f_code.co_name, frame.f_lineno])
            frame = frame.f_back
        return stack[::-1]

    out = io.StringIO()
    steps, var_table, stack_table = [], [], []
    var_index, stack_index = {}, {}

    def intern(value, table, index):
        """Номер значения в таблице без повторов (ключ — JSON значения)."""
        key = json.dumps(value, ensure_ascii=False)
        if key not in index:
            index[key] = len(table)
            table.append(value)
        return index[key]

    def record(frame, event, ret=None):
        if len(steps) >= max_steps:
            raise _PytutStop
        steps.append([event, frame.f_lineno, intern(variables(frame), var_table, var_index),
                      intern(call_stack(frame), stack_table, stack_index), len(out.getvalue()), ret])

    def tracer(frame, event, arg):
        """Функция трассировки: следит только за кадрами программы ученика."""
        if frame.f_code.co_filename != _PYTUT_FILENAME:
            return None
        if event == "line":
            record(frame, "line")
        elif event == "return" and frame.f_code.co_name != "<module>":
            # выход из функции (у основной программы «возврата» нет — её конец покажет шаг "end")
            record(frame, "return", show(arg))
        return tracer

    error = error_line = None
    truncated = False
    namespace = {"__name__": "__main__", "__file__": "main.py", "__builtins__": __builtins__}
    real_stdout = sys.stdout
    try:
        code = compile(source, _PYTUT_FILENAME, "exec")
    except SyntaxError as e:
        error, error_line = f"SyntaxError: {e.msg}", e.lineno
    else:
        sys.stdout = out
        sys.settrace(tracer)
        try:
            exec(code, namespace)
        except _PytutStop:
            truncated = True
        except BaseException as e:         # noqa: BLE001 — любая ошибка программы, в том числе SystemExit
            if isinstance(e, SystemExit) and e.code in (None, 0):
                pass
            else:
                error = f"{type(e).__name__}: {e}" if str(e) else type(e).__name__
                tb = e.__traceback__
                while tb is not None:      # последняя строка программы ученика в цепочке вызовов
                    if tb.tb_frame.f_code.co_filename == _PYTUT_FILENAME:
                        error_line = tb.tb_lineno
                    tb = tb.tb_next
        finally:
            sys.settrace(None)
            sys.stdout = real_stdout
        # Последний шаг «end» — глобальные переменные после выполнения (или в момент ошибки):
        # событие "line" записывается ДО строки, поэтому без него не видно, чем всё закончилось.
        if not truncated:
            last_line = error_line or (steps[-1][1] if steps else 1)
            final = [[n, show(v)] for n, v in namespace.items()
                     if not n.startswith("__") and not isinstance(v, types.ModuleType)]
            steps.append(["end", last_line, intern(final, var_table, var_index),
                          intern([], stack_table, stack_index), len(out.getvalue()), None])

    def dump():
        return json.dumps({"steps": steps, "vars": var_table, "stacks": stack_table, "out": out.getvalue(),
                           "error": error, "errorLine": error_line, "truncated": truncated,
                           "maxSteps": max_steps}, ensure_ascii=False, separators=(",", ":"))

    text = dump()
    while len(text) > _PYTUT_MAX_JSON and len(steps) > 1:
        # Запись не помещается в предел вывода: оставляем первые шаги (таблицы — как есть, они меньше шагов).
        del steps[len(steps) // 2:]
        truncated = True
        text = dump()
    print("PYTUT_TRACE:" + text)
