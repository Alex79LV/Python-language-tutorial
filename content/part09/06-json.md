---
id: json-files
title: JSON
summary: JSON — текстовый формат вложенных данных; соответствие типов JSON и Python; dumps и loads; dump и load для файлов; indent, ensure_ascii=False, sort_keys; что меняется при круговом пути — кортежи и ключи-числа; JSONDecodeError; настройки программы в JSON.
---

## Формат

**JSON** (*JavaScript Object Notation*) — текстовый формат для вложенных данных: словарей, списков, чисел, строк. На нём общаются веб-сервисы, в нём хранят настройки программ. Выглядит почти как запись словарей и списков в Python:

```file config.json
{
  "app": "notes",
  "version": 3,
  "debug": false,
  "window": {"width": 800, "height": 600},
  "recent": ["todo.txt", "ideas.md"],
  "theme": null
}
```

| JSON | Python |
|---|---|
| объект `{...}` | `dict` |
| массив `[...]` | `list` |
| строка `"..."` (только двойные кавычки) | `str` |
| число `42`, `3.5` | `int`, `float` |
| `true`, `false` | `True`, `False` |
| `null` | `None` |

## Чтение

`json.load(f)` читает JSON из файла и возвращает данные Python; `json.loads(строка)` — из строки:

```python
import json

with open("config.json", encoding="utf-8") as f:
    config = json.load(f)
print(type(config).__name__, config["app"], config["version"])
print(config["window"]["width"], config["recent"][0])
print(config["debug"], config["theme"])

data = json.loads('{"ids": [1, 2, 3], "ok": true}')
print(data, sum(data["ids"]))
```

## Запись

`json.dumps(данные)` превращает данные в строку JSON, `json.dump(данные, f)` — записывает в файл. Параметры оформления:

- `indent=2` — с отступами, удобно читать человеку;
- `ensure_ascii=False` — русские буквы как есть, а не `а`-коды;
- `sort_keys=True` — ключи по алфавиту.

```python
import json

note = {"title": "Покупки", "items": ["молоко", "хлеб"], "done": False, "priority": 2}
print(json.dumps(note))
print(json.dumps(note, ensure_ascii=False))
print(json.dumps(note, ensure_ascii=False, indent=2, sort_keys=True))

with open("note.json", "w", encoding="utf-8") as f:
    json.dump(note, f, ensure_ascii=False, indent=2)
with open("note.json", encoding="utf-8") as f:
    print(json.load(f) == note)
```

## Что теряется по дороге

JSON проще Python, поэтому при «круговом пути» (записать и прочитать) некоторые типы меняются:

```python
import json

original = {1: "one", "pair": (3, 4), "tags": ["a", "b"]}
restored = json.loads(json.dumps(original))
print(restored)
print(restored == original)
print(type(restored["pair"]).__name__, list(restored))
```

- кортеж становится **списком** — в JSON есть только массивы;
- ключ-число становится **строкой** — в JSON ключи только строки.

Множества, даты, `Decimal` и свои классы JSON вообще не знает — `dumps` вызовет `TypeError`. Их превращают в простые типы сами (дату — в ISO-строку, урок 8.5):

```python error
import json

json.dumps({"tags": {"python", "json"}})
```

## Неверный JSON

Строка, которая не является правильным JSON, вызывает `json.JSONDecodeError` (наследник `ValueError`) — с номером строки и столбца:

```python
import json

for text in ['{"a": 1}', "{'a': 1}", '{"a": 1,}', "[1, 2"]:
    try:
        print(json.loads(text))
    except json.JSONDecodeError as e:
        print("bad JSON:", e.msg, "at column", e.colno)
```

Частые ошибки в JSON, написанном руками: одинарные кавычки, запятая после последнего элемента, `True` вместо `true`, комментарии (в JSON их нет).

## Настройки программы

Типичный приём: значения по умолчанию в программе, а пользовательские — в файле; при загрузке файл перекрывает умолчания (как `ChainMap`, урок 8.3):

```python
import json
from pathlib import Path

DEFAULTS = {"theme": "light", "font_size": 12, "autosave": True}
path = Path("settings.json")
path.write_text('{"theme": "dark", "font_size": 14}', encoding="utf-8")

try:
    user = json.loads(path.read_text(encoding="utf-8"))
except (FileNotFoundError, json.JSONDecodeError):
    user = {}
settings = {**DEFAULTS, **user}
print(settings)
```

`{**a, **b}` склеивает два словаря; при совпадении ключей побеждает правый.

```quiz
? Во что превратится JSON `null` в Python?
+ None
- "null"
- 0

? Что станет с кортежем `(1, 2)` после `json.loads(json.dumps(...))`?
+ список [1, 2]
- кортеж (1, 2)
- ошибка

? Зачем `ensure_ascii=False`?
+ чтобы не-латинские буквы записывались как есть, а не кодами \uXXXX
- чтобы JSON стал короче
- чтобы проверить ASCII

? Правильный ли это JSON: `{'a': 1}`?
+ нет: строки в JSON — только в двойных кавычках
- да
```

## Практика

````task
id: py9-todo-json
title: Список дел в JSON
---
Программа ведёт список дел в файле `todo.json` (список словарей `{"id": номер, "text": текст, "done": логическое}`). Выполните команды из списка `commands`: `add текст` — добавить дело с номером на 1 больше наибольшего (первый — 1), `done номер` — отметить, `del номер` — удалить. После **каждой** команды сохраняйте файл и загружайте его заново перед следующей (как будто программа запускается снова). В конце напечатайте дела: `[x] 2. текст` или `[ ] 3. текст`, и содержимое файла.
---starter
import json
from pathlib import Path

path = Path("todo.json")
commands = ["add buy milk", "add call Ann", "add fix bike", "done 2", "del 1", "add read book"]
---solution
import json
from pathlib import Path

path = Path("todo.json")
commands = ["add buy milk", "add call Ann", "add fix bike", "done 2", "del 1", "add read book"]


def load():
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []


def save(todos):
    path.write_text(json.dumps(todos, ensure_ascii=False), encoding="utf-8")


for command in commands:
    todos = load()
    action, arg = command.split(maxsplit=1)
    if action == "add":
        new_id = max((t["id"] for t in todos), default=0) + 1
        todos.append({"id": new_id, "text": arg, "done": False})
    elif action == "done":
        for t in todos:
            if t["id"] == int(arg):
                t["done"] = True
    elif action == "del":
        todos = [t for t in todos if t["id"] != int(arg)]
    save(todos)

for t in load():
    mark = "x" if t["done"] else " "
    print(f"[{mark}] {t['id']}. {t['text']}")
print(path.read_text(encoding="utf-8"))
---tests
stdout:
[x] 2. call Ann
[ ] 3. fix bike
[ ] 4. read book
[{"id": 2, "text": "call Ann", "done": true}, {"id": 3, "text": "fix bike", "done": false}, {"id": 4, "text": "read book", "done": false}]
---rules
require /json\.(loads|load)\(/ Load the list from JSON.
require /json\.(dumps|dump)\(/ Save the list as JSON.
---hint
`max(..., default=0)` возвращает 0 для пустого списка. Номера не переиспользуются: после удаления дела 1 новое получит номер 4.
````

````task
id: py9-json-stats
title: Разбор ответа сервиса
---
В файле `weather.json` — ответ погодного сервиса. Напечатайте город, затем для каждого дня `дата: min..max °C, rain N mm` и в конце — самый тёплый день по максимальной температуре и сумму осадков. Если у дня нет поля `rain_mm`, осадки считаются нулём.
---file weather.json
{
  "city": "Riga",
  "units": "metric",
  "days": [
    {"date": "2026-12-03", "t_min": -4, "t_max": 1, "rain_mm": 0.4},
    {"date": "2026-12-04", "t_min": -6, "t_max": -1},
    {"date": "2026-12-05", "t_min": -2, "t_max": 3, "rain_mm": 2.5},
    {"date": "2026-12-06", "t_min": 0, "t_max": 2, "rain_mm": 1.1}
  ]
}
---starter
import json

with open("weather.json", encoding="utf-8") as f:
    data = json.load(f)
---solution
import json

with open("weather.json", encoding="utf-8") as f:
    data = json.load(f)
print(data["city"])
total_rain = 0
for day in data["days"]:
    rain = day.get("rain_mm", 0)
    total_rain += rain
    print(f"{day['date']}: {day['t_min']}..{day['t_max']} °C, rain {rain} mm")
warmest = max(data["days"], key=lambda d: d["t_max"])
print("warmest:", warmest["date"])
print(f"total rain: {total_rain:.1f} mm")
---tests
stdout:
Riga
2026-12-03: -4..1 °C, rain 0.4 mm
2026-12-04: -6..-1 °C, rain 0 mm
2026-12-05: -2..3 °C, rain 2.5 mm
2026-12-06: 0..2 °C, rain 1.1 mm
warmest: 2026-12-05
total rain: 4.0 mm
---hint
`day.get("rain_mm", 0)` (урок 5.4) возвращает 0, если поля нет.
````
