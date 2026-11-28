---
id: alg-search
title: Линейный и двоичный поиск
summary: Поиск перебором за O(n), двоичный поиск в упорядоченном списке за O(log n), типичные ошибки на границах и модуль bisect.
---

## Линейный поиск

Найти позицию значения в списке можно, только просмотрев элементы по очереди. Это **линейный поиск**, `O(n)`:

```python
def linear_search(values, target):
    for i, x in enumerate(values):
        if x == target:
            return i
    return -1               # not found

data = [7, 3, 9, 4, 1]
print(linear_search(data, 9), linear_search(data, 5))
print(data.index(9))        # the built-in does the same, but raises ValueError if not found
```

Быстрее нельзя, если о порядке элементов ничего не известно: любой непросмотренный элемент может оказаться искомым.

## Двоичный поиск

Если список **упорядочен**, можно действовать как при поиске слова в словаре: открыть посередине и сразу отбросить половину. Сравниваем искомое со средним элементом: если оно больше — ищем в правой половине, меньше — в левой. Каждый шаг делит область поиска пополам, поэтому шагов не больше `log₂ n + 1`: для миллиона элементов — 20 сравнений вместо миллиона.

```python
def binary_search(values, target):
    low, high = 0, len(values) - 1        # the search area: values[low..high]
    steps = 0
    while low <= high:
        steps += 1
        mid = (low + high) // 2
        if values[mid] == target:
            return mid, steps
        if values[mid] < target:
            low = mid + 1                  # the target is to the right of mid
        else:
            high = mid - 1                 # the target is to the left of mid
    return -1, steps

data = list(range(0, 2_000_000, 2))        # one million even numbers
print(binary_search(data, 1_337_000))
print(binary_search(data, 1_337_001))
print(binary_search([1, 3, 5], 1), binary_search([], 7))
```

> [!WARNING]
> Двоичный поиск коварен на границах. Ошибки встречаются даже у опытных программистов: `while low < high` вместо `<=` теряет последний элемент, `low = mid` вместо `mid + 1` даёт бесконечный цикл. Проверяйте крайние случаи: пустой список, один элемент, искомое меньше всех и больше всех.

## Не только «найти элемент»

Двоичный поиск ищет **границу**: первое место, где условие становится истинным. Например, позицию, куда вставить число, чтобы список остался упорядоченным, — она же «сколько элементов меньше x»:

```python
def lower_bound(values, x):
    """First index i with values[i] >= x (len(values) if there is none)."""
    low, high = 0, len(values)             # the answer is in [low, high]
    while low < high:
        mid = (low + high) // 2
        if values[mid] < x:
            low = mid + 1
        else:
            high = mid
    return low

grades = [2, 3, 3, 3, 4, 5, 5]
print(lower_bound(grades, 3), lower_bound(grades, 4), lower_bound(grades, 6), lower_bound(grades, 0))
```

Здесь область `[low, high)` — полуинтервал, и цикл `while low < high`. Это другой, но тоже правильный вариант: границы согласованы между собой.

## Модуль bisect

В стандартной библиотеке двоичный поиск уже есть — модуль `bisect`:

| Функция | Что возвращает |
|---|---|
| `bisect_left(a, x)` | первую позицию, где `a[i] >= x` (как наш `lower_bound`) |
| `bisect_right(a, x)` | первую позицию, где `a[i] > x` |
| `insort(a, x)` | вставляет `x`, сохраняя порядок (`O(n)` из-за сдвига) |

```python
from bisect import bisect_left, bisect_right, insort

grades = [2, 3, 3, 3, 4, 5, 5]
print(bisect_left(grades, 3), bisect_right(grades, 3))
print("count of 3:", bisect_right(grades, 3) - bisect_left(grades, 3))
print("less than 4:", bisect_left(grades, 4))

insort(grades, 4)
print(grades)

def contains(a, x):
    i = bisect_left(a, x)
    return i < len(a) and a[i] == x

print(contains(grades, 4), contains(grades, 1))
```

Отсортировать один раз (`O(n log n)`) и потом отвечать на много запросов двоичным поиском (`O(log n)` каждый) — частый приём.

```quiz
? Что обязательно для двоичного поиска?
+ список должен быть упорядочен
- в списке не должно быть повторов
- длина списка — степень двойки
> Иначе по среднему элементу нельзя понять, в какой половине искать.

? Сколько сравнений нужно двоичному поиску в худшем случае для 1000 элементов?
- 1000
- 500
+ около 10
> log₂ 1000 ≈ 10.

? Что вернёт `bisect_left([1, 2, 2, 2, 7], 2)`?
= 1
> Первая позиция, где элемент не меньше 2.

? Как узнать, сколько раз `x` встречается в упорядоченном списке за O(log n)?
+ `bisect_right(a, x) - bisect_left(a, x)`
- `a.count(x)`
- `len(a) - bisect_left(a, x)`
> `count` работает за O(n): просматривает весь список.
```

## Практика

````task
id: alg-ex-2-binary
title: Двоичный поиск
---
В первой строке ввода — упорядоченные по возрастанию различные целые числа, во второй — запросы. Для каждого запроса напечатайте в отдельной строке его индекс в списке или `-1`, если его нет. Напишите двоичный поиск сами: без `in`, `index` и модуля `bisect`.
---starter
def search(values, target):
    # your binary search here
    return -1


values = list(map(int, input().split()))
for q in map(int, input().split()):
    print(search(values, q))
---solution
def search(values, target):
    low, high = 0, len(values) - 1
    while low <= high:
        mid = (low + high) // 2
        if values[mid] == target:
            return mid
        if values[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1


values = list(map(int, input().split()))
for q in map(int, input().split()):
    print(search(values, q))
---tests
stdin: 1 3 5 7 9 11\n1 11 7 4 0 12
stdout:
0
5
3
-1
-1
-1
===
stdin: 42\n42 41 43
stdout:
0
-1
-1
---rules
forbid /\bbisect\b|\.index\(|\bin values\b/ Write the binary search yourself.
require /\bwhile\b/ Use a loop that halves the search area.
---hint
Область поиска — `low..high`. Средний элемент больше искомого — сдвиньте `high = mid - 1`, меньше — `low = mid + 1`.
````

````task
id: alg-ex-2-range-count
title: Сколько в диапазоне
---
В первой строке ввода — целые числа (не обязательно упорядоченные), в следующих строках — запросы, по два числа `a b`. Последняя строка — `0 0`, она не запрос. Для каждого запроса напечатайте, сколько чисел лежит в отрезке `[a, b]` (включая концы). Отсортируйте числа один раз и отвечайте на запросы с помощью `bisect`.
---starter
from bisect import bisect_left, bisect_right

numbers = sorted(map(int, input().split()))
---solution
from bisect import bisect_left, bisect_right

numbers = sorted(map(int, input().split()))
while True:
    a, b = map(int, input().split())
    if a == 0 and b == 0:
        break
    print(bisect_right(numbers, b) - bisect_left(numbers, a))
---tests
stdin: 5 1 9 3 7 3\n3 7\n0 2\n10 20\n1 9\n0 0
stdout:
4
1
0
6
===
stdin: 4 4 4\n4 4\n5 6\n0 0
stdout:
3
0
---rules
require /bisect_left|bisect_right/ Answer the queries with bisect.
---hint
Чисел `≤ b` — `bisect_right(numbers, b)`; чисел `< a` — `bisect_left(numbers, a)`. Разность — ответ.
````
