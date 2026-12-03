---
id: lambda
title: Функции как значения и lambda
summary: Функцию можно сохранить в переменную, положить в список или словарь, передать в другую функцию; key= в sorted, min, max; lambda — короткая безымянная функция; map и filter против включений; словарь функций вместо цепочки if.
---

## Функция — тоже значение

Имя функции без скобок — сама функция, объект, как число или строка. Её можно присвоить другой переменной, положить в список, передать в другую функцию:

```python
def square(x):
    return x * x


f = square
print(f(7))
print(type(square))
operations = [abs, square, str]
for op in operations:
    print(op(-3))
```

Скобки означают **вызов**: `square` — функция, `square(3)` — результат её вызова, число 9.

## Функция как аргумент

Функция, которая принимает другую функцию, может применять её, сама не зная, что та делает:

```python
def apply_to_all(func, values):
    return [func(v) for v in values]


def cube(x):
    return x ** 3


print(apply_to_all(cube, [1, 2, 3]))
print(apply_to_all(len, ["a", "bb", "ccc"]))
print(apply_to_all(str.upper, ["x", "y"]))
```

Так работает `key=` в `sorted`, `min` и `max` (урок 5.7): мы передаём функцию, а `sorted` вызывает её для каждого элемента. Теперь ключ можно написать самим:

```python
def last_letter(word):
    return word[-1]


words = ["banana", "kiwi", "apple", "fig"]
print(sorted(words, key=last_letter))
print(max(words, key=last_letter))
```

## lambda

Для ключа часто нужна крошечная функция, которой жалко давать имя. Её пишут **на месте** выражением `lambda параметры: выражение`:

```python
words = ["banana", "kiwi", "apple", "fig"]
print(sorted(words, key=lambda w: w[-1]))
pairs = [("Ann", 81), ("Ben", 95), ("Cid", 67)]
print(sorted(pairs, key=lambda p: p[1], reverse=True))
print(min(pairs, key=lambda p: p[1]))
points = [(3, 4), (-1, 1), (0, 5)]
print(sorted(points, key=lambda p: p[0] ** 2 + p[1] ** 2))
```

`lambda w: w[-1]` — то же, что функция `last_letter`, только без имени и без `return`: результат — значение выражения после двоеточия. В `lambda` помещается **одно выражение**: ни циклов, ни `if`-инструкций (условное выражение `a if c else b` можно). Если нужно больше — пишите обычный `def`.

Сортировка по нескольким признакам — ключ-кортеж; минус у числа переворачивает порядок только этого признака:

```python
people = [("Ann", "Riga", 25), ("Ben", "Tartu", 31), ("Cid", "Riga", 19), ("Dan", "Tartu", 31)]
for p in sorted(people, key=lambda p: (p[1], -p[2])):
    print(p)
```

## map и filter

`map(f, seq)` применяет функцию к каждому элементу, `filter(f, seq)` оставляет элементы, для которых функция вернула истину. Обе возвращают не список, а «ленивый» объект — его превращают в список `list(...)`:

```python
nums = [4, -2, 7, 0, -5]
print(list(map(abs, nums)))
print(list(filter(lambda x: x > 0, nums)))
print(list(map(int, "4 8 15".split())))
```

То же самое делают включения (урок 5.6), и в Python их обычно предпочитают — они читаются легче, особенно когда нужна `lambda`:

```python
nums = [4, -2, 7, 0, -5]
print([abs(x) for x in nums])
print([x for x in nums if x > 0])
```

`map` удобен, когда функция уже есть и у неё есть имя: `map(int, line.split())`.

## Словарь функций

Функции можно хранить в словаре и выбирать по ключу. Это замена длинной цепочке `if`/`elif`:

```python
import operator

OPS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.truediv,
    "max": max,
}

for a, op, b in [(6, "*", 7), (10, "-", 4), (1, "/", 8), (3, "max", 9)]:
    print(a, op, b, "=", OPS[op](a, b))
```

`OPS[op]` достаёт функцию, а `(a, b)` после него — вызывает. Модуль `operator` содержит операторы Python в виде функций.

```quiz
? Что такое `len` без скобок?
+ сама функция
- длина чего-то
- ошибка

? Что вернёт `(lambda x, y: x * y)(3, 4)`?
= 12

? Что напечатает `print(sorted(["bb", "a", "ccc"], key=lambda s: -len(s)))`?
= ['ccc', 'bb', 'a']

? Что можно написать в теле `lambda`?
+ одно выражение
- несколько инструкций
- цикл for
```

## Практика

````task
id: py6-sort-records
title: Сортировка записей
---
Дан список товаров `(название, цена, количество)`. Напечатайте три списка названий: по возрастанию цены; по убыванию общей стоимости (цена × количество); по количеству по возрастанию, а при равном количестве — по названию в обратном алфавитном порядке. Используйте `sorted` с `key=lambda`.
---starter
items = [("pen", 1.5, 40), ("book", 12.0, 5), ("lamp", 25.0, 2), ("cup", 4.0, 5), ("bag", 18.0, 2)]
---solution
items = [("pen", 1.5, 40), ("book", 12.0, 5), ("lamp", 25.0, 2), ("cup", 4.0, 5), ("bag", 18.0, 2)]
print([i[0] for i in sorted(items, key=lambda i: i[1])])
print([i[0] for i in sorted(items, key=lambda i: i[1] * i[2], reverse=True)])
by_qty = sorted(items, key=lambda i: i[0], reverse=True)
print([i[0] for i in sorted(by_qty, key=lambda i: i[2])])
---tests
stdout:
['pen', 'cup', 'book', 'bag', 'lamp']
['pen', 'book', 'lamp', 'bag', 'cup']
['lamp', 'bag', 'cup', 'book', 'pen']
---rules
require /lambda/ Use lambda functions as sort keys.
---hint
Строку нельзя «перевернуть» минусом, как число. Для третьего списка отсортируйте в два прохода (урок 5.7): сначала по названию с `reverse=True`, потом устойчиво — по количеству.
````

````task
id: py6-calculator
title: Калькулятор на словаре функций
---
Напишите функцию `calc(expression)`: строка `"a op b"` с целыми `a`, `b` и операцией из `+ - * // % **`. Операции храните в словаре «знак → функция» (`lambda` или модуль `operator`). Неизвестная операция — вернуть строку `unknown op`.
---starter
def calc(expression):
    pass


for e in ["6 * 7", "17 // 5", "17 % 5", "2 ** 10", "9 - 12", "3 ^ 4"]:
    print(e, "=", calc(e))
---solution
OPS = {
    "+": lambda a, b: a + b,
    "-": lambda a, b: a - b,
    "*": lambda a, b: a * b,
    "//": lambda a, b: a // b,
    "%": lambda a, b: a % b,
    "**": lambda a, b: a ** b,
}


def calc(expression):
    a, op, b = expression.split()
    if op not in OPS:
        return "unknown op"
    return OPS[op](int(a), int(b))


for e in ["6 * 7", "17 // 5", "17 % 5", "2 ** 10", "9 - 12", "3 ^ 4"]:
    print(e, "=", calc(e))
---tests
stdout:
6 * 7 = 42
17 // 5 = 3
17 % 5 = 2
2 ** 10 = 1024
9 - 12 = -3
3 ^ 4 = unknown op
---rules
forbid /elif/ Choose the operation through a dictionary, not an if-elif chain.
---hint
`OPS[op]` — функция; вызов `OPS[op](int(a), int(b))`.
````
