---
id: alg-cp-prefix
title: Префиксные суммы, разности и окна
summary: Сумма на отрезке за O(1) — префиксные суммы и itertools.accumulate; префиксные суммы таблицы; разностный массив — много прибавлений к отрезкам за O(n + m); максимальный подотрезок (Кадане); два указателя и скользящее окно — самый длинный отрезок с суммой не больше S и с не более чем k разными значениями.
---

## Много вопросов про отрезки

Типичная задача: массив из `n` чисел и `q` вопросов «чему равна сумма с `l`-го по `r`-й элемент». Если на каждый вопрос считать `sum(a[l:r])`, это `O(n)` на вопрос и `O(n · q)` всего — при `n = q = 200 000` это 4 · 10¹⁰ шагов.

**Префиксные суммы**: `pref[i]` — сумма первых `i` элементов, `pref[0] = 0`. Тогда сумма полуинтервала `[l, r)` — это `pref[r] − pref[l]`: одна операция на вопрос. Готовый способ построить `pref` — `itertools.accumulate` с `initial=0` (урок 8.4):

```python stdin="6\n3 -1 4 1 -5 9\n4\n0 6\n1 4\n2 3\n5 5"
import sys
from itertools import accumulate

data = sys.stdin.read().split()
it = iter(data)
n = int(next(it))
a = [int(next(it)) for _ in range(n)]
pref = list(accumulate(a, initial=0))       # pref[i] = a[0] + ... + a[i-1]
print(pref)

out = []
for _ in range(int(next(it))):
    l, r = int(next(it)), int(next(it))     # half-open [l, r)
    out.append(pref[r] - pref[l])
print(*out)
```

Последний вопрос `[5, 5)` — пустой отрезок, сумма 0, и формула это даёт сама. Полуинтервалы `[l, r)` как у срезов Python избавляют от `+1` и `−1`; если в условии отрезки `[l, r]` с нумерацией с 1, ответ — `pref[r] − pref[l − 1]`.

Префиксной может быть не только сумма: «сколько гласных среди первых `i` букв», «сколько чётных чисел» — любой счётчик, который складывается.

## Сумма прямоугольника

Для таблицы `P[i][j]` — сумма прямоугольника из первых `i` строк и `j` столбцов. Её строят и используют по принципу «включений и исключений»: сложить два прямоугольника, вычесть их пересечение, учтённое дважды:

```python
grid = [
    [1, 2, 0, 3],
    [4, 0, 1, 2],
    [0, 5, 2, 1],
]
h, w = len(grid), len(grid[0])
P = [[0] * (w + 1) for _ in range(h + 1)]
for i in range(h):
    for j in range(w):
        P[i + 1][j + 1] = grid[i][j] + P[i][j + 1] + P[i + 1][j] - P[i][j]


def rect(r1, c1, r2, c2):
    """Sum of rows r1..r2-1 and columns c1..c2-1."""
    return P[r2][c2] - P[r1][c2] - P[r2][c1] + P[r1][c1]


print(rect(0, 0, 3, 4), rect(1, 1, 3, 3), rect(2, 0, 3, 2))
best = max((rect(r, c, r + 2, c + 2), r, c) for r in range(h - 1) for c in range(w - 1))
print("best 2x2 square:", best)
```

## Разностный массив

Обратная задача: `m` операций «прибавить `v` ко всем элементам `[l, r)`», а потом напечатать массив. Вместо прибавления к каждому элементу отмечают только **границы**: `d[l] += v`, `d[r] -= v`. Префиксная сумма разностного массива `d` и есть итоговая добавка — `O(n + m)` вместо `O(n · m)`.

Пример — лента из `n` клеток, на которой `m` раз красили отрезки. Сколько клеток окрашено хотя бы раз и сколько — больше одного раза?

```python
from itertools import accumulate

n = 12
strokes = [(1, 5), (3, 8), (10, 12), (4, 6)]
d = [0] * (n + 1)
for l, r in strokes:
    d[l] += 1
    d[r] -= 1
layers = list(accumulate(d))[:n]               # how many times each cell was painted
print(layers)
print("painted:", sum(1 for x in layers if x > 0))
print("twice or more:", sum(1 for x in layers if x > 1))
```

Если `n` огромно (до 10⁹), а отрезков мало, массив не заводят: границы сортируют и проходят «события» по порядку — это сканирующая прямая (урок A 7.3).

## Лучший подотрезок

Найти отрезок с наибольшей суммой (числа бывают отрицательными) можно перебором всех пар концов за `O(n²)` и префиксными суммами — а можно за один проход. **Алгоритм Кадане**: идём слева направо и помним лучшую сумму отрезка, который **кончается** на текущем элементе. Либо продолжаем прошлый отрезок, либо начинаем заново, если прошлый в минусе:

```python
def max_subarray(a):
    best = cur = a[0]
    start = best_l = best_r = 0
    for i in range(1, len(a)):
        if cur < 0:
            cur, start = a[i], i           # the previous part only hurts: start again
        else:
            cur += a[i]
        if cur > best:
            best, best_l, best_r = cur, start, i + 1
    return best, best_l, best_r


profit = [3, -4, 5, -1, 2, -6, 4, 1]
s, l, r = max_subarray(profit)
print(s, profit[l:r])
print(max_subarray([-3, -1, -2]))
```

Это динамическое программирование (урок A 5.2) с состоянием «лучший отрезок, кончающийся здесь», в котором хранится одно число. Если все числа отрицательные, ответ — наибольшее из них; если по условию можно взять пустой отрезок, ответ — `max(0, best)`.

## Два указателя

Если все числа **неотрицательные**, сумма окна `[l, r)` растёт, когда `r` сдвигается вправо, и падает, когда сдвигается `l`. Тогда самый длинный отрезок с суммой не больше `S` ищут двумя указателями, каждый из которых проходит массив один раз — `O(n)`:

```python
def longest_within(a, limit):
    best_l = best_r = 0
    total = 0
    l = 0
    for r in range(len(a)):
        total += a[r]
        while total > limit:                # shrink from the left until the window fits
            total -= a[l]
            l += 1
        if r + 1 - l > best_r - best_l:     # strictly longer: an earlier window wins a tie
            best_l, best_r = l, r + 1
    return best_r - best_l, a[best_l:best_r]


minutes = [4, 2, 1, 7, 3, 2, 2, 1, 8]
print(longest_within(minutes, 8))
print(longest_within(minutes, 0))
```

Строгое `>` при равной длине оставляет окно, которое началось раньше. Двум указателям нужна **монотонность**: с отрицательными числами расширение окна может уменьшить сумму, и приём не работает — там помогают префиксные суммы с сортировкой или словарём.

То же окно умеет держать не только сумму. Самый длинный отрезок, в котором **не больше `k` разных** значений: в окне хранится `Counter`, а сжимаем, пока разных больше `k`:

```python
from collections import Counter


def longest_k_distinct(s, k):
    count = Counter()
    best = ""
    l = 0
    for r, ch in enumerate(s):
        count[ch] += 1
        while len(count) > k:
            count[s[l]] -= 1
            if count[s[l]] == 0:
                del count[s[l]]             # keep only letters that are in the window
            l += 1
        if r + 1 - l > len(best):
            best = s[l:r + 1]
    return best


print(longest_k_distinct("abaccbbbca", 2))
print(longest_k_distinct("abaccbbbca", 1))
```

Без `del` ключи с нулём остались бы в `Counter`, и `len(count)` считал бы буквы, которых в окне уже нет.

```quiz
? Как получить сумму a[l] + ... + a[r-1] по префиксным суммам pref?
+ pref[r] - pref[l]
- pref[r] - pref[l - 1]
- pref[r - 1] - pref[l]

? Что делает разностный массив при операции «прибавить v на [l, r)»?
+ d[l] += v и d[r] -= v, а итог получают префиксной суммой
- прибавляет v к каждому d[i] от l до r
- запоминает операцию и применяет её при печати

? Почему два указателя для «суммы не больше S» требуют неотрицательных чисел?
+ иначе сумма окна не растёт монотонно при расширении, и сжатие слева может оказаться ошибкой
- отрицательные числа нельзя складывать в префиксную сумму
- иначе указатели выйдут за границы списка

? Что хранит алгоритм Кадане на каждом шаге?
+ лучшую сумму отрезка, который кончается на текущем элементе
- сумму всех элементов до текущего
- наибольший элемент массива
```

## Практика

````task
id: alg-ex-7-range-queries
title: Выручка за период
---
Первая строка — число дней `n`, вторая — выручка за каждый день (целые, могут быть отрицательными). Третья — число вопросов `q`, затем `q` строк «`l r`» — дни с `l`-го по `r`-й **включительно**, нумерация с 1. Напечатайте ответы через пробел одной строкой. Каждый ответ — за `O(1)`: постройте префиксные суммы.
---starter
import sys
from itertools import accumulate


def main():
    data = sys.stdin.read().split()
    # your code here


main()
---solution
import sys
from itertools import accumulate


def main():
    data = list(map(int, sys.stdin.read().split()))
    n = data[0]
    pref = list(accumulate(data[1:1 + n], initial=0))
    q = data[1 + n]
    out = []
    pos = 2 + n
    for _ in range(q):
        l, r = data[pos], data[pos + 1]
        pos += 2
        out.append(pref[r] - pref[l - 1])
    print(*out)


main()
---tests
stdin: 5\n10 -3 7 0 5\n4\n1 5\n2 3\n4 4\n1 1
stdout:
19 4 0 10
===
stdin: 1\n-8\n2\n1 1\n1 1
stdout:
-8 -8
===
stdin: 6\n1 1 1 1 1 1\n3\n1 6\n3 4\n6 6
stdout:
6 2 1
---rules
forbid /\bsum\(/ Answer each query with prefix sums, not sum().
---hint
С нумерацией с 1 и отрезком `[l, r]` включительно ответ — `pref[r] − pref[l − 1]`, где `pref[i]` — сумма первых `i` дней.
````

````task
id: alg-ex-7-playlist
title: Плейлист без повторов
---
`songs` — список жанров песен по порядку. Найдите самый длинный **непрерывный** кусок плейлиста, в котором ни один жанр не повторяется, и верните `(длина, начало)`; при равной длине — кусок, который начинается раньше. Решите двумя указателями за один проход: когда новый жанр уже есть в окне, двигайте левую границу.
---starter
def longest_unique(songs):
    pass


print(longest_unique(["rock", "pop", "jazz", "pop", "folk", "rock", "jazz"]))
print(longest_unique(["pop", "pop", "pop"]))
print(longest_unique([]))
print(longest_unique(["a", "b", "c", "a", "b", "c"]))
---solution
def longest_unique(songs):
    in_window = set()
    best = (0, 0)
    l = 0
    for r, genre in enumerate(songs):
        while genre in in_window:
            in_window.remove(songs[l])
            l += 1
        in_window.add(genre)
        if r + 1 - l > best[0]:
            best = (r + 1 - l, l)
    return best


print(longest_unique(["rock", "pop", "jazz", "pop", "folk", "rock", "jazz"]))
print(longest_unique(["pop", "pop", "pop"]))
print(longest_unique([]))
print(longest_unique(["a", "b", "c", "a", "b", "c"]))
---tests
stdout:
(4, 2)
(1, 0)
(0, 0)
(3, 0)
---hint
Окно — множество жанров между `l` и `r`. Пока новый жанр уже в окне, убирайте `songs[l]` и сдвигайте `l`. Строгое `>` оставляет более раннее начало при равной длине.
````
