---
id: ai-agent-tools
title: Инструменты и вызов функций
summary: Языковая модель не умеет считать точно и не видит ваших данных — ей дают инструменты; инструмент — функция Python с описанием в виде схемы JSON; схема из сигнатуры и аннотаций через inspect; модель отвечает вызовом — имя и аргументы в JSON; программа проверяет вызов и выполняет функцию; ошибка — тоже ответ модели; безопасный калькулятор на ast вместо eval.
---

## Чего модель не умеет

Языковая модель (часть 16) хорошо пишет текст, но:

- **считает ненадёжно**: `17 · 23 + 5` она «вспоминает», а не вычисляет, и в длинных числах ошибается;
- **не видит ваших данных**: файлов, базы, датчиков станка, сегодняшней даты;
- **ничего не делает в мире**: не может сама отправить письмо или включить насос.

Решение — дать модели **инструменты** (*tools*): обычные функции программы. Модель не выполняет их сама — она только **просит**: «вызови `calculate` с аргументом `"17*23+5"`». Программа проверяет просьбу, вызывает функцию и возвращает результат модели следующим сообщением. Так устроен **вызов функций** (*function calling*) у всех современных моделей.

## Описание инструмента

Чтобы модель знала, какие инструменты есть и как их вызывать, каждому нужен **паспорт**: имя, описание и параметры с типами. Его принято записывать **схемой JSON** (*JSON Schema*). Писать её вручную не нужно: всё уже есть в самой функции — имя, строка документации (урок 6.7) и аннотации типов (урок 12.1). Модуль `inspect` достаёт их:

```python
import inspect
import json

TYPES = {str: "string", int: "integer", float: "number", bool: "boolean"}


def tool_spec(func):
    """JSON schema of a function: name, description from the docstring, typed parameters."""
    params, required = {}, []
    for name, p in inspect.signature(func).parameters.items():
        params[name] = {"type": TYPES[p.annotation]}
        if p.default is inspect.Parameter.empty:
            required.append(name)
    return {"name": func.__name__,
            "description": inspect.getdoc(func).splitlines()[0],
            "parameters": {"type": "object", "properties": params, "required": required}}


def convert_length(value: float, unit: str, to: str = "m") -> str:
    """Convert a length between mm, cm, m and km."""
    factors = {"mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0}
    return f"{value * factors[unit] / factors[to]:g} {to}"


print(json.dumps(tool_spec(convert_length), indent=2))
```

Описание читает **модель**, а не человек, — от него зависит, вызовет ли она инструмент вовремя. Пишут коротко и конкретно: что делает, какие единицы, что возвращает.

## Реестр и вызов

Инструменты удобно собирать в **реестр** декоратором (урок 11.3). Модель отвечает вызовом в JSON — `{"tool": "имя", "args": {...}}`. Перед выполнением вызов **проверяют**: есть ли такой инструмент, все ли обязательные аргументы, нет ли лишних, подходят ли типы. Если что-то не так, программа не падает, а возвращает модели **понятную ошибку** — и модель может исправиться на следующем шаге:

```python
import inspect
import json

TYPES = {str: "string", int: "integer", float: "number", bool: "boolean"}
CHECK = {"string": str, "integer": int, "number": (int, float), "boolean": bool}
REGISTRY = {}


def tool(func):
    """Decorator: register func as a tool with its JSON schema."""
    params, required = {}, []
    for name, p in inspect.signature(func).parameters.items():
        params[name] = {"type": TYPES[p.annotation]}
        if p.default is inspect.Parameter.empty:
            required.append(name)
    REGISTRY[func.__name__] = {"func": func, "params": params, "required": required,
                               "description": inspect.getdoc(func).splitlines()[0]}
    return func


@tool
def convert_length(value: float, unit: str, to: str = "m") -> str:
    """Convert a length between mm, cm, m and km."""
    factors = {"mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0}
    return f"{value * factors[unit] / factors[to]:g} {to}"


def dispatch(call_json):
    """Validate and execute one tool call; return a text result or an error for the model."""
    try:
        call = json.loads(call_json)
    except json.JSONDecodeError:
        return "error: the call is not valid JSON"
    entry = REGISTRY.get(call.get("tool"))
    if entry is None:
        return f"error: unknown tool {call.get('tool')!r}; available: {', '.join(sorted(REGISTRY))}"
    args = call.get("args", {})
    missing = [n for n in entry["required"] if n not in args]
    extra = [n for n in args if n not in entry["params"]]
    if missing or extra:
        return f"error: missing {missing}, unexpected {extra}"
    for name, value in args.items():
        expected = CHECK[entry["params"][name]["type"]]
        if isinstance(value, bool) and expected is not bool or not isinstance(value, expected):
            return f"error: {name} must be {entry['params'][name]['type']}"
    try:
        return str(entry["func"](**args))
    except Exception as e:                      # the tool itself failed: tell the model why
        return f"error: {type(e).__name__}: {e}"


for call in ('{"tool": "convert_length", "args": {"value": 2.5, "unit": "km"}}',
             '{"tool": "convert_length", "args": {"value": 30, "unit": "cm", "to": "mm"}}',
             '{"tool": "convert_length", "args": {"value": "ten", "unit": "m"}}',
             '{"tool": "convert_length", "args": {"value": 1, "unit": "inch"}}',
             '{"tool": "weather", "args": {}}',
             '{"tool": "convert_length", "args": {"unit": "m"}}',
             'convert 5 km'):
    print(dispatch(call))
```

Проверка типов здесь отдельно отсекает `True`: в Python `bool` — подкласс `int` (урок AI 16.2, задача о разборе ответа), и без этой оговорки `True` прошло бы как число. Ошибка внутри самой функции (`KeyError` для `inch`) тоже возвращается текстом — модель прочитает его и, скорее всего, переспросит с правильной единицей.

## Калькулятор без eval

Первый инструмент, который хочется дать модели, — калькулятор. Самое короткое решение — `eval(expression)` — **опасно**: модель (или тот, кто подсунул ей текст, урок AI 16.4) может прислать не `2+2`, а `__import__('os').remove(...)`. Модуль `ast` разбирает выражение в дерево (урок A 4.1 — дерево выражения), и мы вычисляем его сами, разрешая только числа и четыре действия:

```python
import ast
import operator

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.USub: operator.neg}


def calculate(expression: str) -> str:
    """Evaluate an arithmetic expression with + - * / and parentheses."""
    def ev(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return OPS[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
            return OPS[type(node.op)](ev(node.operand))
        raise ValueError(f"not allowed: {type(node).__name__}")
    return str(ev(ast.parse(expression, mode="eval").body))


for expr in ("17 * 23 + 5", "(2 + 3) * -4", "1 / 3", "2 ** 10", "__import__('os').getcwd()", "x + 1"):
    try:
        print(f"{expr:28} -> {calculate(expr)}")
    except (ValueError, SyntaxError) as e:
        print(f"{expr:28} -> refused: {e}")
```

Это общий принцип для всех инструментов агента: **разрешать перечисленное**, а не запрещать опасное — список опасного никогда не бывает полным.

```quiz
? Кто выполняет инструмент, когда модель его «вызывает»?
+ программа: модель только просит вызов с именем и аргументами
- сама модель внутри себя
- сервер Ollama

? Откуда удобно взять схему инструмента?
+ из сигнатуры функции, аннотаций типов и строки документации — через inspect
- её всегда пишут вручную
- модель придумывает её сама

? Что делать, если вызов модели ошибочный (нет аргумента, неверный тип)?
+ вернуть модели понятное сообщение об ошибке, чтобы она могла исправить вызов
- остановить программу с исключением
- выполнить функцию с аргументами по умолчанию

? Почему калькулятор для модели нельзя делать через eval?
+ eval выполнит любой код Python, в том числе вредный
- eval медленный
- eval не понимает скобки
```

## Практика

````task
id: ai-ex-18-spec
title: Схема из функции
---
Напишите `spec(func)` — схему инструмента: `name`, `description` (первая строка строки документации; если её нет — `""`), `parameters` с `properties` (тип из аннотации: `str` → `string`, `int` → `integer`, `float` → `number`, `bool` → `boolean`, `list` → `array`; параметр без аннотации — `string`) и `required` — параметры без значения по умолчанию. Если у параметра есть значение по умолчанию, добавьте его в схему полем `default`. Напечатайте схемы через `json.dumps(..., sort_keys=True)`.
---starter
import inspect
import json


def spec(func):
    pass


def move_axis(axis: str, distance: float, speed: int = 100, dry_run: bool = True):
    """Move a machine axis by a distance in mm.

    Longer description that the model does not need.
    """


def tags(names: list, prefix="tag"):
    return [prefix + n for n in names]


print(json.dumps(spec(move_axis), sort_keys=True))
print(json.dumps(spec(tags), sort_keys=True))
---solution
import inspect
import json

TYPES = {str: "string", int: "integer", float: "number", bool: "boolean", list: "array"}


def spec(func):
    props, required = {}, []
    for name, p in inspect.signature(func).parameters.items():
        kind = TYPES.get(p.annotation, "string")
        props[name] = {"type": kind}
        if p.default is inspect.Parameter.empty:
            required.append(name)
        else:
            props[name]["default"] = p.default
    doc = inspect.getdoc(func)
    return {"name": func.__name__, "description": doc.splitlines()[0] if doc else "",
            "parameters": {"type": "object", "properties": props, "required": required}}


def move_axis(axis: str, distance: float, speed: int = 100, dry_run: bool = True):
    """Move a machine axis by a distance in mm.

    Longer description that the model does not need.
    """


def tags(names: list, prefix="tag"):
    return [prefix + n for n in names]


print(json.dumps(spec(move_axis), sort_keys=True))
print(json.dumps(spec(tags), sort_keys=True))
---tests
stdout:
{"description": "Move a machine axis by a distance in mm.", "name": "move_axis", "parameters": {"properties": {"axis": {"type": "string"}, "distance": {"type": "number"}, "dry_run": {"default": true, "type": "boolean"}, "speed": {"default": 100, "type": "integer"}}, "required": ["axis", "distance"], "type": "object"}}
{"description": "", "name": "tags", "parameters": {"properties": {"names": {"type": "array"}, "prefix": {"default": "tag", "type": "string"}}, "required": ["names"], "type": "object"}}
---hint
`inspect.signature(func).parameters` — упорядоченный словарь параметров; у каждого `.annotation` (или `inspect.Parameter.empty`) и `.default`. `inspect.getdoc` убирает отступы строки документации; без неё возвращает `None`.
````

````task
id: ai-ex-18-calc
title: Калькулятор с ограничениями
---
Доработайте безопасный калькулятор: кроме `+ - * /` и унарного минуса разрешите степень `**`, но только если показатель — целое от 0 до 10 (иначе `ValueError("exponent must be an integer 0..10")`), и функции `sqrt` и `abs` с одним аргументом (вызов `ast.Call` по имени `ast.Name`). Всё остальное — `ValueError("not allowed: <тип узла>")`. Результат — строка; деление на ноль — `"error: division by zero"`.
---starter
import ast
import math
import operator


def calculate(expression):
    pass


for expr in ("2 ** 10", "sqrt(16) + abs(-3)", "2 ** 0.5", "2 ** 20", "1 / 0", "max(1, 2)",
             "sqrt(2, 3)", "-(4 - 10) * 2", "open('x')"):
    try:
        print(expr, "->", calculate(expr))
    except ValueError as e:
        print(expr, "-> ValueError:", e)
---solution
import ast
import math
import operator

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
FUNCS = {"sqrt": math.sqrt, "abs": abs}


def calculate(expression):
    def ev(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -ev(node.operand)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
            exp = ev(node.right)
            if type(exp) is not int or not 0 <= exp <= 10:
                raise ValueError("exponent must be an integer 0..10")
            return ev(node.left) ** exp
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return OPS[type(node.op)](ev(node.left), ev(node.right))
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCS
                and len(node.args) == 1 and not node.keywords):
            return FUNCS[node.func.id](ev(node.args[0]))
        raise ValueError(f"not allowed: {type(node).__name__}")

    try:
        return str(ev(ast.parse(expression, mode="eval").body))
    except ZeroDivisionError:
        return "error: division by zero"


for expr in ("2 ** 10", "sqrt(16) + abs(-3)", "2 ** 0.5", "2 ** 20", "1 / 0", "max(1, 2)",
             "sqrt(2, 3)", "-(4 - 10) * 2", "open('x')"):
    try:
        print(expr, "->", calculate(expr))
    except ValueError as e:
        print(expr, "-> ValueError:", e)
---tests
stdout:
2 ** 10 -> 1024
sqrt(16) + abs(-3) -> 7.0
2 ** 0.5 -> ValueError: exponent must be an integer 0..10
2 ** 20 -> ValueError: exponent must be an integer 0..10
1 / 0 -> error: division by zero
max(1, 2) -> ValueError: not allowed: Call
sqrt(2, 3) -> ValueError: not allowed: Call
-(4 - 10) * 2 -> 12
open('x') -> ValueError: not allowed: Call
---rules
forbid /\beval\(/ Do not use eval.
---hint
Проверяйте узлы по очереди: число, унарный минус, степень (сначала вычислите показатель и проверьте его), остальные действия, вызов разрешённой функции. Вызов `max` или `sqrt` с двумя аргументами — не разрешённая форма, значит `not allowed: Call`.
````
