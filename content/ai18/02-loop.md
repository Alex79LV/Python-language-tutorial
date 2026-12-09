---
id: ai-agent-loop
title: Цикл агента
summary: Агент — цикл «модель решает → программа выполняет инструмент → результат возвращается модели» до ответа; история сообщений с ролями user, assistant и tool; ReAct — мысль, действие, наблюдение; модель-сценарий вместо настоящей, чтобы цикл был виден и повторялся; ограничения — число шагов, защита от зацикливания, бюджет; журнал шагов.
---

## Модель плюс цикл

Один вызов инструмента (урок AI 18.1) — ещё не агент. **Агент** — это **цикл**: модель смотрит на задачу и всё, что уже произошло, и решает — вызвать инструмент или ответить. Программа выполняет вызов и дописывает результат в историю. Модель снова смотрит на историю — и так, пока не будет готов ответ:

```text
задача ─▶ модель ─┬─ вызов инструмента ─▶ программа выполняет ─▶ результат в историю ─┐
                  │                                                                      │
                  └─ ответ ─▶ конец            ◀──────────── снова модель ◀──────────────┘
```

Этот приём называют **ReAct** (*reason + act*, 2022): модель чередует **мысль** («сначала нужно узнать расстояние»), **действие** (вызов инструмента) и **наблюдение** (его результат). Вся «память» агента — **история сообщений** с ролями (урок AI 16.2): `user` — задача, `assistant` — ответы и вызовы модели, `tool` — результаты инструментов.

## Модель-сценарий

Настоящая модель (урок AI 18.3) работает только на компьютере с Ollama и отвечает каждый раз немного по-разному. Чтобы увидеть устройство цикла и чтобы пример давал одинаковый вывод везде, заменим её **сценарием**: функцией, которая смотрит на историю и по простым правилам решает, что делать. Это обычный приём и в настоящей разработке: цикл агента тестируют с поддельной моделью, а настоящую подключают отдельно (урок AI 18.5).

Задача — «расстояние от Риги до Таллина и обратно, в милях». Инструменты: таблица расстояний и калькулятор:

```python
import json

DISTANCES_KM = {("riga", "tallinn"): 310, ("riga", "vilnius"): 290, ("tallinn", "vilnius"): 600}


def distance_km(a: str, b: str) -> str:
    key = tuple(sorted((a.lower(), b.lower())))
    return str(DISTANCES_KM[key]) if key in DISTANCES_KM else "error: unknown route"


def calculate(expression: str) -> str:
    allowed = set("0123456789.+-*/() ")
    if not set(expression) <= allowed:
        return "error: only numbers and + - * / ( )"
    return str(round(eval(expression), 2))     # safe here: only digits and operators can reach eval


TOOLS = {"distance_km": distance_km, "calculate": calculate}


def scripted_model(messages):
    """Stand-in for an LLM: looks at the history and decides the next step by fixed rules."""
    results = [m for m in messages if m["role"] == "tool"]
    if not results:
        return {"thought": "I need the distance first.",
                "call": {"tool": "distance_km", "args": {"a": "Riga", "b": "Tallinn"}}}
    if len(results) == 1:
        km = results[0]["content"]
        return {"thought": "Round trip is twice the distance; 1 mile = 1.609 km.",
                "call": {"tool": "calculate", "args": {"expression": f"{km} * 2 / 1.609"}}}
    return {"thought": "I have everything.", "answer": f"About {results[1]['content']} miles there and back."}


def run_agent(task, model, tools, max_steps=5):
    messages = [{"role": "user", "content": task}]
    for step in range(1, max_steps + 1):
        reply = model(messages)
        messages.append({"role": "assistant", "content": json.dumps(reply)})
        print(f"step {step} thought: {reply['thought']}")
        if "answer" in reply:
            print(f"step {step} answer : {reply['answer']}")
            return reply["answer"], messages
        call = reply["call"]
        result = tools[call["tool"]](**call["args"])
        print(f"step {step} action : {call['tool']}({call['args']}) -> {result}")
        messages.append({"role": "tool", "content": result})
    return None, messages                     # out of steps


answer, history = run_agent("Distance from Riga to Tallinn and back, in miles?", scripted_model, TOOLS)
print(len(history), "messages:", [m["role"] for m in history])
```

Калькулятор здесь короткий: строку `eval` получает только после проверки, что в ней одни цифры, точки, скобки и знаки действий. Безопаснее разбирать выражение деревом, как в уроке AI 18.1. История в конце — ровно то, что настоящая модель видела бы на каждом шаге: задача, её ответы и результаты инструментов по очереди.

## Ограничения цикла

Настоящая модель ошибается: зовёт несуществующий инструмент, повторяет один и тот же вызов, ходит по кругу. Цикл агента без ограничений — это бесконечный цикл, который ещё и тратит деньги (облачная модель берёт плату за каждый токен) или время (локальная думает секунды на каждый шаг). Поэтому у каждого агента есть **предохранители**:

- **предел шагов** (`max_steps`) — дальше агент останавливается и честно говорит, что не справился;
- **защита от зацикливания** — тот же вызов с теми же аргументами второй раз не выполняется, модели возвращают подсказку;
- **бюджет** — предел токенов, времени или числа вызовов дорогих инструментов;
- **журнал** — каждый шаг записывается: что модель «подумала», что вызвала, что получила. Без журнала понять, почему агент сделал глупость, невозможно.

Модель-сценарий, которая «застряла» и зовёт одно и то же, — проверим предохранители:

```python
import json


def stuck_model(messages):
    """A model that keeps asking for the same thing."""
    return {"thought": "Let me check the sensor again.", "call": {"tool": "read_sensor", "args": {"name": "T1"}}}


def read_sensor(name: str) -> str:
    return "21.5"


def run_agent(task, model, tools, max_steps=6):
    messages = [{"role": "user", "content": task}]
    seen = set()
    log = []
    for step in range(1, max_steps + 1):
        reply = model(messages)
        messages.append({"role": "assistant", "content": json.dumps(reply)})
        if "answer" in reply:
            log.append(f"{step}: answer")
            return reply["answer"], log
        call = reply["call"]
        key = (call["tool"], json.dumps(call["args"], sort_keys=True))
        if key in seen:
            result = "error: you already made this exact call; use its result or answer"
            log.append(f"{step}: repeated {call['tool']} - not executed")
        elif call["tool"] not in tools:
            result = f"error: unknown tool {call['tool']}"
            log.append(f"{step}: unknown tool")
        else:
            seen.add(key)
            result = tools[call["tool"]](**call["args"])
            log.append(f"{step}: {call['tool']} -> {result}")
        messages.append({"role": "tool", "content": result})
    log.append(f"stopped: no answer after {max_steps} steps")
    return None, log


answer, log = run_agent("What is the temperature?", stuck_model, {"read_sensor": read_sensor})
print("answer:", answer)
print("\n".join(log))
```

Датчик опрошен один раз, повторы не выполнялись, через 6 шагов агент остановился. Настоящая модель, получив ошибку «you already made this exact call», обычно исправляется — а если нет, сработает предел шагов.

```quiz
? Чем агент отличается от одного вызова инструмента?
+ это цикл: модель решает, программа выполняет, результат возвращается модели — до ответа
- агент вызывает инструменты без модели
- агент работает только в облаке

? Что хранит история сообщений агента?
+ задачу, ответы и вызовы модели и результаты инструментов по порядку
- только последний ответ модели
- веса модели

? Зачем в примере модель-сценарий вместо настоящей модели?
+ чтобы цикл был виден и давал одинаковый вывод; так же агентов тестируют с поддельной моделью
- настоящие модели не умеют вызывать инструменты
- сценарий умнее модели

? Зачем агенту предел шагов?
+ модель может зациклиться, а каждый шаг стоит времени или денег
- без него модель не вызовет инструмент
- он ускоряет модель
```

## Практика

````task
id: ai-ex-18-run-agent
title: Цикл с журналом
---
Напишите `run_agent(task, model, tools, max_steps)`: история — список словарей `{"role", "content"}`; модель возвращает словарь с `call` (`{"tool", "args"}`) или с `answer`. Выполняйте вызовы; неизвестный инструмент или ошибка внутри него (исключение) — результат `"error: ..."` с типом и текстом исключения, цикл продолжается. Верните `(ответ или None, журнал)`, журнал — строки `"<шаг>: <инструмент> -> <результат>"` и в конце `"<шаг>: answer"` или `"stopped after <N> steps"`.
---starter
def run_agent(task, model, tools, max_steps):
    pass


def divide(a: float, b: float) -> str:
    return str(a / b)


def model(messages):
    tool_results = [m["content"] for m in messages if m["role"] == "tool"]
    if len(tool_results) == 0:
        return {"call": {"tool": "divide", "args": {"a": 10, "b": 0}}}
    if len(tool_results) == 1:
        return {"call": {"tool": "multiply", "args": {"a": 2, "b": 3}}}
    if len(tool_results) == 2:
        return {"call": {"tool": "divide", "args": {"a": 10, "b": 4}}}
    return {"answer": "10 / 4 = " + tool_results[-1]}


answer, log = run_agent("Divide 10 by something", model, {"divide": divide}, 6)
print(answer)
print("\n".join(log))
answer, log = run_agent("Same, too few steps", model, {"divide": divide}, 2)
print(answer)
print("\n".join(log))
---solution
def run_agent(task, model, tools, max_steps):
    messages = [{"role": "user", "content": task}]
    log = []
    for step in range(1, max_steps + 1):
        reply = model(messages)
        messages.append({"role": "assistant", "content": str(reply)})
        if "answer" in reply:
            log.append(f"{step}: answer")
            return reply["answer"], log
        call = reply["call"]
        if call["tool"] not in tools:
            result = f"error: unknown tool {call['tool']}"
        else:
            try:
                result = str(tools[call["tool"]](**call["args"]))
            except Exception as e:
                result = f"error: {type(e).__name__}: {e}"
        log.append(f"{step}: {call['tool']} -> {result}")
        messages.append({"role": "tool", "content": result})
    log.append(f"stopped after {max_steps} steps")
    return None, log


def divide(a: float, b: float) -> str:
    return str(a / b)


def model(messages):
    tool_results = [m["content"] for m in messages if m["role"] == "tool"]
    if len(tool_results) == 0:
        return {"call": {"tool": "divide", "args": {"a": 10, "b": 0}}}
    if len(tool_results) == 1:
        return {"call": {"tool": "multiply", "args": {"a": 2, "b": 3}}}
    if len(tool_results) == 2:
        return {"call": {"tool": "divide", "args": {"a": 10, "b": 4}}}
    return {"answer": "10 / 4 = " + tool_results[-1]}


answer, log = run_agent("Divide 10 by something", model, {"divide": divide}, 6)
print(answer)
print("\n".join(log))
answer, log = run_agent("Same, too few steps", model, {"divide": divide}, 2)
print(answer)
print("\n".join(log))
---tests
stdout:
10 / 4 = 2.5
1: divide -> error: ZeroDivisionError: division by zero
2: multiply -> error: unknown tool multiply
3: divide -> 2.5
4: answer
None
1: divide -> error: ZeroDivisionError: division by zero
2: multiply -> error: unknown tool multiply
stopped after 2 steps
---hint
Ошибку инструмента ловите `try/except Exception` и превращайте в строку `error: ZeroDivisionError: ...` — модель увидит её как обычный результат и сможет сменить план.
````

````task
id: ai-ex-18-budget
title: Бюджет на дорогие инструменты
---
Добавьте к циклу **бюджет**: у каждого инструмента цена (словарь `COST`, по умолчанию 1), общий бюджет — `budget`. Если вызов не помещается в остаток бюджета, он не выполняется, а модели возвращается `"error: budget exceeded (left N)"`, где N — остаток. Модель-сценарий в заготовке сначала дважды вызывает дорогой поиск, потом дешёвый калькулятор и отвечает. Напечатайте журнал и остаток бюджета при бюджете 10 и 25.
---starter
COST = {"web_search": 10, "calculate": 1}


def web_search(query: str) -> str:
    return f"results for {query!r}"


def calculate(expression: str) -> str:
    return "42"


def model(messages):
    n = sum(1 for m in messages if m["role"] == "tool")
    plan = [{"call": {"tool": "web_search", "args": {"query": "spindle speed"}}},
            {"call": {"tool": "web_search", "args": {"query": "feed rate"}}},
            {"call": {"tool": "calculate", "args": {"expression": "6 * 7"}}},
            {"answer": "done"}]
    return plan[n]


def run_agent(task, model, tools, budget, max_steps=6):
    pass


for budget in (10, 25):
    answer, log, left = run_agent("Plan the cut", model, {"web_search": web_search, "calculate": calculate}, budget)
    print(budget, answer, left)
    print("\n".join(log))
---solution
COST = {"web_search": 10, "calculate": 1}


def web_search(query: str) -> str:
    return f"results for {query!r}"


def calculate(expression: str) -> str:
    return "42"


def model(messages):
    n = sum(1 for m in messages if m["role"] == "tool")
    plan = [{"call": {"tool": "web_search", "args": {"query": "spindle speed"}}},
            {"call": {"tool": "web_search", "args": {"query": "feed rate"}}},
            {"call": {"tool": "calculate", "args": {"expression": "6 * 7"}}},
            {"answer": "done"}]
    return plan[n]


def run_agent(task, model, tools, budget, max_steps=6):
    messages = [{"role": "user", "content": task}]
    log = []
    left = budget
    for step in range(1, max_steps + 1):
        reply = model(messages)
        if "answer" in reply:
            log.append(f"{step}: answer")
            return reply["answer"], log, left
        call = reply["call"]
        price = COST.get(call["tool"], 1)
        if price > left:
            result = f"error: budget exceeded (left {left})"
        else:
            left -= price
            result = tools[call["tool"]](**call["args"])
        log.append(f"{step}: {call['tool']} -> {result}")
        messages.append({"role": "tool", "content": result})
    return None, log, left


for budget in (10, 25):
    answer, log, left = run_agent("Plan the cut", model, {"web_search": web_search, "calculate": calculate}, budget)
    print(budget, answer, left)
    print("\n".join(log))
---tests
stdout:
10 done 0
1: web_search -> results for 'spindle speed'
2: web_search -> error: budget exceeded (left 0)
3: calculate -> error: budget exceeded (left 0)
4: answer
25 done 4
1: web_search -> results for 'spindle speed'
2: web_search -> results for 'feed rate'
3: calculate -> 42
4: answer
---hint
Перед выполнением сравните цену с остатком. Отказ — тоже результат инструмента: он попадает в историю, и модель (здесь — сценарий) идёт дальше.
````
