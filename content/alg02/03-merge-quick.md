---
id: alg-merge-quick
title: Сортировка слиянием и быстрая сортировка
summary: Принцип «разделяй и властвуй», слияние двух упорядоченных списков, сортировка слиянием за O(n log n), быстрая сортировка и выбор опорного элемента.
---

## Разделяй и властвуй

Простые сортировки делают `O(n²)` шагов. Быстрее помогает приём **«разделяй и властвуй»**: разбить задачу на части поменьше, решить их (рекурсивно — тем же способом) и собрать ответ.

## Слияние

Основа сортировки слиянием — **слияние** двух уже упорядоченных списков в один. Идём двумя указателями и каждый раз берём меньший из двух текущих элементов — `O(n)`:

```python
def merge(left, right):
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:          # <= keeps equal elements in order: stable
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    result.extend(left[i:])              # one of the lists may have a tail left
    result.extend(right[j:])
    return result

print(merge([1, 4, 9], [2, 3, 10, 11]))
print(merge([], [5]), merge([2, 2], [2]))
```

## Сортировка слиянием

Список делим пополам, каждую половину сортируем рекурсивно, затем сливаем. Список из одного элемента уже упорядочен — это **базовый случай** рекурсии.

```python
def merge(left, right):
    result, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    return result + left[i:] + right[j:]

def merge_sort(a, depth=0):
    print("  " * depth + str(a))         # show the recursion
    if len(a) <= 1:
        return a
    middle = len(a) // 2
    left = merge_sort(a[:middle], depth + 1)
    right = merge_sort(a[middle:], depth + 1)
    return merge(left, right)

print(merge_sort([38, 27, 43, 3, 9, 82, 10]))
```

Как вызов функции ждёт результата собственного вызова, показано на блок-схеме [recursion](#/flow/recursion) — пройдите её по шагам.

Почему `O(n log n)`: список делится пополам `log₂ n` раз — это число «уровней» рекурсии, а на каждом уровне слияния вместе обрабатывают все `n` элементов. Сортировка слиянием устойчива и **всегда** `O(n log n)`, но ей нужна дополнительная память `O(n)` под новые списки.

## Быстрая сортировка

**Быстрая сортировка** (*quicksort*) делит иначе: выбирает **опорный** элемент и раскладывает остальные на три группы — меньше опорного, равные ему, больше. Группы «меньше» и «больше» сортируются рекурсивно, а склеить их — просто поставить подряд:

```python
def quick_sort(a):
    if len(a) <= 1:
        return a
    pivot = a[len(a) // 2]
    less = [x for x in a if x < pivot]
    equal = [x for x in a if x == pivot]
    greater = [x for x in a if x > pivot]
    return quick_sort(less) + equal + quick_sort(greater)

print(quick_sort([38, 27, 43, 3, 9, 82, 10, 27]))
```

Если опорный элемент делит список примерно пополам, получается `O(n log n)`, как у слияния. Но если опорный каждый раз оказывается наименьшим, одна группа пуста, а другая короче всего на один — это `O(n²)`. Поэтому опорный выбирают **случайно**: на любых данных плохой случай становится крайне маловероятным.

```python
import random

def quick_sort(a, rng):
    if len(a) <= 1:
        return a
    pivot = rng.choice(a)                       # a random pivot
    less = [x for x in a if x < pivot]
    equal = [x for x in a if x == pivot]
    greater = [x for x in a if x > pivot]
    return quick_sort(less, rng) + equal + quick_sort(greater, rng)

rng = random.Random(1)                          # a seeded generator: repeatable output
data = list(range(20, 0, -1))
print(quick_sort(data, rng))
```

Настоящая быстрая сортировка раскладывает элементы **на месте**, без новых списков, и поэтому на практике обычно быстрее слияния. Версия со списками нагляднее и делает то же по сути.

> [!NOTE]
> Встроенная сортировка Python — **Timsort** (с версии 3.11 — её улучшенный вариант Powersort): слияние упорядоченных кусков данных плюс вставки для коротких участков. Она устойчива, `O(n log n)` в худшем случае и `O(n)` на уже упорядоченных данных.

```quiz
? Какая сложность у слияния двух упорядоченных списков общей длины n?
= O(n)
> Каждый шаг кладёт в результат один элемент.

? Почему сортировка слиянием работает за O(n log n)?
+ log n уровней деления, на каждом — слияния общей длиной n
- она сравнивает каждый элемент с log n другими
- она делит список на log n частей
> Уровней рекурсии log₂ n, работа на уровне — O(n).

? Когда быстрая сортировка работает за O(n²)?
+ когда опорный элемент каждый раз наименьший или наибольший
- когда в списке есть повторы
- когда список короткий
> Деление получается совсем неравным. Случайный опорный элемент делает это маловероятным.

? Чем сортировка слиянием платит за гарантированные O(n log n)?
+ дополнительной памятью O(n)
- неустойчивостью
- тем, что работает только с числами
> Слияние складывает элементы в новые списки.
```

## Практика

````task
id: alg-ex-2-merge-lists
title: Слить два списка
---
В двух строках ввода — по упорядоченному по возрастанию списку целых чисел (строка может быть пустой). Слейте их в один упорядоченный список за `O(n)` и напечатайте через пробел. Без `sorted`, `sort` и `heapq`.
---starter
left = list(map(int, input().split()))
right = list(map(int, input().split()))
---solution
left = list(map(int, input().split()))
right = list(map(int, input().split()))
result, i, j = [], 0, 0
while i < len(left) and j < len(right):
    if left[i] <= right[j]:
        result.append(left[i])
        i += 1
    else:
        result.append(right[j])
        j += 1
result += left[i:] + right[j:]
print(*result)
---tests
stdin: 1 4 9\n2 3 10 11
stdout:
1 2 3 4 9 10 11
===
stdin: 5 5\n5
stdout:
5 5 5
===
stdin: \n1 2
stdout:
1 2
---rules
forbid /\bsorted\b|\.sort\b|\bheapq\b/ Merge with two indices.
---hint
Два индекса `i` и `j`; на каждом шаге берите меньший из `left[i]` и `right[j]`. В конце допишите остаток.
````

````task
id: alg-ex-2-merge-sort
title: Сортировка слиянием
---
Отсортируйте числа из строки ввода сортировкой слиянием (рекурсивной функцией) и напечатайте результат через пробел. Ещё напечатайте второй строкой `depth: D` — наибольшую глубину рекурсии: вызов для всего списка — глубина 0, для его половин — 1 и так далее. Без `sorted` и `sort`.
---starter
def merge_sort(a, depth):
    # return (sorted list, max depth reached)
    return a, depth


numbers = list(map(int, input().split()))
result, deepest = merge_sort(numbers, 0)
print(*result)
print("depth:", deepest)
---solution
def merge(left, right):
    result, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    return result + left[i:] + right[j:]


def merge_sort(a, depth):
    # return (sorted list, max depth reached)
    if len(a) <= 1:
        return a, depth
    middle = len(a) // 2
    left, d1 = merge_sort(a[:middle], depth + 1)
    right, d2 = merge_sort(a[middle:], depth + 1)
    return merge(left, right), max(d1, d2)


numbers = list(map(int, input().split()))
result, deepest = merge_sort(numbers, 0)
print(*result)
print("depth:", deepest)
---tests
stdin: 38 27 43 3 9 82 10
stdout:
3 9 10 27 38 43 82
depth: 3
===
stdin: 5
stdout:
5
depth: 0
===
stdin: 4 3 2 1 8 7 6 5
stdout:
1 2 3 4 5 6 7 8
depth: 3
---rules
forbid /\bsorted\b|\.sort\b/ Implement merge sort yourself.
---hint
Базовый случай — список длины 0 или 1: он уже упорядочен, глубина — текущая. Иначе сортируйте половины с `depth + 1` и сливайте.
````
