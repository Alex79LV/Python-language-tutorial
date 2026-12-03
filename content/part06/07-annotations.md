---
id: annotations
title: Аннотации типов и хорошие функции
summary: Аннотации параметров и результата; Python их не проверяет; list[int], dict[str, int], tuple, X | None; __annotations__; docstring с описанием аргументов; одна функция — одна задача; чистые функции; проверка функций assert-ами.
---

## Аннотации

После имени параметра через двоеточие можно указать ожидаемый тип, а после `->` — тип результата. Это **аннотации типов** — подсказки для читателя и для инструментов:

```python
def repeat(text: str, times: int = 2) -> str:
    return text * times


print(repeat("ab"))
print(repeat("-", 10))
```

Аннотации не меняют работу программы и **не проверяются** при запуске: Python не помешает передать не тот тип.

```python
def repeat(text: str, times: int = 2) -> str:
    return text * times


print(repeat(3, 4))
print(repeat.__annotations__)
```

`3 * 4 = 12` — функция «сработала» с числом, хотя аннотация обещала строку. Ловят такие ошибки отдельные программы-проверяльщики (mypy, pyright) и редакторы кода: они читают аннотации, не запуская программу. Подробнее — в части 12.

## Типы коллекций

Для коллекций в квадратных скобках указывают тип элементов:

| Аннотация | Значение |
|---|---|
| `list[int]` | список целых |
| `dict[str, float]` | словарь: ключи-строки, значения-дробные |
| `tuple[int, int]` | кортеж ровно из двух целых |
| `tuple[str, ...]` | кортеж строк любой длины |
| `set[str]` | множество строк |
| `int \| None` | целое или `None` |

```python
def word_lengths(words: list[str]) -> dict[str, int]:
    return {w: len(w) for w in words}


def find(items: list[str], target: str) -> int | None:
    for i, item in enumerate(items):
        if item == target:
            return i
    return None


print(word_lengths(["kiwi", "fig"]))
print(find(["a", "b"], "b"), find(["a", "b"], "z"))
```

`int | None` — частый случай: функция возвращает значение или `None`, если ответа нет. Аннотация честно предупреждает об этом вызывающего.

## Документация

Аннотации говорят **какого типа** данные, docstring (урок 6.1) — **что** функция делает. Для функции с несколькими параметрами в docstring описывают каждый:

```python
def clamp(value: float, low: float, high: float) -> float:
    """Return value limited to the range [low, high].

    value -- the number to limit
    low, high -- the bounds; low must not be greater than high
    """
    return max(low, min(value, high))


print(clamp(15, 0, 10), clamp(-3, 0, 10), clamp(5, 0, 10))
print(clamp.__doc__.splitlines()[0])
```

## Хорошая функция

- **Одна задача.** Название функции — глагол, который полностью описывает, что она делает. Если в описание просится «и», функцию стоит разделить.
- **Данные — через параметры, результат — через `return`.** Функция не читает `input()` и не печатает, если это не её задача (урок 6.1), и не меняет глобальные переменные (урок 6.4).
- **Чистая функция** — результат зависит только от аргументов, и функция ничего не меняет снаружи. Её легче всего проверять: одинаковые аргументы — одинаковый ответ.

## Проверка функций

Небольшую функцию удобно сразу проверить на нескольких входах, включая граничные. Инструкция `assert условие` ничего не делает, если условие истинно, и останавливает программу с `AssertionError`, если ложно:

```python
def is_leap(year: int) -> bool:
    """Return True if the year is a leap year in the Gregorian calendar."""
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


assert is_leap(2024)
assert not is_leap(2026)
assert not is_leap(1900)
assert is_leap(2000)
print("all checks passed")
```

Если проверка не прошла, сообщение сразу показывает, какая:

```python error="AssertionError"
def is_leap(year: int) -> bool:
    return year % 4 == 0             # forgot about centuries


assert is_leap(2024)
assert not is_leap(1900), "1900 is not a leap year"
```

`assert` с сообщением после запятой — короткий способ записать тест. Настоящие тесты с `unittest` и `doctest` — в части 12, отладка с `assert` — в части 7.

```quiz
? Что будет при вызове `def f(x: int) -> int: return x * 2` как `f("ab")`?
+ вернётся "abab": аннотации не проверяются при запуске
- TypeError
- None

? Как записать «список строк или None»?
+ list[str] | None
- list(str) or None
- [str] | None

? Что делает `assert x > 0`, если x равно 5?
+ ничего
- печатает True
- возвращает True

? Какая функция чистая?
+ `def area(w, h): return w * h`
- функция, которая печатает результат
- функция, которая добавляет элемент в глобальный список
```

## Практика

````task
id: py6-leap-days
title: Дни в месяце
---
Напишите две функции с аннотациями: `is_leap(year: int) -> bool` и `days_in_month(year: int, month: int) -> int | None` (для номера месяца вне 1–12 — `None`). Программа проверяет их `assert`-ами и печатает таблицу.
---starter
def is_leap(year: int) -> bool:
    pass


def days_in_month(year: int, month: int) -> int | None:
    pass


assert days_in_month(2024, 2) == 29
assert days_in_month(1900, 2) == 28
assert days_in_month(2026, 13) is None
for year in [2000, 2026]:
    print(year, [days_in_month(year, m) for m in range(1, 13)])
---solution
def is_leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def days_in_month(year: int, month: int) -> int | None:
    if month < 1 or month > 12:
        return None
    if month == 2:
        return 29 if is_leap(year) else 28
    if month in (4, 6, 9, 11):
        return 30
    return 31


assert days_in_month(2024, 2) == 29
assert days_in_month(1900, 2) == 28
assert days_in_month(2026, 13) is None
for year in [2000, 2026]:
    print(year, [days_in_month(year, m) for m in range(1, 13)])
---tests
stdout:
2000 [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
2026 [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
---rules
require /->/ Annotate the return types.
---hint
Год високосный, если делится на 4, но не на 100 — или делится на 400. В апреле, июне, сентябре и ноябре 30 дней.
````

````task
id: py6-split-function
title: Разделить на функции
---
Программа читает строку чисел и печатает их среднее, медиану и размах. Перепишите её через три функции с аннотациями — `mean(values: list[float]) -> float`, `median(values: list[float]) -> float`, `spread(values: list[float]) -> float` — и короткий основной код. `median` не должна менять переданный список.
---starter
line = input()
values = [float(s) for s in line.split()]
print(f"mean {sum(values) / len(values):.2f}")
s = sorted(values)
n = len(s)
if n % 2 == 1:
    m = s[n // 2]
else:
    m = (s[n // 2 - 1] + s[n // 2]) / 2
print(f"median {m:.2f}")
print(f"spread {max(values) - min(values):.2f}")
---solution
def mean(values: list[float]) -> float:
    return sum(values) / len(values)


def median(values: list[float]) -> float:
    s = sorted(values)
    n = len(s)
    if n % 2 == 1:
        return s[n // 2]
    return (s[n // 2 - 1] + s[n // 2]) / 2


def spread(values: list[float]) -> float:
    return max(values) - min(values)


values = [float(s) for s in input().split()]
print(f"mean {mean(values):.2f}")
print(f"median {median(values):.2f}")
print(f"spread {spread(values):.2f}")
---tests
stdin: 3 1 4 1 5 9
stdout:
mean 3.83
median 3.50
spread 8.00
===
stdin: 2.5
stdout:
mean 2.50
median 2.50
spread 0.00
===
stdin: 10 -10 0
stdout:
mean 0.00
median 0.00
spread 20.00
---rules
require /def mean/ Define mean().
require /def median/ Define median().
require /def spread/ Define spread().
---hint
`sorted` возвращает новый список — исходный не меняется (урок 5.7).
````
