---
id: alg-segtree
title: Дерево отрезков
summary: Минимум, максимум, НОД и любая ассоциативная операция на отрезке с изменениями — дерево отрезков снизу вверх в одном списке длины 2n; изменение и вопрос за O(log n); нейтральный элемент; порядок для некоммутативных операций; минимум вместе с позицией; проверка стресс-тестом.
---

## Минимум на меняющемся отрезке

Датчик пишет температуру раз в час, иногда показание исправляют задним числом, а оператор спрашивает: «какой был минимум с 3-го по 9-й час?». Префиксные суммы и дерево Фенвика (урок A 8.1) здесь не помогают: минимум отрезка нельзя получить «вычитанием» двух префиксов.

**Дерево отрезков** хранит ответ для отрезков, которые получаются, если массив делить пополам, потом каждую половину снова пополам — и так до отдельных элементов. Ответ на любой `[l, r)` собирается из `O(log n)` таких готовых кусков, а изменение одного элемента затрагивает только куски, которые его содержат, — их тоже `O(log n)`.

## Дерево в одном списке

Удобнее всего хранить дерево в списке `t` длины `2n`, как кучу (урок A 3.5): листья — сами элементы — лежат в `t[n:2n]`, у узла `i` дети `2i` и `2i + 1`, корень — `t[1]`, а `t[0]` не используется. Узел хранит минимум своих детей:

```python
data = [5, 2, 8, 6, 3, 7, 1, 4]
n = len(data)
t = [0] * n + data                         # leaves: t[n], ..., t[2n-1]
for i in range(n - 1, 0, -1):              # parents after their children
    t[i] = min(t[2 * i], t[2 * i + 1])

print("root   ", t[1:2])
print("level 1", t[2:4])
print("level 2", t[4:8])
print("leaves ", t[8:16])
```

Узел 2 хранит минимум левой половины `data[0:4]`, узел 3 — правой, узел 5 — минимум `data[2:4]`. Порядок `range(n - 1, 0, -1)` важен: родитель считается после детей.

## Класс SegTree

Операцию и **нейтральный элемент** — такое значение `e`, что `op(e, x) == x`, — передают в конструктор. Для минимума это `float("inf")`, для максимума `-inf`, для суммы и НОД — `0`. Тогда один класс служит всем операциям:

```python
class SegTree:
    """op over any range data[l:r] with point updates, O(log n) each."""

    def __init__(self, data, op, neutral):
        self.n = len(data)
        self.op = op
        self.neutral = neutral
        self.t = [neutral] * self.n + list(data)
        for i in range(self.n - 1, 0, -1):
            self.t[i] = op(self.t[2 * i], self.t[2 * i + 1])

    def set(self, i, value):
        """data[i] = value, then fix every node above the leaf."""
        i += self.n
        self.t[i] = value
        while i > 1:
            i //= 2
            self.t[i] = self.op(self.t[2 * i], self.t[2 * i + 1])

    def query(self, l, r):
        """op(data[l], ..., data[r-1]); the neutral value for an empty range."""
        left = right = self.neutral
        l += self.n
        r += self.n
        while l < r:
            if l & 1:                      # l is a right child: take it, step right
                left = self.op(left, self.t[l])
                l += 1
            if r & 1:                      # r - 1 is a left child: take it
                r -= 1
                right = self.op(self.t[r], right)
            l //= 2
            r //= 2
        return self.op(left, right)


temps = [12, 9, 15, 7, 11, 14, 8, 10, 13]
low = SegTree(temps, min, float("inf"))
high = SegTree(temps, max, float("-inf"))
print(low.query(0, 9), low.query(2, 5), high.query(2, 5), low.query(4, 4))
low.set(3, 16)                             # the reading at hour 3 was wrong
print(low.query(0, 9), low.query(2, 5))
```

Вопрос идёт **снизу вверх**: границы `l` и `r` поднимаются к корню. Если `l` — правый ребёнок (нечётный номер), его родитель захватил бы лишний элемент слева, поэтому узел `l` берут целиком и сдвигаются вправо; так же с `r` справа. На каждом уровне берётся не больше двух узлов, уровней — `log₂ n`. Длина `n` не обязана быть степенью двойки. Тогда некоторые узлы склеивают несоседние элементы (например, последний лист и первый), но такие узлы в ответ не попадают: вопрос берёт узел, только когда весь его кусок лежит внутри `[l, r)`.

Пустой отрезок `query(4, 4)` дал `inf` — нейтральный элемент. Если по условию пустых отрезков не бывает, это не важно; если бывают — решите заранее, что печатать.

## Любая ассоциативная операция

Дереву нужно только одно свойство операции — **ассоциативность**: `op(op(a, b), c) == op(a, op(b, c))`, потому что куски складываются в разном порядке группировки. Переставлять аргументы операции не обязательно: класс держит две отдельные части ответа `left` и `right` и складывает их в порядке слева направо. Проверим на НОД (урок A 7.4) и на склейке строк, где порядок важен:

```python
from math import gcd


class SegTree:
    def __init__(self, data, op, neutral):
        self.n = len(data)
        self.op = op
        self.neutral = neutral
        self.t = [neutral] * self.n + list(data)
        for i in range(self.n - 1, 0, -1):
            self.t[i] = op(self.t[2 * i], self.t[2 * i + 1])

    def set(self, i, value):
        i += self.n
        self.t[i] = value
        while i > 1:
            i //= 2
            self.t[i] = self.op(self.t[2 * i], self.t[2 * i + 1])

    def query(self, l, r):
        left = right = self.neutral
        l += self.n
        r += self.n
        while l < r:
            if l & 1:
                left = self.op(left, self.t[l])
                l += 1
            if r & 1:
                r -= 1
                right = self.op(self.t[r], right)
            l //= 2
            r //= 2
        return self.op(left, right)


g = SegTree([12, 18, 24, 9, 30, 45], gcd, 0)
print(g.query(0, 3), g.query(0, 4), g.query(4, 6))

words = SegTree(list("segment"), lambda a, b: a + b, "")
print(words.query(0, 7), words.query(2, 5))
words.set(0, "S")
print(words.query(0, 3))
```

Вычитание (`a − b`) не ассоциативно, и дерево для него дало бы ответ, зависящий от устройства дерева. Среднее значение тоже не операция дерева: храните пару (сумма, количество) и делите при ответе.

## Где минимум

Часто нужен не только минимум, но и **где** он. Храним в листьях пары `(значение, индекс)`: `min` сравнивает кортежи по первому элементу, а при равенстве — по индексу, так что ответом будет **самый левый** минимум. Заодно проверим дерево стресс-тестом (урок A 7.1) — тысяча случайных операций против прямого `min` по срезу:

```python
import random


class SegTree:
    def __init__(self, data, op, neutral):
        self.n = len(data)
        self.op = op
        self.neutral = neutral
        self.t = [neutral] * self.n + list(data)
        for i in range(self.n - 1, 0, -1):
            self.t[i] = op(self.t[2 * i], self.t[2 * i + 1])

    def set(self, i, value):
        i += self.n
        self.t[i] = value
        while i > 1:
            i //= 2
            self.t[i] = self.op(self.t[2 * i], self.t[2 * i + 1])

    def query(self, l, r):
        left = right = self.neutral
        l += self.n
        r += self.n
        while l < r:
            if l & 1:
                left = self.op(left, self.t[l])
                l += 1
            if r & 1:
                r -= 1
                right = self.op(self.t[r], right)
            l //= 2
            r //= 2
        return self.op(left, right)


queue = [7, 3, 9, 3, 8, 5]                  # waiting time at each counter
best = SegTree([(v, i) for i, v in enumerate(queue)], min, (float("inf"), -1))
print(best.query(0, 6), best.query(2, 6), best.query(4, 6))

random.seed(82)
for _ in range(1000):
    n = random.randint(1, 9)
    a = [random.randint(0, 5) for _ in range(n)]
    tree = SegTree([(v, i) for i, v in enumerate(a)], min, (float("inf"), -1))
    for _ in range(5):
        i = random.randrange(n)
        a[i] = random.randint(0, 5)
        tree.set(i, (a[i], i))
        l = random.randrange(n)
        r = random.randint(l + 1, n)
        want = min((a[k], k) for k in range(l, r))
        assert tree.query(l, r) == want, (a, l, r)
print("1000 random runs: tree == min()")
```

Длины `n` от 1 до 9 нарочно включают не степени двойки — именно там чаще всего прячутся ошибки в границах.

Дерево отрезков умеет и больше: менять сразу **целый отрезок** (присвоить или прибавить на `[l, r)`) с «отложенными» изменениями в узлах (lazy propagation). Для прибавления на отрезке с вопросом о сумме или о точке часто хватает двух деревьев Фенвика или приёма из урока A 8.1.

```quiz
? Где лежат элементы массива в дереве отрезков из урока?
+ в листьях t[n], ..., t[2n-1]; у узла i дети 2i и 2i + 1
- в t[0], ..., t[n-1]
- в узлах с нечётными номерами

? Что такое нейтральный элемент операции?
+ значение e, для которого op(e, x) == x; для минимума это inf, для суммы и НОД — 0
- самый маленький элемент массива
- значение корня дерева

? Какое свойство операции нужно дереву отрезков?
+ ассоциативность: op(op(a, b), c) == op(a, op(b, c))
- коммутативность: op(a, b) == op(b, a)
- обратная операция, как вычитание у суммы

? Почему min по парам (значение, индекс) находит самый левый минимум?
+ при равных значениях кортежи сравниваются по индексу, и меньший индекс побеждает
- потому что дерево обходит листья слева направо
- потому что set меняет только правые листья
```

## Практика

````task
id: alg-ex-8-spread
title: Размах температур
---
Первая строка — число часов `n`, вторая — показания датчика. Третья — число операций `q`, затем `q` строк:

- `set i v` — показание за час `i` исправили на `v`;
- `spread l r` — разница между самым большим и самым маленьким показанием за часы с `l`-го по `r`-й **включительно**.

Часы нумеруются с 1. На каждую операцию `spread` напечатайте ответ отдельной строкой. Используйте два дерева отрезков — для `min` и для `max` — или одно дерево пар `(минимум, максимум)`.
---starter
import sys


class SegTree:
    def __init__(self, data, op, neutral):
        self.n = len(data)
        self.op = op
        self.neutral = neutral
        self.t = [neutral] * self.n + list(data)
        for i in range(self.n - 1, 0, -1):
            self.t[i] = op(self.t[2 * i], self.t[2 * i + 1])

    def set(self, i, value):
        i += self.n
        self.t[i] = value
        while i > 1:
            i //= 2
            self.t[i] = self.op(self.t[2 * i], self.t[2 * i + 1])

    def query(self, l, r):
        left = right = self.neutral
        l += self.n
        r += self.n
        while l < r:
            if l & 1:
                left = self.op(left, self.t[l])
                l += 1
            if r & 1:
                r -= 1
                right = self.op(self.t[r], right)
            l //= 2
            r //= 2
        return self.op(left, right)


def main():
    data = sys.stdin.read().split()
    # your code here


main()
---solution
import sys


class SegTree:
    def __init__(self, data, op, neutral):
        self.n = len(data)
        self.op = op
        self.neutral = neutral
        self.t = [neutral] * self.n + list(data)
        for i in range(self.n - 1, 0, -1):
            self.t[i] = op(self.t[2 * i], self.t[2 * i + 1])

    def set(self, i, value):
        i += self.n
        self.t[i] = value
        while i > 1:
            i //= 2
            self.t[i] = self.op(self.t[2 * i], self.t[2 * i + 1])

    def query(self, l, r):
        left = right = self.neutral
        l += self.n
        r += self.n
        while l < r:
            if l & 1:
                left = self.op(left, self.t[l])
                l += 1
            if r & 1:
                r -= 1
                right = self.op(self.t[r], right)
            l //= 2
            r //= 2
        return self.op(left, right)


def main():
    data = sys.stdin.read().split()
    n = int(data[0])
    temps = [int(x) for x in data[1:1 + n]]
    low = SegTree(temps, min, float("inf"))
    high = SegTree(temps, max, float("-inf"))
    q = int(data[1 + n])
    pos = 2 + n
    out = []
    for _ in range(q):
        op, x, y = data[pos], int(data[pos + 1]), int(data[pos + 2])
        pos += 3
        if op == "set":
            low.set(x - 1, y)
            high.set(x - 1, y)
        else:
            out.append(high.query(x - 1, y) - low.query(x - 1, y))
    print("\n".join(map(str, out)))


main()
---tests
stdin: 6\n12 9 15 7 11 14\n4\nspread 1 6\nspread 2 3\nset 4 20\nspread 3 5
stdout:
8
6
9
===
stdin: 1\n-5\n3\nspread 1 1\nset 1 8\nspread 1 1
stdout:
0
0
===
stdin: 5\n3 3 3 3 3\n3\nset 5 -2\nspread 1 5\nspread 1 4
stdout:
5
0
---rules
forbid /\b(min|max)\(\s*temps/ Answer with segment trees, not min()/max() over the list.
---hint
Часы с 1, дерево — с 0: час `i` — это индекс `i − 1`, а часы с `l` по `r` включительно — полуинтервал `[l − 1, r)`. При `set` обновите оба дерева.
````

````task
id: alg-ex-8-gcd
title: Общий шаг деталей
---
Детали на ленте имеют длины `lengths`. Напишите `process(lengths, ops)`: операции `("set", i, v)` меняют длину детали `i`, операции `("gcd", l, r)` спрашивают наибольший общий делитель длин `lengths[l:r]` (полуинтервал, индексы с 0, отрезок не пустой). Верните список ответов на вопросы `gcd`. Каждая операция — `O(log n)`: дерево отрезков с `math.gcd`.
---starter
from math import gcd


def process(lengths, ops):
    pass


print(process([12, 18, 24, 9], [("gcd", 0, 3), ("gcd", 0, 4), ("set", 3, 30), ("gcd", 0, 4)]))
print(process([7], [("gcd", 0, 1), ("set", 0, 0), ("gcd", 0, 1)]))
print(process([4, 6, 8, 10, 12], [("gcd", 1, 3), ("gcd", 4, 5), ("set", 2, 9), ("gcd", 1, 3), ("gcd", 0, 5)]))
---solution
from math import gcd


class SegTree:
    def __init__(self, data, op, neutral):
        self.n = len(data)
        self.op = op
        self.neutral = neutral
        self.t = [neutral] * self.n + list(data)
        for i in range(self.n - 1, 0, -1):
            self.t[i] = op(self.t[2 * i], self.t[2 * i + 1])

    def set(self, i, value):
        i += self.n
        self.t[i] = value
        while i > 1:
            i //= 2
            self.t[i] = self.op(self.t[2 * i], self.t[2 * i + 1])

    def query(self, l, r):
        left = right = self.neutral
        l += self.n
        r += self.n
        while l < r:
            if l & 1:
                left = self.op(left, self.t[l])
                l += 1
            if r & 1:
                r -= 1
                right = self.op(self.t[r], right)
            l //= 2
            r //= 2
        return self.op(left, right)


def process(lengths, ops):
    tree = SegTree(lengths, gcd, 0)
    answers = []
    for op, a, b in ops:
        if op == "set":
            tree.set(a, b)
        else:
            answers.append(tree.query(a, b))
    return answers


print(process([12, 18, 24, 9], [("gcd", 0, 3), ("gcd", 0, 4), ("set", 3, 30), ("gcd", 0, 4)]))
print(process([7], [("gcd", 0, 1), ("set", 0, 0), ("gcd", 0, 1)]))
print(process([4, 6, 8, 10, 12], [("gcd", 1, 3), ("gcd", 4, 5), ("set", 2, 9), ("gcd", 1, 3), ("gcd", 0, 5)]))
---tests
stdout:
[6, 3, 6]
[7, 0]
[2, 12, 3, 1]
---hint
Скопируйте класс `SegTree` из урока и создайте `SegTree(lengths, gcd, 0)`: `gcd(0, x) == x`, поэтому 0 — нейтральный элемент.
````
