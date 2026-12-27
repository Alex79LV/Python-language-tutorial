---
id: capstone
title: Итоговый проект
summary: Учёт расходов от начала до конца — разбор строк регулярным выражением, запись-dataclass, проверка и свои исключения, сводки через Counter и defaultdict, сохранение в JSON, отчёт f-строками, проверка функций assert-ами; как разложить программу по модулям; что изучать дальше.
---

## Задача

Соберём программу, в которой работает почти всё из курса: **учёт расходов**. На входе — строки вида `2026-12-03 food 12.50 lunch with Ann`; программа разбирает их, проверяет, считает сводки по категориям и месяцам, сохраняет данные в JSON и печатает отчёт. Каждая часть — небольшая функция или класс со своей задачей (урок 6.7).

## Данные

Запись — `dataclass` (урок 10.5) с неизменяемыми полями. Деньги храним в `Decimal` (урок 8.6), дату — в `date` (урок 8.5):

```python
from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Expense:
    day: date
    category: str
    amount: Decimal
    note: str = ""


e = Expense(date(2026, 12, 3), "food", Decimal("12.50"), "lunch")
print(e)
print(e.day.strftime("%b %d"), e.amount * 2)
```

## Разбор строк

Строку разбирает регулярное выражение с именованными группами (урок 12.5). Неверная строка — своё исключение с номером строки (уроки 7.4, 7.3):

```python
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Expense:
    day: date
    category: str
    amount: Decimal
    note: str = ""


class ParseError(ValueError):
    pass


LINE = re.compile(r"(?P<day>\d{4}-\d{2}-\d{2})\s+(?P<category>[a-z]+)\s+(?P<amount>\d+(?:\.\d{1,2})?)\s*(?P<note>.*)")


def parse_line(line: str, number: int) -> Expense:
    m = LINE.fullmatch(line.strip())
    if not m:
        raise ParseError(f"line {number}: cannot parse {line.strip()!r}")
    try:
        day = date.fromisoformat(m["day"])
    except ValueError as e:
        raise ParseError(f"line {number}: bad date {m['day']}") from e
    return Expense(day, m["category"], Decimal(m["amount"]), m["note"])


assert parse_line("2026-12-03 food 12.50 lunch", 1).amount == Decimal("12.50")
assert parse_line("2026-12-03 rent 700", 2).note == ""
for bad in ["2026-12-03 food", "2026-02-30 food 5", "yesterday food 5"]:
    try:
        parse_line(bad, 3)
    except ParseError as e:
        print(e)
```

`assert` сразу проверяют обычные случаи (урок 6.7), а неверные строки дают понятные сообщения.

## Сводки и отчёт

Сводки — словари `defaultdict` (урок 8.3), отчёт — f-строки с шириной (урок 4.6). Все функции — чистые: принимают список расходов и возвращают результат.

```python
import json
import re
from collections import defaultdict
from dataclasses import dataclass, asdict
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Expense:
    day: date
    category: str
    amount: Decimal
    note: str = ""


class ParseError(ValueError):
    pass


LINE = re.compile(r"(?P<day>\d{4}-\d{2}-\d{2})\s+(?P<category>[a-z]+)\s+(?P<amount>\d+(?:\.\d{1,2})?)\s*(?P<note>.*)")


def parse_line(line, number):
    m = LINE.fullmatch(line.strip())
    if not m:
        raise ParseError(f"line {number}: cannot parse {line.strip()!r}")
    return Expense(date.fromisoformat(m["day"]), m["category"], Decimal(m["amount"]), m["note"])


def load(lines):
    expenses, errors = [], []
    for number, line in enumerate(lines, 1):
        if not line.strip() or line.startswith("#"):
            continue
        try:
            expenses.append(parse_line(line, number))
        except (ParseError, ValueError) as e:
            errors.append(str(e))
    return expenses, errors


def by_category(expenses):
    totals = defaultdict(Decimal)
    for e in expenses:
        totals[e.category] += e.amount
    return dict(sorted(totals.items(), key=lambda kv: (-kv[1], kv[0])))


def by_month(expenses):
    totals = defaultdict(Decimal)
    for e in expenses:
        totals[e.day.strftime("%Y-%m")] += e.amount
    return dict(sorted(totals.items()))


def report(expenses):
    total = sum((e.amount for e in expenses), Decimal("0"))
    lines = [f"{'category':10}{'amount':>10}{'share':>8}"]
    for cat, amount in by_category(expenses).items():
        lines.append(f"{cat:10}{amount:>10.2f}{amount / total:>8.1%}")
    lines.append(f"{'total':10}{total:>10.2f}")
    return "\n".join(lines)


def to_json(expenses):
    rows = [{**asdict(e), "day": e.day.isoformat(), "amount": str(e.amount)} for e in expenses]
    return json.dumps(rows, ensure_ascii=False)


raw = """# December
2026-11-28 food 23.40 groceries
2026-12-01 rent 700
2026-12-03 food 12.50 lunch with Ann
2026-12-03 transport 2.00 bus
broken line
2026-12-05 fun 15.90 cinema
2026-12-06 food 31.15 groceries"""

expenses, errors = load(raw.splitlines())
print(report(expenses))
print(by_month(expenses))
print("errors:", errors)
data = to_json(expenses)
print(len(json.loads(data)), "records saved,", len(data), "chars of JSON")
```

`sum(..., Decimal("0"))` начинает сумму с `Decimal`, а не с целого 0. Формат `:>8.1%` печатает долю в процентах с одним знаком.

## Как разложить по файлам

В настоящем проекте такую программу делят на модули (урок 8.1):

```text
expenses/
  model.py      — Expense, ParseError
  parsing.py    — LINE, parse_line, load
  reports.py    — by_category, by_month, report
  storage.py    — to_json, from_json, save/load файла (pathlib, json)
  main.py       — чтение аргументов и файлов, печать: if __name__ == "__main__"
  test_parsing.py, test_reports.py — тесты unittest (урок 12.3)
```

Каждый модуль импортирует только то, что ему нужно; функции разбора и отчёта не знают про файлы и печать — поэтому их легко тестировать.

## Что дальше

Курс прошёл путь от `print("Hello")` до классов, генераторов, декораторов и тестов. Куда двигаться дальше:

- **[часть 13](#/l/struct-bytes)** — приборы и данные: байты, обмен по порту и сети, журнал в базе, потоки, утилиты командной строки;
- **раздел «Алгоритмы и структуры данных»** этого учебника — стеки, деревья, графы, динамическое программирование;
- **ветка AI** — NumPy, обработка изображений, машинное обучение и нейросети;
- **сторонние пакеты**: `requests` (веб), `pandas` (таблицы), `matplotlib` (графики), `pytest` (тесты удобнее `unittest`), `mypy` (проверка типов);
- **свой проект**: автоматизируйте что-то из своей жизни — это лучший способ закрепить знания.

```quiz
? Почему деньги в проекте хранятся в Decimal?
+ float неточно хранит десятичные дроби, и копейки «теряются»
- Decimal быстрее
- JSON не умеет float

? Зачем отдельное исключение ParseError?
+ вызывающий может перехватить именно ошибки разбора и сообщить, в какой строке
- без него программа не запустится
- чтобы ошибки не печатались

? Почему функции отчёта сделаны чистыми?
+ их легко тестировать: одинаковые данные — одинаковый результат, ничего не печатается и не меняется
- так короче
- иначе нельзя использовать defaultdict
```

## Практика

````task
id: py12-life
title: Игра «Жизнь»
---
Клеточный автомат Конвея: поле из клеток `#` (живая) и `.` (мёртвая); на каждом шаге живая клетка с 2 или 3 живыми соседями (из 8) выживает, мёртвая с ровно 3 соседями оживает, остальные — мертвы. Края поля не соединены. Напишите функцию `step(grid)`, которая принимает список строк и возвращает **новый** список строк, и выведите начальное поле и 4 следующих поколения через пустую строку. Начальное поле — «глайдер».
---starter
def step(grid):
    pass


grid = [
    ".#.....",
    "..#....",
    "###....",
    ".......",
    ".......",
]
---solution
def neighbours(grid, r, c):
    count = 0
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if (dr or dc) and 0 <= r + dr < len(grid) and 0 <= c + dc < len(grid[0]):
                count += grid[r + dr][c + dc] == "#"
    return count


def step(grid):
    new = []
    for r, row in enumerate(grid):
        cells = []
        for c, cell in enumerate(row):
            n = neighbours(grid, r, c)
            alive = n == 3 or (cell == "#" and n == 2)
            cells.append("#" if alive else ".")
        new.append("".join(cells))
    return new


grid = [
    ".#.....",
    "..#....",
    "###....",
    ".......",
    ".......",
]
for generation in range(5):
    if generation:
        print()
        grid = step(grid)
    print("\n".join(grid))
---tests
stdout:
.#.....
..#....
###....
.......
.......

.......
#.#....
.##....
.#.....
.......

.......
..#....
#.#....
.##....
.......

.......
.#.....
..##...
.##....
.......

.......
..#....
...#...
.###...
.......
---hint
Сначала напишите функцию подсчёта соседей с проверкой границ, потом `step`, который строит новое поле, не меняя старое: все клетки нового поколения считаются по старому полю.
````

````task
id: py12-expenses
title: Лимиты расходов
---
Используя части проекта из урока, напишите функцию `over_budget(expenses, limits)`: для каждой категории, где сумма расходов превысила лимит из словаря `limits`, верните строку `category: spent X of Y (+Z)`; категории — по алфавиту; категории без лимита не проверяются. Даны строки расходов и лимиты; напечатайте результат или `all within budget`.
---starter
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Expense:
    day: date
    category: str
    amount: Decimal
    note: str = ""


LINE = re.compile(r"(?P<day>\d{4}-\d{2}-\d{2})\s+(?P<category>[a-z]+)\s+(?P<amount>\d+(?:\.\d{1,2})?)\s*(?P<note>.*)")


def parse(text):
    result = []
    for line in text.splitlines():
        m = LINE.fullmatch(line.strip())
        if m:
            result.append(Expense(date.fromisoformat(m["day"]), m["category"], Decimal(m["amount"]), m["note"]))
    return result


def over_budget(expenses, limits):
    pass


raw = """2026-12-01 food 120.40
2026-12-02 fun 45.00 concert
2026-12-03 food 99.90
2026-12-05 transport 30
2026-12-06 fun 20.50"""
limits = {"food": Decimal("200"), "fun": Decimal("50"), "transport": Decimal("40")}
for line in over_budget(parse(raw), limits) or ["all within budget"]:
    print(line)
print(over_budget(parse(raw), {"food": Decimal("500")}) or "all within budget")
---solution
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Expense:
    day: date
    category: str
    amount: Decimal
    note: str = ""


LINE = re.compile(r"(?P<day>\d{4}-\d{2}-\d{2})\s+(?P<category>[a-z]+)\s+(?P<amount>\d+(?:\.\d{1,2})?)\s*(?P<note>.*)")


def parse(text):
    result = []
    for line in text.splitlines():
        m = LINE.fullmatch(line.strip())
        if m:
            result.append(Expense(date.fromisoformat(m["day"]), m["category"], Decimal(m["amount"]), m["note"]))
    return result


def over_budget(expenses, limits):
    spent = defaultdict(Decimal)
    for e in expenses:
        spent[e.category] += e.amount
    return [f"{cat}: spent {spent[cat]} of {limits[cat]} (+{spent[cat] - limits[cat]})"
            for cat in sorted(spent) if cat in limits and spent[cat] > limits[cat]]


raw = """2026-12-01 food 120.40
2026-12-02 fun 45.00 concert
2026-12-03 food 99.90
2026-12-05 transport 30
2026-12-06 fun 20.50"""
limits = {"food": Decimal("200"), "fun": Decimal("50"), "transport": Decimal("40")}
for line in over_budget(parse(raw), limits) or ["all within budget"]:
    print(line)
print(over_budget(parse(raw), {"food": Decimal("500")}) or "all within budget")
---tests
stdout:
food: spent 220.30 of 200 (+20.30)
fun: spent 65.50 of 50 (+15.50)
all within budget
---rules
require /defaultdict/ Sum the categories with defaultdict.
---hint
Сначала суммы по категориям (как `by_category` в уроке), потом — включение по отсортированным категориям с условием «есть лимит и сумма больше».
````
