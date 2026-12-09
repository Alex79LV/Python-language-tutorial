---
id: ai-agent-testing
title: Проверка агента
summary: Агента нельзя проверить одним удачным разговором; тесты цикла с поддельной моделью — unittest и сценарии ответов; запись разговора и его воспроизведение; набор задач с проверкой ответа и траектории; доля решённых задач, шаги и вызовы; сравнение двух версий агента; ошибки, которые ловят только такие тесты.
---

## Один разговор — не проверка

Агент из урока AI 18.3 ответил правильно — значит ли это, что он работает? Нет. Модель отвечает чуть по-разному, задачи бывают другие, инструменты ошибаются. Агента проверяют, как любую программу (уроки 12.2–12.3), только в два слоя:

1. **Код вокруг модели** — цикл, разбор ответов, проверку вызовов, предохранители — проверяют **без настоящей модели**: с поддельной, которая отвечает заранее записанными сообщениями. Такие тесты быстрые, бесплатные и всегда дают один результат.
2. **Агента целиком** — с настоящей моделью — на **наборе задач** с известными ответами; результат — доля решённых, а не «работает / не работает».

## Поддельная модель

Поддельная модель — список ответов, которые она выдаёт по очереди, и запись того, что ей показали. Тест проверяет, что цикл правильно выполнил вызовы, передал результаты и остановился:

```python
import io
import unittest


class FakeModel:
    """Returns the scripted replies one by one and remembers every history it was shown."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.seen = []

    def __call__(self, messages):
        self.seen.append([dict(m) for m in messages])
        return self.replies.pop(0)


def run_agent(task, model, tools, max_steps=5):
    messages = [{"role": "user", "content": task}]
    for _ in range(max_steps):
        reply = model(messages)
        if "answer" in reply:
            return reply["answer"]
        name, args = reply["call"]["tool"], reply["call"]["args"]
        try:
            result = str(tools[name](**args)) if name in tools else f"error: unknown tool {name}"
        except Exception as e:
            result = f"error: {type(e).__name__}"
        messages.append({"role": "tool", "content": result})
    return None


class AgentLoopTest(unittest.TestCase):
    def test_tool_result_reaches_the_model(self):
        model = FakeModel([{"call": {"tool": "add", "args": {"a": 2, "b": 3}}}, {"answer": "5"}])
        self.assertEqual(run_agent("2+3?", model, {"add": lambda a, b: a + b}), "5")
        self.assertEqual(model.seen[1][-1], {"role": "tool", "content": "5"})

    def test_unknown_tool_is_reported_not_raised(self):
        model = FakeModel([{"call": {"tool": "rm", "args": {}}}, {"answer": "sorry"}])
        self.assertEqual(run_agent("x", model, {}), "sorry")
        self.assertIn("unknown tool rm", model.seen[1][-1]["content"])

    def test_tool_exception_is_reported(self):
        model = FakeModel([{"call": {"tool": "div", "args": {"a": 1, "b": 0}}}, {"answer": "cannot"}])
        run_agent("1/0", model, {"div": lambda a, b: a / b})
        self.assertEqual(model.seen[1][-1]["content"], "error: ZeroDivisionError")

    def test_stops_after_max_steps(self):
        model = FakeModel([{"call": {"tool": "add", "args": {"a": 1, "b": 1}}}] * 10)
        self.assertIsNone(run_agent("loop", model, {"add": lambda a, b: a + b}, max_steps=3))
        self.assertEqual(len(model.seen), 3)


suite = unittest.defaultTestLoader.loadTestsFromTestCase(AgentLoopTest)
result = unittest.TextTestRunner(stream=io.StringIO()).run(suite)     # the report with timing is not printed
print("ran", result.testsRun, "failures", len(result.failures), "errors", len(result.errors))
print("ok" if result.wasSuccessful() else "FAILED")
```

Четыре теста — четыре поведения, которые настоящая модель воспроизвела бы только случайно: ошибка инструмента, несуществующий инструмент, зацикливание. С поддельной моделью они проверяются каждый раз.

## Запись и воспроизведение

Ответы **настоящей** модели тоже можно превратить в тест: записать разговор один раз (как в уроке AI 18.3) и потом воспроизводить записанные ответы поддельной моделью. Такой тест ловит **поломки в своём коде**: если после правки цикл передаст модели не то или по-другому разберёт её ответ, воспроизведение разойдётся с записью.

```python
import json

# a recorded conversation: what the real model answered at every step (qwen3.5:9b, 09.12.2026)
RECORDING = json.loads("""[
 {"tool_calls": [{"function": {"name": "calculate", "arguments": {"expression": "17 * 23 + 5"}}},
                 {"function": {"name": "fable_moral", "arguments": {"title": "The Fox and the Grapes"}}}]},
 {"content": "17 * 23 + 5 equals 396. The moral of the fable about the fox and the grapes is that it is easy to hate what you cannot have."}
]""")
EXPECTED_TOOL_RESULTS = ["396", "It is easy to hate what you cannot have."]


def replay(recording, tools):
    """Feed the recorded model replies to the agent code; return the tool results it produced."""
    produced = []
    for reply in recording:
        for call in reply.get("tool_calls", []):
            name, args = call["function"]["name"], call["function"]["arguments"]
            produced.append(tools[name](**args))
    return produced


FABLES = {"the fox and the grapes": "It is easy to hate what you cannot have."}
good_tools = {"calculate": lambda expression: str(17 * 23 + 5),
              "fable_moral": lambda title: FABLES.get(title.lower(), "unknown fable")}
broken_tools = {"calculate": lambda expression: str(17 * 23 + 5),
                "fable_moral": lambda title: FABLES.get(title, "unknown fable")}      # forgot lower()

for name, tools in (("good", good_tools), ("broken", broken_tools)):
    got = replay(RECORDING, tools)
    print(name, "OK" if got == EXPECTED_TOOL_RESULTS else f"MISMATCH: {got}")
```

«Сломанная» версия забыла `lower()` — и записанный настоящий вызов с названием «The Fox and the Grapes» сразу это показал. Без записи такую ошибку нашёл бы пользователь.

## Набор задач

Агента целиком оценивают на **наборе задач**: у каждой — вопрос, правильный ответ и, по желанию, требования к траектории (какие инструменты нужно было вызвать, сколько шагов допустимо). Результат — **доля решённых задач**, среднее число шагов и вызовов. Так сравнивают версии агента: другой промпт, другая модель, новые инструменты. Покажем на двух «агентах»-сценариях: аккуратном, который проверяет единицы, и торопливом, который их путает:

```python
TASKS = [
    {"q": "2.5 km in m", "answer": "2500", "must_call": "convert"},
    {"q": "300 mm in m", "answer": "0.3", "must_call": "convert"},
    {"q": "1200 rpm in rev/s", "answer": "20", "must_call": "calculate"},
    {"q": "the moral of the crow and the jug", "answer": "Little by little does the trick.", "must_call": "fable_moral"},
]


def careful_agent(q):
    """Returns (answer, tools called, steps)."""
    table = {"2.5 km in m": ("2500", ["convert"]), "300 mm in m": ("0.3", ["convert"]),
             "1200 rpm in rev/s": ("20", ["calculate"]),
             "the moral of the crow and the jug": ("Little by little does the trick.", ["fable_moral"])}
    answer, calls = table[q]
    return answer, calls, len(calls) + 1


def hasty_agent(q):
    table = {"2.5 km in m": ("2500", []), "300 mm in m": ("3", ["calculate"]),
             "1200 rpm in rev/s": ("20", ["calculate", "calculate"]),
             "the moral of the crow and the jug": ("Slow and steady wins the race.", [])}
    answer, calls = table[q]
    return answer, calls, len(calls) + 1


def evaluate(agent):
    solved = right_answer = 0
    steps = calls = 0
    for t in TASKS:
        answer, called, n = agent(t["q"])
        ok_answer = answer == t["answer"]
        ok_path = t["must_call"] in called
        right_answer += ok_answer
        solved += ok_answer and ok_path
        steps += n
        calls += len(called)
    n = len(TASKS)
    return f"right answers {right_answer}/{n}, solved properly {solved}/{n}, mean steps {steps / n:.2f}, calls {calls}"


for agent in (careful_agent, hasty_agent):
    print(f"{agent.__name__:14} {evaluate(agent)}")
```

У торопливого агента один ответ верный «случайно»: 2,5 км = 2500 м он «знал» и без инструмента. Поэтому проверяют не только ответ, но и **траекторию**: задача считается решённой, если ответ верен **и** получен правильным путём. Агент, который угадывает, сломается на следующем, менее знакомом вопросе.

С настоящей моделью каждую задачу прогоняют несколько раз: ответы немного случайны, и честная оценка — доля успешных прогонов (урок AI 6.6 — та же идея, что кросс-валидация: одна проверка ненадёжна).

```quiz
? Зачем тестировать цикл агента с поддельной моделью?
+ тесты быстрые, бесплатные и всегда дают один результат; можно проверить ошибки, которые настоящая модель выдаст лишь случайно
- настоящую модель тестировать нельзя
- поддельная модель умнее настоящей

? Что ловит воспроизведение записанного разговора?
+ поломки в своём коде: если после правки агент обработает записанные ответы модели иначе, тест разойдётся
- ошибки самой модели
- медленную работу сети

? Почему кроме ответа проверяют траекторию агента?
+ верный ответ мог быть угадан без нужного инструмента — на другом вопросе такой агент ошибётся
- траектория важнее ответа
- без неё нельзя посчитать время

? Как честно оценить агента с настоящей моделью?
+ прогнать набор задач, каждую несколько раз, и считать долю успешных прогонов
- проверить на одном удачном вопросе
- спросить модель, уверена ли она
```

## Практика

````task
id: ai-ex-18-fake-model
title: Поддельная модель с проверкой
---
Напишите класс `FakeModel(replies)`: при вызове с историей возвращает следующий ответ из списка и запоминает копию истории в `seen`; если ответы кончились — `RuntimeError("no more scripted replies")`. Метод `assert_saw_tool_result(step, text)` проверяет, что в истории, показанной на шаге `step` (с 0), последнее сообщение — роли `tool` и содержит `text`, иначе `AssertionError` с понятным текстом. Проверьте на цикле из заготовки.
---starter
class FakeModel:
    pass


def run_agent(task, model, tools, max_steps=4):
    messages = [{"role": "user", "content": task}]
    for _ in range(max_steps):
        reply = model(messages)
        if "answer" in reply:
            return reply["answer"]
        name, args = reply["call"]["tool"], reply["call"]["args"]
        messages.append({"role": "tool", "content": str(tools[name](**args))})
    return None


model = FakeModel([{"call": {"tool": "sq", "args": {"x": 7}}}, {"answer": "49"}])
print(run_agent("7 squared?", model, {"sq": lambda x: x * x}))
model.assert_saw_tool_result(1, "49")
print(len(model.seen), [m["role"] for m in model.seen[1]])
try:
    model.assert_saw_tool_result(0, "49")
except AssertionError as e:
    print("AssertionError:", e)
try:
    run_agent("again", model, {"sq": lambda x: x * x})
except RuntimeError as e:
    print("RuntimeError:", e)
---solution
class FakeModel:
    def __init__(self, replies):
        self.replies = list(replies)
        self.seen = []

    def __call__(self, messages):
        self.seen.append([dict(m) for m in messages])
        if not self.replies:
            raise RuntimeError("no more scripted replies")
        return self.replies.pop(0)

    def assert_saw_tool_result(self, step, text):
        last = self.seen[step][-1]
        if last["role"] != "tool" or text not in last["content"]:
            raise AssertionError(f"step {step}: expected a tool result with {text!r}, got {last}")


def run_agent(task, model, tools, max_steps=4):
    messages = [{"role": "user", "content": task}]
    for _ in range(max_steps):
        reply = model(messages)
        if "answer" in reply:
            return reply["answer"]
        name, args = reply["call"]["tool"], reply["call"]["args"]
        messages.append({"role": "tool", "content": str(tools[name](**args))})
    return None


model = FakeModel([{"call": {"tool": "sq", "args": {"x": 7}}}, {"answer": "49"}])
print(run_agent("7 squared?", model, {"sq": lambda x: x * x}))
model.assert_saw_tool_result(1, "49")
print(len(model.seen), [m["role"] for m in model.seen[1]])
try:
    model.assert_saw_tool_result(0, "49")
except AssertionError as e:
    print("AssertionError:", e)
try:
    run_agent("again", model, {"sq": lambda x: x * x})
except RuntimeError as e:
    print("RuntimeError:", e)
---tests
stdout:
49
2 ['user', 'tool']
AssertionError: step 0: expected a tool result with '49', got {'role': 'user', 'content': '7 squared?'}
RuntimeError: no more scripted replies
---hint
Историю копируйте при записи (`[dict(m) for m in messages]`): цикл дальше дописывает в тот же список, и без копии все записи окажутся одинаковыми.
````

````task
id: ai-ex-18-eval
title: Оценка по прогонам
---
Агент с настоящей моделью случаен. Дан результат прогонов: для каждой задачи — список исходов (`True` — решена). Напишите `report(runs)` — для каждой задачи строку `имя: k/n (p%)` и в конце `overall: p%` (доля успешных прогонов всех задач), `flaky: [...]` (задачи, решённые не во всех и не в нуле прогонов, по алфавиту) и `never: [...]` (ни разу не решённые). Проценты — целые, округление `round`.
---starter
def report(runs):
    pass


runs = {
    "convert units": [True, True, True, True, True],
    "fable moral": [True, False, True, True, False],
    "spindle speed": [False, False, False, False, False],
    "read log": [True, True, False, True, True],
}
print("\n".join(report(runs)))
print("\n".join(report({"one": [True]})))
---solution
def report(runs):
    lines = []
    total = ok = 0
    flaky, never = [], []
    for name, results in runs.items():
        k, n = sum(results), len(results)
        total += n
        ok += k
        lines.append(f"{name}: {k}/{n} ({round(100 * k / n)}%)")
        if k == 0:
            never.append(name)
        elif k < n:
            flaky.append(name)
    lines.append(f"overall: {round(100 * ok / total)}%")
    lines.append(f"flaky: {sorted(flaky)}")
    lines.append(f"never: {sorted(never)}")
    return lines


runs = {
    "convert units": [True, True, True, True, True],
    "fable moral": [True, False, True, True, False],
    "spindle speed": [False, False, False, False, False],
    "read log": [True, True, False, True, True],
}
print("\n".join(report(runs)))
print("\n".join(report({"one": [True]})))
---tests
stdout:
convert units: 5/5 (100%)
fable moral: 3/5 (60%)
spindle speed: 0/5 (0%)
read log: 4/5 (80%)
overall: 60%
flaky: ['fable moral', 'read log']
never: ['spindle speed']
one: 1/1 (100%)
overall: 100%
flaky: []
never: []
---hint
`sum` списка `True/False` считает успехи. «Нестабильные» задачи (*flaky*) — самые полезные для разбора: агент умеет их решать, но не всегда; причина обычно в промпте или в описании инструмента.
````
