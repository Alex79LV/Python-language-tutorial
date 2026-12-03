---
id: ai-llm-prompts
title: Чат-модели и промпты
summary: Чат — это продолжение одной строки текста; роли system, user, assistant и шаблон чата со служебными токенами; как из «писателя» делают ассистента — предобучение, дообучение на инструкциях, обучение по оценкам людей; промпт: задача, примеры (обучение в контексте), формат ответа; ответ в JSON и его проверка разбором; локальная модель через Ollama — только на своём компьютере.
---

## Чат — это продолжение текста

Модель-«писатель» (урок AI 15.5) умеет одно: продолжать текст. Как же она «отвечает на вопросы»? Разговор **превращают в одну строку** по шаблону, и модель продолжает её — дописывает реплику ассистента. Реплики помечают **ролями**:

- `system` — правила для всего разговора («ты учитель, отвечай кратко»);
- `user` — сообщения человека;
- `assistant` — ответы модели (и прошлые тоже: модель «помнит» разговор только потому, что вся переписка каждый раз подаётся на вход заново).

Границы реплик отмечают **служебными токенами**, которых не бывает в обычном тексте. У моделей Qwen это формат ChatML — `<|im_start|>` и `<|im_end|>`:

```python
def chat_template(messages):
    text = ""
    for m in messages:
        text += f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n"
    return text + "<|im_start|>assistant\n"          # the model continues from here


messages = [
    {"role": "system", "content": "You are a teacher of fables. Answer in one short sentence."},
    {"role": "user", "content": "What is the moral of the fable about the tortoise and the hare?"},
]
print(chat_template(messages))
```

Модель допишет ответ и затем токен `<|im_end|>` — по нему программа понимает, что реплика закончена, и останавливает генерацию.

## Из писателя — ассистент

Модель, обученная только продолжать тексты из интернета, на вопрос часто отвечает… ещё одним вопросом или списком похожих вопросов — такое продолжение тоже правдоподобно. Ассистента из неё делают в три этапа:

| Этап | На чём учат | Что получается |
|---|---|---|
| предобучение | триллионы токенов текстов: предсказывать следующий токен | знание языка и фактов, «писатель» |
| дообучение на инструкциях (SFT) | десятки тысяч примеров «запрос → хороший ответ» в шаблоне чата | следует инструкциям, отвечает в нужной форме |
| обучение по предпочтениям (RLHF, DPO) | пары ответов, где люди отметили лучший | ответы полезнее, вежливее, реже вредные |

Архитектура на всех этапах одна и та же — та, что в части 15; меняются только данные.

## Хороший промпт

Текст, который получает модель, — **промпт** (*prompt*). От него зависит очень многое, потому что модель продолжает именно его. Что помогает:

1. **Задача и роль** — коротко и конкретно: что сделать, для кого, какой длины.
2. **Контекст** — данные, на которые нужно опираться (документ, таблица, найденные куски — урок AI 16.3).
3. **Примеры** — пара образцов «вход → выход» прямо в промпте. Модель подхватывает узор без всякого обучения весов — это называют **обучением в контексте** (*in-context learning*, few-shot).
4. **Формат ответа** — например, «ответь JSON с полями…», чтобы ответ можно было разобрать программой.

```python
import json

examples = [
    ("Great coffee and friendly staff", {"sentiment": "pos", "topic": "staff"}),
    ("The soup was cold", {"sentiment": "neg", "topic": "food"}),
]


def few_shot_prompt(review):
    lines = ["Classify the cafe review. Answer with JSON: "
             '{"sentiment": "pos" or "neg", "topic": "food", "staff" or "place"}.', ""]
    for text, label in examples:
        lines += [f"Review: {text}", f"Answer: {json.dumps(label)}", ""]
    lines += [f"Review: {review}", "Answer:"]
    return "\n".join(lines)


print(few_shot_prompt("Noisy room, but the cake was lovely"))
```

## Ответ модели — проверять

Даже попросив JSON, нельзя полагаться, что ответ будет ровно JSON: модель может добавить вступление («Sure! Here is…»), обернуть ответ в блок кода, ошибиться в поле. Ответ **разбирают и проверяют**, а при неудаче — переспрашивают или используют запасной вариант:

```python
import json
import re

ALLOWED = {"sentiment": {"pos", "neg"}, "topic": {"food", "staff", "place"}}


def parse_answer(text):
    m = re.search(r"\{.*?\}", text, re.DOTALL)          # the first {...} in the answer
    if not m:
        return None
    try:
        data = json.loads(m.group())
    except json.JSONDecodeError:
        return None
    if set(data) != set(ALLOWED) or any(data[k] not in ALLOWED[k] for k in ALLOWED):
        return None
    return data


for answer in ('{"sentiment": "pos", "topic": "food"}',
               'Sure! Here it is:\n```json\n{"sentiment": "neg", "topic": "place"}\n```',
               '{"sentiment": "positive", "topic": "food"}',
               "{'sentiment': 'pos', 'topic': 'food'}",
               "I think it is positive."):
    print(parse_answer(answer))
```

Третий ответ — правильный по смыслу, но слово `positive` не из списка; четвёртый — с одинарными кавычками, это не JSON. Программа должна такие ответы ловить, а не падать.

## Локальная модель

Для опытов не нужен облачный сервис: небольшие открытые модели работают на обычном компьютере. Например, программа **Ollama** запускает модель и даёт к ней HTTP-интерфейс на `http://127.0.0.1:11434`. Обратиться к нему можно стандартным `urllib` (урок 9.6 — JSON). Этот пример на сайте не выполняется: нужна установленная Ollama и скачанная модель (у нас — `qwen3.5:9b`, около 6 ГБ), а ответ может меняться от запуска к запуску:

```python norun
import json
import urllib.request


def chat(messages, temperature=0.2, seed=0):
    body = json.dumps({"model": "qwen3.5:9b", "messages": messages, "stream": False, "think": False,
                       "options": {"temperature": temperature, "seed": seed}}).encode("utf-8")
    req = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.loads(r.read().decode("utf-8"))
    return data["message"]["content"], data["prompt_eval_count"], data["eval_count"]


messages = [
    {"role": "system", "content": "You are a teacher of fables. Answer in one short sentence."},
    {"role": "user", "content": "What is the moral of the fable about the tortoise and the hare?"},
]
answer, prompt_tokens, answer_tokens = chat(messages)
print(answer)
print(prompt_tokens, "prompt tokens,", answer_tokens, "answer tokens")

messages = [
    {"role": "system", "content": "Answer only from the text below. If the text does not say, answer: I do not know.\n\n"
     "TEXT: A crow was dying of thirst. She found a jug with a little water at the bottom. She dropped small stones "
     "into the jug until the water was high enough, and she drank."},
    {"role": "user", "content": "How did the crow get the water? And what colour was the jug?"},
]
print(chat(messages)[0])
```

Так ответила модель у нас (03.12.2026, видеокарта с 4 ГБ памяти, несколько токенов в секунду):

```text
Slow and steady wins the race.
47 prompt tokens, 8 answer tokens
The crow got the water by dropping small stones into the jug until the water was high enough. I do not know what colour the jug was.
```

Обратите внимание на 47 токенов промпта: две короткие строки превратились в несколько десятков токенов — шаблон чата со служебными токенами тоже их занимает. Во втором вопросе модель честно ответила «не знаю» про цвет кувшина, потому что промпт прямо разрешил так отвечать и дал текст, на который опираться. Без этого модели часто **выдумывают** правдоподобный ответ (урок AI 16.4).

```quiz
? Почему чат-модель «помнит» прошлые реплики разговора?
+ вся переписка каждый раз подаётся ей на вход заново
- она дообучается после каждого сообщения
- у неё есть отдельная база данных разговоров

? Что такое обучение в контексте (few-shot)?
+ модель подхватывает узор из примеров прямо в промпте, без изменения весов
- дообучение модели на нескольких примерах
- обучение на всех текстах интернета

? Зачем разбирать и проверять JSON, который вернула модель?
+ модель может добавить лишний текст, ошибиться в поле или формате
- JSON модели всегда приходит в кодировке, которую Python не читает
- без разбора ответ нельзя напечатать

? Что меняется на этапе дообучения на инструкциях?
+ только данные: примеры «запрос → хороший ответ»; архитектура та же
- архитектура: добавляются новые слои внимания
- словарь токенов
```

## Практика

````task
id: ai-ex-16-template
title: Шаблон чата
---
Напишите `render(messages)` — строку в формате ChatML, как в уроке, с окончанием `<|im_start|>assistant\n`. Проверки: роли только `system`, `user`, `assistant`; `system` может быть только первым сообщением; последнее сообщение — от `user`. При нарушении — `ValueError` с текстом `bad role: <роль>`, `system must be first` или `last message must be from user`. Также напишите `count_turns(text)` — сколько реплик в строке (по числу `<|im_end|>`).
---starter
def render(messages):
    pass


def count_turns(text):
    pass


dialog = [
    {"role": "system", "content": "Be brief."},
    {"role": "user", "content": "Who won the race?"},
    {"role": "assistant", "content": "The tortoise."},
    {"role": "user", "content": "Why?"},
]
text = render(dialog)
print(text)
print(count_turns(text))
for bad in ([{"role": "robot", "content": "hi"}],
            [{"role": "user", "content": "a"}, {"role": "system", "content": "b"}, {"role": "user", "content": "c"}],
            [{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}]):
    try:
        render(bad)
    except ValueError as e:
        print("ValueError:", e)
---solution
def render(messages):
    for i, m in enumerate(messages):
        if m["role"] not in ("system", "user", "assistant"):
            raise ValueError(f"bad role: {m['role']}")
        if m["role"] == "system" and i != 0:
            raise ValueError("system must be first")
    if not messages or messages[-1]["role"] != "user":
        raise ValueError("last message must be from user")
    text = "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in messages)
    return text + "<|im_start|>assistant\n"


def count_turns(text):
    return text.count("<|im_end|>")


dialog = [
    {"role": "system", "content": "Be brief."},
    {"role": "user", "content": "Who won the race?"},
    {"role": "assistant", "content": "The tortoise."},
    {"role": "user", "content": "Why?"},
]
text = render(dialog)
print(text)
print(count_turns(text))
for bad in ([{"role": "robot", "content": "hi"}],
            [{"role": "user", "content": "a"}, {"role": "system", "content": "b"}, {"role": "user", "content": "c"}],
            [{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}]):
    try:
        render(bad)
    except ValueError as e:
        print("ValueError:", e)
---tests
stdout:
<|im_start|>system
Be brief.<|im_end|>
<|im_start|>user
Who won the race?<|im_end|>
<|im_start|>assistant
The tortoise.<|im_end|>
<|im_start|>user
Why?<|im_end|>
<|im_start|>assistant

4
ValueError: bad role: robot
ValueError: system must be first
ValueError: last message must be from user
---hint
Сначала проверьте все роли и место `system`, потом последнее сообщение. Каждая реплика — `<|im_start|>роль\nтекст<|im_end|>\n`.
````

````task
id: ai-ex-16-parse
title: Разбор ответа модели
---
Модель просили вернуть JSON вида `{"answer": число, "unit": "km" или "m"}`. Напишите `parse(text)`: найти первый блок `{...}`, разобрать `json.loads`, проверить, что ключи ровно `answer` и `unit`, `answer` — число (`int` или `float`, но не `bool`), `unit` из списка. Вернуть расстояние **в метрах** (`float`) или `None`, если ответ не подошёл.
---starter
import json
import re


def parse(text):
    pass


answers = [
    '{"answer": 12.5, "unit": "km"}',
    'The distance is:\n{"answer": 300, "unit": "m"}\nHope it helps!',
    '{"answer": "12", "unit": "km"}',
    '{"answer": true, "unit": "m"}',
    '{"answer": 5, "unit": "miles"}',
    '{"answer": 5, "unit": "m", "note": "approx"}',
    'no json here',
    '{"answer": 5, unit: "m"}',
]
for a in answers:
    print(parse(a))
---solution
import json
import re


def parse(text):
    m = re.search(r"\{.*?\}", text, re.DOTALL)
    if not m:
        return None
    try:
        data = json.loads(m.group())
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict) or set(data) != {"answer", "unit"}:
        return None
    value, unit = data["answer"], data["unit"]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if unit == "km":
        return float(value) * 1000
    if unit == "m":
        return float(value)
    return None


answers = [
    '{"answer": 12.5, "unit": "km"}',
    'The distance is:\n{"answer": 300, "unit": "m"}\nHope it helps!',
    '{"answer": "12", "unit": "km"}',
    '{"answer": true, "unit": "m"}',
    '{"answer": 5, "unit": "miles"}',
    '{"answer": 5, "unit": "m", "note": "approx"}',
    'no json here',
    '{"answer": 5, unit: "m"}',
]
for a in answers:
    print(parse(a))
---tests
stdout:
12500.0
300.0
None
None
None
None
None
None
---hint
`bool` в Python — подкласс `int`, поэтому `isinstance(True, int)` — `True`: проверку на `bool` делайте первой. Ключ без кавычек — не JSON, `json.loads` вызовет `JSONDecodeError`.
````
