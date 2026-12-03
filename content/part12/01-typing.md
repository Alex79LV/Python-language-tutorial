---
id: typing
title: Типы подробнее
summary: Зачем аннотации в больших программах; X | None, Literal, Callable, Any; псевдоним типа инструкцией type; обобщённые функции и классы с параметром типа [T]; TypedDict для словарей-записей; аннотации при запуске не проверяются — проверяют mypy и pyright; typing.get_type_hints.
---

## Зачем

В уроке 6.7 аннотации подсказывали типы параметров. В большой программе они становятся **документацией, которую проверяет машина**: редактор подсказывает методы, а проверяльщик типов (mypy, pyright) находит ошибки до запуска — `None`, который забыли проверить, строку вместо числа. Сам Python при запуске аннотации **не проверяет** (урок 6.7). В этом уроке — что ещё можно записать.

## Основные формы

```python
from typing import Literal, Callable, Any


def find_user(users: dict[int, str], uid: int) -> str | None:
    return users.get(uid)


def set_mode(mode: Literal["fast", "safe"]) -> str:
    return f"mode set to {mode}"


def apply(func: Callable[[int, int], int], a: int, b: int) -> int:
    return func(a, b)


def log(value: Any) -> None:
    print("log:", value)


print(find_user({1: "ann"}, 1), find_user({1: "ann"}, 2))
print(set_mode("fast"))
print(apply(max, 3, 7))
log([1, "x"])
```

| Запись | Значение |
|---|---|
| `str \| None` | строка или `None` (проверьте перед использованием!) |
| `Literal["fast", "safe"]` | только одно из этих значений |
| `Callable[[int, int], int]` | функция двух целых, возвращающая целое |
| `Any` | что угодно — проверка отключена |
| `-> None` | функция ничего не возвращает |

## Псевдонимы типов

Длинный тип, который встречается много раз, называют инструкцией `type` (Python 3.12):

```python
type Point = tuple[float, float]
type Polygon = list[Point]


def perimeter(poly: Polygon) -> float:
    total = 0.0
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        total += ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
    return total


square: Polygon = [(0, 0), (1, 0), (1, 1), (0, 1)]
print(perimeter(square))
print(Point.__value__)
```

## Обобщённые функции

Функция `first(items)` возвращает элемент того же типа, что лежит в списке. Чтобы выразить «того же типа», вводят **параметр типа** в квадратных скобках после имени (Python 3.12):

```python
def first[T](items: list[T]) -> T:
    return items[0]


def pair_up[K, V](keys: list[K], values: list[V]) -> dict[K, V]:
    return dict(zip(keys, values))


print(first([3, 1, 2]), first(["x", "y"]))
print(pair_up(["a", "b"], [1, 2]))
```

Проверяльщик выведет, что `first([3, 1, 2])` — `int`, а `first(["x"])` — `str`. Так же объявляют обобщённые классы:

```python
class Box[T]:
    def __init__(self, item: T) -> None:
        self.item = item

    def get(self) -> T:
        return self.item


ints = Box(42)
words = Box("hello")
print(ints.get() + 1, words.get().upper())
```

## TypedDict

Словарь-запись (например, из JSON, урок 9.6) с известными ключами описывают `TypedDict`: каждому ключу — свой тип. Во время работы это обычный `dict`:

```python
from typing import TypedDict, NotRequired


class Movie(TypedDict):
    title: str
    year: int
    rating: NotRequired[float]


m: Movie = {"title": "Arrival", "year": 2016}
print(m, type(m).__name__)
print(m.get("rating", "no rating"))
```

`NotRequired` помечает необязательный ключ.

## Проверка — снаружи

Аннотации хранятся в функции, и программа может их прочитать — `typing.get_type_hints` вычисляет их в объекты типов (так работают `dataclass` и декоратор проверки из урока 11.3):

```python
from typing import get_type_hints


def scale(values: list[float], k: float = 1.0) -> list[float]:
    return [v * k for v in values]


print(get_type_hints(scale))
print(scale(["ab", "c"], 2))
```

Вызов со строками сработал: `"ab" * 2` — допустимая операция, и Python не возражает. Проверяльщик типов отметил бы этот вызов как ошибку, не запуская программу — для этого его и используют в больших проектах (командой вроде `mypy program.py`).

```quiz
? Что означает аннотация `-> int | None`?
+ функция возвращает целое или None
- функция возвращает int и None одновременно
- ошибка записи

? Проверяет ли Python аннотации при запуске?
+ нет, их проверяют отдельные инструменты (mypy, pyright)
- да, всегда
- только у классов

? Зачем параметр типа в `def first[T](items: list[T]) -> T`?
+ показать, что результат того же типа, что элементы списка
- чтобы функция работала быстрее
- чтобы запретить списки разных типов при запуске

? Что такое `TypedDict` во время работы программы?
+ обычный dict
- новый неизменяемый тип
- класс с атрибутами
```

## Практика

````task
id: py12-annotate
title: Расставить аннотации
---
Функции программы работают, но без аннотаций. Добавьте аннотации ко **всем** параметрам и результатам: `parse_scores` возвращает словарь «имя → список целых», `best` — пару «имя, среднее» или `None` для пустого словаря, `report` — ничего. Используйте псевдоним `type Scores = dict[str, list[int]]`. Программа печатает также `get_type_hints(best)`.
---starter
from typing import get_type_hints


def parse_scores(lines):
    result = {}
    for line in lines:
        name, *marks = line.split()
        result[name] = [int(m) for m in marks]
    return result


def best(scores):
    if not scores:
        return None
    name = max(scores, key=lambda n: sum(scores[n]) / len(scores[n]))
    return name, sum(scores[name]) / len(scores[name])


def report(scores):
    for name, marks in scores.items():
        print(f"{name}: {marks}")


s = parse_scores(["ann 9 8 10", "ben 7 7"])
report(s)
print(best(s), best({}))
print(get_type_hints(best))
---solution
from typing import get_type_hints

type Scores = dict[str, list[int]]


def parse_scores(lines: list[str]) -> Scores:
    result: Scores = {}
    for line in lines:
        name, *marks = line.split()
        result[name] = [int(m) for m in marks]
    return result


def best(scores: Scores) -> tuple[str, float] | None:
    if not scores:
        return None
    name = max(scores, key=lambda n: sum(scores[n]) / len(scores[n]))
    return name, sum(scores[name]) / len(scores[name])


def report(scores: Scores) -> None:
    for name, marks in scores.items():
        print(f"{name}: {marks}")


s = parse_scores(["ann 9 8 10", "ben 7 7"])
report(s)
print(best(s), best({}))
print(get_type_hints(best))
---tests
stdout:
ann: [9, 8, 10]
ben: [7, 7]
('ann', 9.0) None
{'scores': Scores, 'return': tuple[str, float] | None}
---rules
require /def parse_scores\(lines:/ Annotate the parameters of parse_scores.
require /def best\(scores: \w+\) ->/ Annotate best.
require /def report\(scores: \w+\) -> None/ Annotate report.
require /type Scores =/ Declare the type alias with the type statement.
---hint
Результат `best` — `tuple[str, float] | None`. Псевдоним объявляется до функций: `type Scores = dict[str, list[int]]`.
````
