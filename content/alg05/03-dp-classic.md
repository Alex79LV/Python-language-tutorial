---
id: alg-dp-classic
title: Классические задачи ДП
summary: Двумерные таблицы; наибольшая общая подпоследовательность и восстановление ответа; расстояние редактирования (Левенштейна) и difflib; рюкзак 0/1 — таблица по предметам и вместимости, экономия памяти обратным проходом; наибольшая возрастающая подпоследовательность за O(n²) и за O(n log n) с bisect.
---

## Две строки — двумерная таблица

Когда подзадача описывается двумя числами (префиксы двух строк, предметы и вместимость), таблица ДП становится двумерной. Схема та же (урок A 5.2): состояние, переход, база, порядок.

## Общая подпоследовательность

**Подпоследовательность** получается из строки вычёркиванием символов (порядок сохраняется): `ACE` — подпоследовательность `ABCDE`. **Наибольшая общая подпоследовательность** (*LCS*) двух строк — основа программ сравнения файлов (`diff`) и анализа ДНК.

Состояние: `L[i][j]` — длина LCS первых `i` символов `a` и первых `j` символов `b`. Переход: если последние символы равны, они входят в ответ — `L[i−1][j−1] + 1`; иначе один из них лишний — `max(L[i−1][j], L[i][j−1])`.

```python
def lcs(a, b):
    n, m = len(a), len(b)
    L = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if a[i - 1] == b[j - 1]:
                L[i][j] = L[i - 1][j - 1] + 1
            else:
                L[i][j] = max(L[i - 1][j], L[i][j - 1])
    # walk back from the corner to recover the subsequence itself
    result = []
    i, j = n, m
    while i and j:
        if a[i - 1] == b[j - 1]:
            result.append(a[i - 1])
            i, j = i - 1, j - 1
        elif L[i - 1][j] >= L[i][j - 1]:
            i -= 1
        else:
            j -= 1
    return L[n][m], "".join(reversed(result))


print(lcs("ABCBDAB", "BDCABA"))
print(lcs("kitten", "sitting"))
print(lcs("abc", "xyz"))
```

Время и память — `O(n · m)`.

## Расстояние редактирования

**Расстояние Левенштейна** — наименьшее число вставок, удалений и замен символов, превращающих одну строку в другую. Им пользуются проверка орфографии («возможно, вы имели в виду…») и поиск похожих записей.

`D[i][j]` — расстояние между первыми `i` символами `a` и первыми `j` символами `b`. База: превратить строку в пустую — удалить все символы (`D[i][0] = i`). Переход — лучшее из трёх последних действий:

```python
def edit_distance(a, b):
    n, m = len(a), len(b)
    D = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        D[i][0] = i
    for j in range(m + 1):
        D[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            replace = 0 if a[i - 1] == b[j - 1] else 1
            D[i][j] = min(D[i - 1][j] + 1,            # delete a[i-1]
                          D[i][j - 1] + 1,            # insert b[j-1]
                          D[i - 1][j - 1] + replace)  # keep or replace
    return D[n][m]


print(edit_distance("kitten", "sitting"), edit_distance("flaw", "lawn"), edit_distance("", "abc"))
words = ["print", "input", "range", "return", "lambda", "import"]
typo = "pirnt"
print(sorted(words, key=lambda w: edit_distance(typo, w))[:2])
```

В стандартной библиотеке похожий поиск делает `difflib.get_close_matches` (у него своя мера сходства, не Левенштейн):

```python
import difflib

print(difflib.get_close_matches("pirnt", ["print", "input", "range", "return", "lambda", "import"]))
```

## Рюкзак

**Рюкзак 0/1**: предметы с весом и ценностью, рюкзак вместимостью `W`. Какие взять (каждый — не больше одного раза), чтобы ценность была наибольшей? Жадно «по ценности на килограмм» не получается (урок A 5.4), перебор — `2ⁿ`. ДП: `best[i][w]` — наибольшая ценность из первых `i` предметов при вместимости `w`. Предмет `i` либо не берём (`best[i−1][w]`), либо берём, если влезает (`best[i−1][w − вес] + ценность`):

```python
def knapsack(items, capacity):
    n = len(items)
    best = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i, (name, weight, value) in enumerate(items, 1):
        for w in range(capacity + 1):
            best[i][w] = best[i - 1][w]
            if weight <= w:
                best[i][w] = max(best[i][w], best[i - 1][w - weight] + value)
    chosen = []
    w = capacity
    for i in range(n, 0, -1):
        if best[i][w] != best[i - 1][w]:       # item i was taken
            name, weight, value = items[i - 1]
            chosen.append(name)
            w -= weight
    return best[n][capacity], sorted(chosen)


items = [("tent", 5, 60), ("stove", 3, 50), ("camera", 4, 70), ("book", 2, 30), ("food", 6, 90)]
print(knapsack(items, 10))
print(knapsack(items, 0), knapsack(items, 20))
```

Время `O(n · W)`. Это не многочлен от размера входа (число `W` может быть огромным), но для вместимостей в тысячи — очень быстро.

Таблицу можно сжать в одну строку: проходить вместимости **от большей к меньшей**, чтобы каждый предмет учитывался один раз:

```python
def knapsack_value(items, capacity):
    best = [0] * (capacity + 1)
    for _, weight, value in items:
        for w in range(capacity, weight - 1, -1):
            best[w] = max(best[w], best[w - weight] + value)
    return best[capacity]


items = [("tent", 5, 60), ("stove", 3, 50), ("camera", 4, 70), ("book", 2, 30), ("food", 6, 90)]
print(knapsack_value(items, 10))
```

Если пройти вместимости по возрастанию, предмет можно было бы взять несколько раз — получится уже рюкзак с неограниченным числом предметов, как в задаче о монетах.

## Возрастающая подпоследовательность

**Наибольшая возрастающая подпоследовательность** (*LIS*): `best[i]` — длина самой длинной возрастающей подпоследовательности, заканчивающейся элементом `i`; переход — лучший из предыдущих меньших элементов плюс один. Это `O(n²)`:

```python
def lis_length(a):
    if not a:
        return 0
    best = [1] * len(a)
    for i in range(len(a)):
        for j in range(i):
            if a[j] < a[i]:
                best[i] = max(best[i], best[j] + 1)
    return max(best)


print(lis_length([10, 9, 2, 5, 3, 7, 101, 18]), lis_length([3, 2, 1]))
```

Есть красивое решение за `O(n log n)`: храним `tails[k]` — наименьший возможный последний элемент возрастающей подпоследовательности длины `k + 1`. Этот список всегда отсортирован, и место для очередного числа находит двоичный поиск (`bisect`, урок A 2.1):

```python
from bisect import bisect_left


def lis_fast(a):
    tails = []
    for x in a:
        i = bisect_left(tails, x)
        if i == len(tails):
            tails.append(x)              # x extends the longest subsequence
        else:
            tails[i] = x                 # x is a better (smaller) end for length i + 1
    return len(tails)


def lis_slow(a):
    best = [1] * len(a)
    for i in range(len(a)):
        for j in range(i):
            if a[j] < a[i]:
                best[i] = max(best[i], best[j] + 1)
    return max(best, default=0)


print(lis_fast([10, 9, 2, 5, 3, 7, 101, 18]))
import random
random.seed(5)
data = [random.randrange(1_000_000) for _ in range(2000)]
print(lis_fast(data), lis_fast(data) == lis_slow(data))
```

Ответы совпали с медленным решением — так проверяют быстрый алгоритм (урок A 5.4).

```quiz
? Чему равна длина LCS строк "ABC" и "AC"?
= 2

? Сколько операций нужно, чтобы превратить "cat" в "cut"?
= 1

? Почему в сжатом рюкзаке вместимости перебирают от большей к меньшей?
+ чтобы каждый предмет учитывался не больше одного раза
- так быстрее
- иначе ответ будет меньше

? Какая сложность у решения LIS с bisect?
+ O(n log n)
- O(n²)
- O(n)
```

## Практика

````task
id: alg-ex-5-diff
title: Построчный diff
---
С помощью LCS по **строкам** (не символам) напечатайте различия двух текстов в стиле `diff`: общие строки с префиксом `  `, удалённые из первого — `- `, добавленные во втором — `+ `. При выборе между удалением и вставкой выводите сначала удаление.
---starter
def diff(old, new):
    pass


old = ["import math", "x = 1", "y = 2", "print(x + y)"]
new = ["import math", "import sys", "x = 1", "print(x + y)", "sys.exit(0)"]
for line in diff(old, new):
    print(line)
---solution
def diff(old, new):
    n, m = len(old), len(new)
    L = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            if old[i] == new[j]:
                L[i][j] = L[i + 1][j + 1] + 1
            else:
                L[i][j] = max(L[i + 1][j], L[i][j + 1])
    out = []
    i = j = 0
    while i < n and j < m:
        if old[i] == new[j]:
            out.append("  " + old[i])
            i, j = i + 1, j + 1
        elif L[i + 1][j] >= L[i][j + 1]:
            out.append("- " + old[i])
            i += 1
        else:
            out.append("+ " + new[j])
            j += 1
    out += ["- " + line for line in old[i:]]
    out += ["+ " + line for line in new[j:]]
    return out


old = ["import math", "x = 1", "y = 2", "print(x + y)"]
new = ["import math", "import sys", "x = 1", "print(x + y)", "sys.exit(0)"]
for line in diff(old, new):
    print(line)
---tests
stdout:
  import math
+ import sys
  x = 1
- y = 2
  print(x + y)
+ sys.exit(0)
---hint
Удобно считать LCS **суффиксов** (`L[i][j]` — для `old[i:]` и `new[j:]`) — тогда ответ восстанавливается проходом слева направо, в том же порядке, в котором печатается.
````

````task
id: alg-ex-5-budget
title: Проекты в бюджете
---
Есть проекты `(название, стоимость, польза)` и бюджет. Выберите проекты с наибольшей суммарной пользой, не превышая бюджет (каждый — не больше одного раза). Напечатайте пользу, потраченную сумму и список названий в исходном порядке. При равной пользе предпочитайте набор с меньшей стоимостью.
---starter
def choose(projects, budget):
    pass


projects = [("site", 40, 60), ("app", 70, 100), ("ads", 30, 45), ("crm", 50, 70), ("docs", 10, 12)]
print(choose(projects, 100))
print(choose(projects, 30))
print(choose(projects, 5))
---solution
def choose(projects, budget):
    n = len(projects)
    # best[i][b] = (value, -cost) for the first i projects with budget b; tuples compare value first
    best = [[(0, 0)] * (budget + 1) for _ in range(n + 1)]
    for i, (_, cost, value) in enumerate(projects, 1):
        for b in range(budget + 1):
            best[i][b] = best[i - 1][b]
            if cost <= b:
                v, neg_c = best[i - 1][b - cost]
                best[i][b] = max(best[i][b], (v + value, neg_c - cost))
    chosen = []
    b = budget
    for i in range(n, 0, -1):
        if best[i][b] != best[i - 1][b]:
            chosen.append(projects[i - 1][0])
            b -= projects[i - 1][1]
    value, neg_cost = best[n][budget]
    return value, -neg_cost, list(reversed(chosen))


projects = [("site", 40, 60), ("app", 70, 100), ("ads", 30, 45), ("crm", 50, 70), ("docs", 10, 12)]
print(choose(projects, 100))
print(choose(projects, 30))
print(choose(projects, 5))
---tests
stdout:
(145, 100, ['app', 'ads'])
(45, 30, ['ads'])
(0, 0, [])
---hint
Это рюкзак 0/1. Чтобы при равной пользе выбирать дешевле, храните в таблице пару `(польза, −стоимость)`: кортежи сравниваются по первому полю, при равенстве — по второму (урок 5.7).
````
