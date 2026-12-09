---
id: ai-agent-local
title: Агент на локальной модели
summary: Встроенный вызов инструментов у моделей — поле tools в запросе, tool_calls в ответе, сообщения роли tool; формат Ollama и его сборка из функций Python; разбор ответа модели с несколькими вызовами сразу; агент на локальной qwen — настоящий записанный разговор (только на своём компьютере); запасной путь для моделей без встроенных инструментов — JSON в тексте.
---

## Встроенный вызов инструментов

В уроке AI 18.2 модель была сценарием. Настоящие модели, обученные вызывать функции (Qwen, Llama 3.1+, GPT, Claude и другие), принимают описания инструментов **отдельным полем** запроса, а вызовы возвращают **отдельным полем** ответа — не текстом, который нужно разбирать. В HTTP-интерфейсе Ollama (урок AI 16.2) это выглядит так:

- запрос `/api/chat`: `messages`, `tools` — список описаний `{"type": "function", "function": {"name", "description", "parameters"}}`, где `parameters` — схема JSON из урока AI 18.1;
- ответ: `message.tool_calls` — список вызовов `{"function": {"name", "arguments"}}`, аргументы — уже словарь;
- результат инструмента программа добавляет в историю сообщением роли `tool` с полями `tool_name` и `content`.

Описания для Ollama собираются из функций тем же `inspect`:

```python
import inspect
import json

TYPES = {str: "string", int: "integer", float: "number", bool: "boolean"}


def ollama_tool(func):
    """A tool description in the format of the Ollama /api/chat 'tools' field."""
    props = {n: {"type": TYPES[p.annotation]} for n, p in inspect.signature(func).parameters.items()}
    required = [n for n, p in inspect.signature(func).parameters.items() if p.default is inspect.Parameter.empty]
    return {"type": "function",
            "function": {"name": func.__name__, "description": inspect.getdoc(func),
                         "parameters": {"type": "object", "properties": props, "required": required}}}


def calculate(expression: str) -> str:
    """Evaluate an arithmetic expression with + - * /."""


def fable_moral(title: str) -> str:
    """Return the moral of a fable by its title."""


request = {"model": "qwen3.5:9b", "stream": False, "tools": [ollama_tool(calculate), ollama_tool(fable_moral)],
           "messages": [{"role": "user", "content": "How much is 17 * 23 + 5?"}]}
print(json.dumps(request, indent=1)[:600])
```

## Разбор ответа

Модель может попросить **несколько** вызовов сразу — программа выполняет их все и добавляет в историю по сообщению `tool` на каждый. Вот настоящий ответ qwen на шаге 1 нашего разговора (ниже), сохранённый как есть, и его обработка:

```python
import json

# the real answer of qwen3.5:9b (Ollama, 09.12.2026), step 1: two tool calls at once
reply = json.loads("""{"role": "assistant", "content": "",
  "tool_calls": [{"function": {"name": "calculate", "arguments": {"expression": "17 * 23 + 5"}}},
                 {"function": {"name": "fable_moral", "arguments": {"title": "The Fox and the Grapes"}}}]}""")

FABLES = {"the fox and the grapes": "It is easy to hate what you cannot have."}
TOOLS = {"calculate": lambda expression: str(17 * 23 + 5) if expression == "17 * 23 + 5" else "?",
         "fable_moral": lambda title: FABLES.get(title.lower(), "unknown fable")}

history = [reply]
for call in reply.get("tool_calls") or []:
    name, args = call["function"]["name"], call["function"]["arguments"]
    result = TOOLS[name](**args) if name in TOOLS else f"error: unknown tool {name}"
    history.append({"role": "tool", "tool_name": name, "content": result})
for m in history:
    print(m["role"], "|", m.get("tool_name", ""), "|", m["content"] or "(tool calls)")
```

Калькулятор здесь — заглушка, чтобы пример был коротким; в настоящем агенте стоит безопасный калькулятор из урока AI 18.1. Обратите внимание: название басни модель написала с заглавными буквами — инструмент должен быть снисходителен к форме (`lower()`), модель не обязана угадывать, как хранятся ключи.

## Настоящий агент

Полный агент на локальной модели — цикл из урока AI 18.2, где вместо сценария — запрос к Ollama. Этот пример на сайте не выполняется: нужна установленная Ollama и модель (урок AI 16.2), а ответы модели могут меняться от запуска к запуску:

```python norun
import ast
import json
import operator
import urllib.request

FABLES = {"the fox and the grapes": "It is easy to hate what you cannot have.",
          "the tortoise and the hare": "Slow and steady wins the race."}
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def calculate(expression: str) -> str:
    def ev(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return OPS[type(node.op)](ev(node.left), ev(node.right))
        raise ValueError("only numbers and + - * / are allowed")
    return str(ev(ast.parse(expression, mode="eval").body))


def fable_moral(title: str) -> str:
    return FABLES.get(title.lower().strip(), "unknown fable; known: " + ", ".join(sorted(FABLES)))


TOOLS = {"calculate": calculate, "fable_moral": fable_moral}
SPECS = [
    {"type": "function", "function": {"name": "calculate", "description": "Evaluate an arithmetic expression with + - * /.",
                                      "parameters": {"type": "object", "properties": {"expression": {"type": "string"}},
                                                     "required": ["expression"]}}},
    {"type": "function", "function": {"name": "fable_moral", "description": "Return the moral of a fable by its title.",
                                      "parameters": {"type": "object", "properties": {"title": {"type": "string"}},
                                                     "required": ["title"]}}},
]


def chat(messages):
    body = json.dumps({"model": "qwen3.5:9b", "messages": messages, "tools": SPECS, "stream": False,
                       "think": False, "options": {"temperature": 0, "seed": 0}}).encode("utf-8")
    req = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read().decode("utf-8"))["message"]


messages = [
    {"role": "system", "content": "Use the tools for arithmetic and for morals of fables. Answer briefly."},
    {"role": "user", "content": "How much is 17 * 23 + 5? And what is the moral of the fable about the fox and the grapes?"},
]
for step in range(1, 6):
    msg = chat(messages)
    messages.append(msg)
    calls = msg.get("tool_calls") or []
    if not calls:
        print(f"step {step}: answer: {msg['content']}")
        break
    for call in calls:
        name, args = call["function"]["name"], call["function"]["arguments"]
        result = TOOLS[name](**args) if name in TOOLS else f"unknown tool {name}"
        print(f"step {step}: call {name}({json.dumps(args)}) -> {result}")
        messages.append({"role": "tool", "tool_name": name, "content": result})
```

Так этот агент отработал у нас (09.12.2026, `qwen3.5:9b`, температура 0):

```text
step 1: call calculate({"expression": "17 * 23 + 5"}) -> 396
step 1: call fable_moral({"title": "The Fox and the Grapes"}) -> It is easy to hate what you cannot have.
step 2: answer: 17 * 23 + 5 equals 396. The moral of the fable about the fox and the grapes is that it is easy to hate what you cannot have.
```

Модель с первого шага разделила вопрос на две части и попросила оба инструмента сразу, а на втором шаге собрала ответ из их результатов. Число 396 она не «вспоминала» — его посчитал Python.

## Модели без встроенных инструментов

Не все модели обучены вызову функций. С такими работает старый способ: в системном промпте описать инструменты и **формат ответа** — «если нужен инструмент, ответь только JSON вида `{"tool": ..., "args": {...}}`», — а ответ разобрать и проверить, как в уроке AI 16.2. Этот путь хрупче: модель может добавить к JSON пояснения, ошибиться в кавычках, придумать инструмент. Поэтому разбор — с прощением мелочей и строгой проверкой сути:

```python
import json
import re

TOOLS = {"calculate", "fable_moral"}


def parse_call(text):
    """Extract a tool call from a free-text model answer: (tool, args) or None for a plain answer."""
    m = re.search(r"\{.*\}", text, re.DOTALL)              # the outermost {...}
    if not m:
        return None
    try:
        data = json.loads(m.group())
    except json.JSONDecodeError:
        return ("error", "the JSON could not be parsed; answer with valid JSON only")
    if not isinstance(data, dict) or data.get("tool") not in TOOLS or not isinstance(data.get("args"), dict):
        return ("error", f"use one of the tools {sorted(TOOLS)} with an 'args' object")
    return (data["tool"], data["args"])


for answer in ('{"tool": "calculate", "args": {"expression": "2+2"}}',
               'Sure! I will use a tool:\n```json\n{"tool": "fable_moral", "args": {"title": "the crow and the jug"}}\n```',
               '{"tool": "search_web", "args": {"q": "fox"}}',
               "{'tool': 'calculate', 'args': {}}",
               "The answer is 4."):
    print(parse_call(answer))
```

Ошибку разбора, как и ошибку инструмента, возвращают модели текстом — она получает шанс исправиться. А сам разбор нужно проверять на неудобных ответах, как здесь: с пояснениями, с выдуманным инструментом, с одинарными кавычками.

```quiz
? Как модель со встроенным вызовом функций сообщает о вызове?
+ отдельным полем ответа tool_calls с именем и аргументами
- обычным текстом, который нужно искать регулярным выражением
- она вызывает функцию сама

? Что делать, если модель попросила несколько вызовов в одном ответе?
+ выполнить все и добавить в историю по результату на каждый вызов
- выполнить только первый
- вернуть ошибку

? Почему инструменту стоит принимать «Fox and the Grapes» и «fox and the grapes» одинаково?
+ модель не знает, как хранятся ключи, и пишет название по-разному
- так быстрее работает словарь
- без этого Ollama вернёт ошибку

? Чем опасен путь «JSON в тексте» для моделей без встроенных инструментов?
+ модель может добавить пояснения, ошибиться в формате или придумать инструмент — разбор должен это ловить
- такие модели не умеют писать JSON совсем
- JSON нельзя разобрать в Python
```

## Практика

````task
id: ai-ex-18-tool-messages
title: Ответ модели в историю
---
Напишите `handle_reply(reply, tools)` — по ответу модели в формате Ollama вернуть список новых сообщений для истории: сам ответ, затем по сообщению `{"role": "tool", "tool_name": ..., "content": ...}` на каждый вызов. Аргументы могут прийти словарём или строкой JSON (так делают некоторые модели) — поддержите оба; неразборчивые аргументы — результат `"error: bad arguments"`, неизвестный инструмент — `"error: unknown tool <имя>"`. Если вызовов нет — вернуть только ответ и второе значение `True` («это финальный ответ»).
---starter
import json


def handle_reply(reply, tools):
    pass


tools = {"add": lambda a, b: str(a + b), "upper": lambda text: text.upper()}
replies = [
    {"role": "assistant", "content": "", "tool_calls": [
        {"function": {"name": "add", "arguments": {"a": 2, "b": 3}}},
        {"function": {"name": "upper", "arguments": "{\"text\": \"fox\"}"}}]},
    {"role": "assistant", "content": "", "tool_calls": [
        {"function": {"name": "delete", "arguments": {}}},
        {"function": {"name": "add", "arguments": "{a: 1}"}}]},
    {"role": "assistant", "content": "The answer is 5 and FOX."},
]
for r in replies:
    messages, final = handle_reply(r, tools)
    print(final, [(m["role"], m.get("tool_name"), m["content"]) for m in messages[1:]])
---solution
import json


def handle_reply(reply, tools):
    messages = [reply]
    calls = reply.get("tool_calls") or []
    if not calls:
        return messages, True
    for call in calls:
        name, args = call["function"]["name"], call["function"]["arguments"]
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except json.JSONDecodeError:
                args = None
        if name not in tools:
            result = f"error: unknown tool {name}"
        elif not isinstance(args, dict):
            result = "error: bad arguments"
        else:
            result = tools[name](**args)
        messages.append({"role": "tool", "tool_name": name, "content": result})
    return messages, False


tools = {"add": lambda a, b: str(a + b), "upper": lambda text: text.upper()}
replies = [
    {"role": "assistant", "content": "", "tool_calls": [
        {"function": {"name": "add", "arguments": {"a": 2, "b": 3}}},
        {"function": {"name": "upper", "arguments": "{\"text\": \"fox\"}"}}]},
    {"role": "assistant", "content": "", "tool_calls": [
        {"function": {"name": "delete", "arguments": {}}},
        {"function": {"name": "add", "arguments": "{a: 1}"}}]},
    {"role": "assistant", "content": "The answer is 5 and FOX."},
]
for r in replies:
    messages, final = handle_reply(r, tools)
    print(final, [(m["role"], m.get("tool_name"), m["content"]) for m in messages[1:]])
---tests
stdout:
False [('tool', 'add', '5'), ('tool', 'upper', 'FOX')]
False [('tool', 'delete', 'error: unknown tool delete'), ('tool', 'add', 'error: bad arguments')]
True []
---hint
Строку аргументов разберите `json.loads` в `try`; `{a: 1}` без кавычек у ключа — не JSON. Сначала проверьте, есть ли инструмент, потом — разобрались ли аргументы.
````

````task
id: ai-ex-18-system-prompt
title: Промпт для модели без инструментов
---
Для модели без встроенного вызова функций напишите `tools_prompt(funcs)` — текст системного промпта: строка `You can use these tools:`, затем по строке на функцию вида `- имя(параметр: тип, ...): описание` (тип — имя аннотации, описание — первая строка строки документации), затем пустая строка и правило `To use a tool, answer with JSON only: {"tool": "<name>", "args": {...}}. Otherwise answer in plain text.` Напечатайте промпт для двух функций.
---starter
import inspect


def tools_prompt(funcs):
    pass


def spindle_speed(diameter_mm: float, cutting_speed_m_min: float) -> float:
    """Spindle speed in rpm for a tool diameter and a cutting speed.

    n = 1000 * v / (pi * d)
    """


def material_info(name: str) -> str:
    """Recommended cutting speed for a material, m/min."""


print(tools_prompt([spindle_speed, material_info]))
---solution
import inspect


def tools_prompt(funcs):
    lines = ["You can use these tools:"]
    for f in funcs:
        params = ", ".join(f"{n}: {p.annotation.__name__}" for n, p in inspect.signature(f).parameters.items())
        lines.append(f"- {f.__name__}({params}): {inspect.getdoc(f).splitlines()[0]}")
    lines.append("")
    lines.append('To use a tool, answer with JSON only: {"tool": "<name>", "args": {...}}. Otherwise answer in plain text.')
    return "\n".join(lines)


def spindle_speed(diameter_mm: float, cutting_speed_m_min: float) -> float:
    """Spindle speed in rpm for a tool diameter and a cutting speed.

    n = 1000 * v / (pi * d)
    """


def material_info(name: str) -> str:
    """Recommended cutting speed for a material, m/min."""


print(tools_prompt([spindle_speed, material_info]))
---tests
stdout:
You can use these tools:
- spindle_speed(diameter_mm: float, cutting_speed_m_min: float): Spindle speed in rpm for a tool diameter and a cutting speed.
- material_info(name: str): Recommended cutting speed for a material, m/min.

To use a tool, answer with JSON only: {"tool": "<name>", "args": {...}}. Otherwise answer in plain text.
---hint
Имя типа из аннотации — `p.annotation.__name__` (`float`, `str`). Строки промпта соберите списком и склейте `"\n".join(...)`.
````
