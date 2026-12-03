---
id: functools
title: Модуль functools
summary: partial — функция с заранее заданными аргументами; reduce — свёртка последовательности; cache и lru_cache(maxsize) — запоминание результатов и cache_info; cached_property — вычислить атрибут один раз; cmp_to_key — сортировка функцией сравнения; singledispatch — разное поведение по типу аргумента.
---

## partial

`partial(func, аргументы)` создаёт новую функцию, у которой часть аргументов уже задана. Удобно, когда функцию нужно передать туда, где её вызовут с меньшим числом аргументов — в `map`, `key=`, обработчик:

```python
from functools import partial

to_int_base2 = partial(int, base=2)
print(to_int_base2("1011"), to_int_base2("11111111"))

print_csv = partial(print, sep=",")
print_csv("a", "b", "c")


def power(base, exponent):
    return base ** exponent


square = partial(power, exponent=2)
cube = partial(power, exponent=3)
print(list(map(square, [1, 2, 3])), cube(4))
```

## reduce

`reduce(func, последовательность, начальное)` **сворачивает** последовательность в одно значение: применяет `func` к накопленному результату и следующему элементу, слева направо. `sum` и `max` — частные случаи свёртки:

```python
from functools import reduce
import operator

nums = [3, 1, 4, 1, 5]
print(reduce(operator.add, nums))
print(reduce(operator.mul, nums, 1))
print(reduce(lambda acc, x: acc * 10 + x, [2, 0, 2, 6]))
words = ["one", "three", "seven", "two"]
print(reduce(lambda a, b: a if len(a) >= len(b) else b, words))
```

Для сумм, произведений, минимумов есть готовые `sum`, `math.prod`, `min`, `max` — они понятнее. `reduce` нужен для своих свёрток; если он плохо читается, лучше написать обычный цикл.

## cache и lru_cache

`@cache` (урок 11.3) запоминает **все** результаты функции по аргументам. `@lru_cache(maxsize=N)` хранит не больше `N` последних — старые, к которым давно не обращались, вытесняются (*least recently used*). Это ограничивает память:

```python
from functools import lru_cache


@lru_cache(maxsize=3)
def slow_square(n):
    print("  computing", n)
    return n * n


for n in [2, 3, 2, 4, 5, 3]:
    print(n, "->", slow_square(n))
print(slow_square.cache_info())
```

Второй вызов `2` взят из кэша. Когда пришло `5`, в кэше уже было три значения, и вытеснено то, к которому дольше всего не обращались, — `3` (к `2` обращались позже). Поэтому последний вызов `3` вычисляется заново. Аргументы кэшируемой функции должны быть хешируемыми (урок A 3.4): список передать нельзя, кортеж — можно.

## cached_property

`@cached_property` — как `@property` (урок 10.4), но значение вычисляется **один раз** при первом обращении и потом хранится в объекте. Для дорогих вычислений над неизменными данными:

```python
from functools import cached_property


class Dataset:
    def __init__(self, values):
        self.values = values

    @cached_property
    def stats(self):
        print("  computing stats...")
        n = len(self.values)
        mean = sum(self.values) / n
        return {"n": n, "mean": mean, "max": max(self.values)}


d = Dataset([4, 8, 15, 16, 23, 42])
print(d.stats["mean"])
print(d.stats["max"])
```

Если данные объекта меняются, закэшированное значение устаревает — `cached_property` подходит только для неизменных данных.

## cmp_to_key

Иногда порядок проще описать **сравнением двух** элементов («кто должен идти раньше»), чем ключом. `cmp_to_key` превращает функцию сравнения (возвращает отрицательное, ноль или положительное) в ключ для `sorted`. Пример: составить наибольшее число из чисел — `9`, `34` или `3` стоят в порядке, при котором склейка больше:

```python
from functools import cmp_to_key


def compare(a, b):
    ab, ba = a + b, b + a
    return -1 if ab > ba else (1 if ab < ba else 0)


numbers = ["3", "30", "34", "5", "9"]
print("".join(sorted(numbers, key=cmp_to_key(compare))))
```

## singledispatch

`@singledispatch` делает функцию, поведение которой зависит от **типа первого аргумента**: для каждого типа регистрируется своя реализация. Это замена цепочке `if isinstance(...)`:

```python
from functools import singledispatch


@singledispatch
def describe(value):
    return f"something: {value!r}"


@describe.register
def _(value: int):
    return f"integer with {len(str(abs(value)))} digits"


@describe.register
def _(value: list):
    return f"list of {len(value)} items: " + ", ".join(describe(v) for v in value)


@describe.register
def _(value: str):
    return f"text of length {len(value)}"


print(describe(12345))
print(describe("hello"))
print(describe([1, "ab", 3.5]))
```

Тип для реализации берётся из аннотации параметра (урок 6.7); `_` — имя-заглушка: сама функция не нужна под отдельным именем.

```quiz
? Что вернёт `partial(int, base=16)("ff")`?
= 255

? Чему равно `reduce(lambda a, b: a + b, [1, 2, 3], 10)`?
= 16

? Чем `lru_cache(maxsize=100)` отличается от `cache`?
+ хранит не больше 100 последних результатов, старые вытесняются
- работает только для 100 вызовов
- ничем

? Когда `cached_property` не подходит?
+ когда данные, от которых зависит значение, меняются
- когда значение — словарь
- в классах с __init__
```

## Практика

````task
id: py11-pipeline-compose
title: Композиция функций
---
Напишите функцию `compose(*funcs)`, которая возвращает функцию — последовательное применение `funcs` слева направо (`compose(f, g)(x) == g(f(x))`). Используйте `functools.reduce`. Без функций `compose()` возвращает функцию, которая возвращает аргумент без изменений.
---starter
from functools import reduce


def compose(*funcs):
    pass


clean = compose(str.strip, str.lower, lambda s: s.replace(" ", "_"))
print(clean("  Hello World  "))
inc_then_double = compose(lambda x: x + 1, lambda x: x * 2)
print(inc_then_double(5), compose()(42))
print(list(map(compose(abs, str, len), [-1234, 5, -60])))
---solution
from functools import reduce


def compose(*funcs):
    return lambda x: reduce(lambda acc, f: f(acc), funcs, x)


clean = compose(str.strip, str.lower, lambda s: s.replace(" ", "_"))
print(clean("  Hello World  "))
inc_then_double = compose(lambda x: x + 1, lambda x: x * 2)
print(inc_then_double(5), compose()(42))
print(list(map(compose(abs, str, len), [-1234, 5, -60])))
---tests
stdout:
hello_world
12 42
[4, 1, 2]
---rules
require /reduce\(/ Use functools.reduce.
---hint
Свёртка с начальным значением `x`: на каждом шаге `acc = f(acc)`. Если функций нет, `reduce` с начальным значением вернёт его же.
````

````task
id: py11-memo-paths
title: Пути в сетке
---
Сколько путей из левого верхнего угла сетки `rows × cols` в правый нижний, если ходить только вправо и вниз, а некоторые клетки заняты (`blocked` — множество пар `(r, c)`)? Напишите рекурсивную функцию `paths(r, c)` (число путей от `(0, 0)` до клетки `(r, c)`) с `@lru_cache(maxsize=None)` внутри функции `count_paths(rows, cols, blocked)`; она возвращает пару «число путей, сколько значений в кэше» (`cache_info().currsize`).
---starter
from functools import lru_cache


def count_paths(rows, cols, blocked):
    pass


print(count_paths(3, 3, set()))
print(count_paths(3, 3, {(1, 1)}))
print(count_paths(18, 18, {(5, 5), (10, 3)}))
---solution
from functools import lru_cache


def count_paths(rows, cols, blocked):
    @lru_cache(maxsize=None)
    def paths(r, c):
        if r < 0 or c < 0 or (r, c) in blocked:
            return 0
        if r == 0 and c == 0:
            return 1
        return paths(r - 1, c) + paths(r, c - 1)

    result = paths(rows - 1, cols - 1)
    return result, paths.cache_info().currsize


print(count_paths(3, 3, set()))
print(count_paths(3, 3, {(1, 1)}))
print(count_paths(18, 18, {(5, 5), (10, 3)}))
---tests
stdout:
(6, 13)
(2, 13)
(1618902828, 358)
---rules
require /lru_cache/ Memoize with functools.lru_cache.
---hint
Путь в клетку `(r, c)` приходит либо сверху, либо слева: `paths(r - 1, c) + paths(r, c - 1)`. Без кэша для сетки 18 × 18 вызовов были бы миллиарды.
````
