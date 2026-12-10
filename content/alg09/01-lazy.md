---
id: alg-lazy
title: Отложенные изменения в дереве отрезков
summary: Изменение целого отрезка за O(log n) — пометка «прибавить ко всему куску» в узле и проталкивание к детям, только когда туда нужно спуститься; дерево с суммой и максимумом при прибавлении на отрезке; рекурсивный спуск по узлам; проверка стресс-тестом; бронирование с проверкой вместимости.
---

## Изменить сразу отрезок

В дереве отрезков (урок A 8.2) изменение касается одного элемента. Если нужно «прибавить 3 часа работы станку на всех днях с 10-го по 40-й», придётся вызвать `set` тридцать раз — `O(k log n)` на одну операцию, а при отрезках длиной в весь массив это хуже простого списка.

Выход — **отложенные изменения** (lazy propagation). Когда изменение накрывает кусок узла целиком, мы обновляем ответ самого узла и оставляем в нём пометку «всем внутри ещё прибавить `v`», не спускаясь к детям. Дети узнают об этом, только когда к ним действительно придётся спуститься — при следующем изменении или вопросе, который режет этот кусок. Тогда пометку **проталкивают**: передают детям и стирают у родителя.

Каждая операция по-прежнему трогает `O(log n)` узлов: изменение на отрезке устроено так же, как вопрос, — оно останавливается на узлах, которые целиком внутри отрезка.

## Дерево с прибавлением на отрезке

Для отложенных изменений удобнее рекурсивное дерево: узел `node` отвечает за полуинтервал `[lo, hi)`, его дети — `2·node` и `2·node + 1` с половинами `[lo, mid)` и `[mid, hi)`. Узел хранит сразу сумму и максимум своего куска. Прибавление `v` ко всему куску длины `len` меняет сумму на `v · len`, а максимум — на `v`:

```python
class LazyTree:
    """Range add, range sum and range max, O(log n) each."""

    def __init__(self, data):
        self.n = len(data)
        size = 4 * self.n                  # enough nodes for any n
        self.sum = [0] * size
        self.max = [0] * size
        self.add = [0] * size              # pending "add to the whole piece"
        self._build(1, 0, self.n, data)

    def _build(self, node, lo, hi, data):
        if hi - lo == 1:
            self.sum[node] = self.max[node] = data[lo]
            return
        mid = (lo + hi) // 2
        self._build(2 * node, lo, mid, data)
        self._build(2 * node + 1, mid, hi, data)
        self._pull(node)

    def _pull(self, node):
        self.sum[node] = self.sum[2 * node] + self.sum[2 * node + 1]
        self.max[node] = max(self.max[2 * node], self.max[2 * node + 1])

    def _apply(self, node, lo, hi, v):
        """Add v to every element of the piece [lo, hi) of this node."""
        self.sum[node] += v * (hi - lo)
        self.max[node] += v
        self.add[node] += v

    def _push(self, node, lo, hi):
        """Hand the pending addition down to both children."""
        if self.add[node]:
            mid = (lo + hi) // 2
            self._apply(2 * node, lo, mid, self.add[node])
            self._apply(2 * node + 1, mid, hi, self.add[node])
            self.add[node] = 0

    def range_add(self, l, r, v, node=1, lo=0, hi=None):
        """data[i] += v for every i in [l, r)."""
        if hi is None:
            hi = self.n
        if r <= lo or hi <= l:             # no overlap
            return
        if l <= lo and hi <= r:            # the whole piece: mark and stop
            self._apply(node, lo, hi, v)
            return
        self._push(node, lo, hi)
        mid = (lo + hi) // 2
        self.range_add(l, r, v, 2 * node, lo, mid)
        self.range_add(l, r, v, 2 * node + 1, mid, hi)
        self._pull(node)

    def query(self, l, r, node=1, lo=0, hi=None):
        """(sum, max) of data[l:r]; the range must not be empty."""
        if hi is None:
            hi = self.n
        if r <= lo or hi <= l:
            return 0, float("-inf")
        if l <= lo and hi <= r:
            return self.sum[node], self.max[node]
        self._push(node, lo, hi)
        mid = (lo + hi) // 2
        s1, m1 = self.query(l, r, 2 * node, lo, mid)
        s2, m2 = self.query(l, r, 2 * node + 1, mid, hi)
        return s1 + s2, max(m1, m2)


load = LazyTree([0] * 10)                  # machine hours for days 0..9
load.range_add(0, 5, 3)                    # job A: 3 h a day on days 0..4
load.range_add(3, 8, 4)                    # job B: 4 h a day on days 3..7
print(load.query(0, 10))                   # total hours, busiest day
print(load.query(5, 10), load.query(3, 5))
load.range_add(4, 6, -2)                   # job C is cut short
print([load.query(i, i + 1)[0] for i in range(10)])
```

Пока не было вопросов, прибавления лежали пометками в нескольких узлах. Вопрос `query(i, i + 1)` по одному дню спускается до листа и по дороге проталкивает пометки всех узлов над ним.

Список узлов — `4n`: для `n`, не равного степени двойки, рекурсивное деление даёт номера узлов больше `2n`, а `4n` хватает всегда. Глубина рекурсии — `log₂ n`, поэтому предел рекурсии Python (урок 6.6) здесь не мешает.

## Проверка

Отложенные изменения — место, где легко ошибиться: забыть `_push` перед спуском или `_pull` после. Стресс-тест (урок A 7.1) против обычного списка ловит такие ошибки за секунды:

```python
import random


class LazyTree:
    def __init__(self, data):
        self.n = len(data)
        size = 4 * self.n
        self.sum = [0] * size
        self.max = [0] * size
        self.add = [0] * size
        self._build(1, 0, self.n, data)

    def _build(self, node, lo, hi, data):
        if hi - lo == 1:
            self.sum[node] = self.max[node] = data[lo]
            return
        mid = (lo + hi) // 2
        self._build(2 * node, lo, mid, data)
        self._build(2 * node + 1, mid, hi, data)
        self._pull(node)

    def _pull(self, node):
        self.sum[node] = self.sum[2 * node] + self.sum[2 * node + 1]
        self.max[node] = max(self.max[2 * node], self.max[2 * node + 1])

    def _apply(self, node, lo, hi, v):
        self.sum[node] += v * (hi - lo)
        self.max[node] += v
        self.add[node] += v

    def _push(self, node, lo, hi):
        if self.add[node]:
            mid = (lo + hi) // 2
            self._apply(2 * node, lo, mid, self.add[node])
            self._apply(2 * node + 1, mid, hi, self.add[node])
            self.add[node] = 0

    def range_add(self, l, r, v, node=1, lo=0, hi=None):
        if hi is None:
            hi = self.n
        if r <= lo or hi <= l:
            return
        if l <= lo and hi <= r:
            self._apply(node, lo, hi, v)
            return
        self._push(node, lo, hi)
        mid = (lo + hi) // 2
        self.range_add(l, r, v, 2 * node, lo, mid)
        self.range_add(l, r, v, 2 * node + 1, mid, hi)
        self._pull(node)

    def query(self, l, r, node=1, lo=0, hi=None):
        if hi is None:
            hi = self.n
        if r <= lo or hi <= l:
            return 0, float("-inf")
        if l <= lo and hi <= r:
            return self.sum[node], self.max[node]
        self._push(node, lo, hi)
        mid = (lo + hi) // 2
        s1, m1 = self.query(l, r, 2 * node, lo, mid)
        s2, m2 = self.query(l, r, 2 * node + 1, mid, hi)
        return s1 + s2, max(m1, m2)


random.seed(91)
for _ in range(500):
    n = random.randint(1, 11)
    a = [random.randint(-5, 5) for _ in range(n)]
    tree = LazyTree(a)
    for _ in range(8):
        l = random.randrange(n)
        r = random.randint(l + 1, n)
        if random.random() < 0.5:
            v = random.randint(-4, 4)
            tree.range_add(l, r, v)
            for i in range(l, r):
                a[i] += v
        else:
            assert tree.query(l, r) == (sum(a[l:r]), max(a[l:r])), (a, l, r)
print("500 random runs: tree == sum() and max()")
```

Попробуйте убрать вызов `self._push(node, lo, hi)` в `query` — проверка сразу напечатает вход, на котором ответ разошёлся.

## Другие отложенные операции

Тот же приём работает для любой операции над отрезком, если выполнены два условия: ответ узла можно пересчитать по пометке, не спускаясь к детям, и две пометки подряд **складываются в одну**. Для прибавления это `v₁ + v₂`. Для **присваивания** «всем на `[l, r)` поставить `v`» пометка — само значение, новая пометка заменяет старую, а сумма куска становится `v · len`. Если в одном дереве нужны и присваивание, и прибавление, пометка — пара, и порядок их сложения надо продумать.

Когда нужны только «прибавить на отрезке» и «сумма на отрезке», есть и короткий путь — два дерева Фенвика: одно — как в уроке A 8.1 для «прибавить на отрезке, узнать в точке», второе хранит поправку, из которой получается сумма префикса. Но дерево с отложенными изменениями универсальнее: тот же код с другим `_apply` даёт максимум, минимум или присваивание.

```quiz
? Что делает изменение на отрезке, когда отрезок накрывает кусок узла целиком?
+ обновляет ответ узла и оставляет пометку для детей, не спускаясь ниже
- обновляет все листья куска по одному
- перестраивает поддерево узла заново

? Когда пометку проталкивают к детям?
+ перед тем как спуститься в детей при изменении или вопросе, который режет кусок узла
- сразу после каждого изменения
- только при построении дерева

? Как меняются сумма и максимум куска длины len при прибавлении v ко всем его элементам?
+ сумма растёт на v · len, максимум — на v
- обе растут на v
- обе растут на v · len

? Зачем после рекурсивного спуска вызывают _pull(node)?
+ чтобы пересчитать ответ узла по обновлённым детям
- чтобы стереть пометку узла
- чтобы протолкнуть пометку к детям
```

## Практика

````task
id: alg-ex-9-booking
title: Бронирование зала
---
В зале `c` мест. Первая строка — число дней `n` и вместимость `c`, вторая — число заявок `q`, затем `q` строк «`l r`»: группа просит по одному месту на все дни с `l`-го по `r`-й **включительно** (дни нумеруются с 1). Заявки обрабатываются по очереди: если на всех днях отрезка ещё есть свободное место, заявку принимают и печатают `YES`, иначе — `NO` (и ничего не меняют). Каждая заявка — `O(log n)`: дерево отрезков с отложенным прибавлением и максимумом.
---starter
import sys


def main():
    data = sys.stdin.read().split()
    # your code here


main()
---solution
import sys


class LazyMax:
    def __init__(self, n):
        self.n = n
        self.max = [0] * (4 * n)
        self.add = [0] * (4 * n)

    def _apply(self, node, v):
        self.max[node] += v
        self.add[node] += v

    def _push(self, node):
        if self.add[node]:
            self._apply(2 * node, self.add[node])
            self._apply(2 * node + 1, self.add[node])
            self.add[node] = 0

    def range_add(self, l, r, v, node=1, lo=0, hi=None):
        if hi is None:
            hi = self.n
        if r <= lo or hi <= l:
            return
        if l <= lo and hi <= r:
            self._apply(node, v)
            return
        self._push(node)
        mid = (lo + hi) // 2
        self.range_add(l, r, v, 2 * node, lo, mid)
        self.range_add(l, r, v, 2 * node + 1, mid, hi)
        self.max[node] = max(self.max[2 * node], self.max[2 * node + 1])

    def range_max(self, l, r, node=1, lo=0, hi=None):
        if hi is None:
            hi = self.n
        if r <= lo or hi <= l:
            return float("-inf")
        if l <= lo and hi <= r:
            return self.max[node]
        self._push(node)
        mid = (lo + hi) // 2
        return max(self.range_max(l, r, 2 * node, lo, mid),
                   self.range_max(l, r, 2 * node + 1, mid, hi))


def main():
    data = sys.stdin.read().split()
    n, c, q = int(data[0]), int(data[1]), int(data[2])
    tree = LazyMax(n)
    out = []
    for k in range(q):
        l, r = int(data[3 + 2 * k]) - 1, int(data[4 + 2 * k])
        if tree.range_max(l, r) < c:
            tree.range_add(l, r, 1)
            out.append("YES")
        else:
            out.append("NO")
    print("\n".join(out))


main()
---tests
stdin: 5 2\n5\n1 3\n2 4\n3 5\n4 5\n1 1
stdout:
YES
YES
NO
YES
YES
===
stdin: 1 1\n3\n1 1\n1 1\n1 1
stdout:
YES
NO
NO
===
stdin: 6 1\n4\n1 2\n3 6\n2 3\n5 5
stdout:
YES
YES
NO
NO
---hint
Дни с `l` по `r` включительно — полуинтервал `[l − 1, r)`. Узел хранит максимум занятых мест на своём куске и пометку `add`. Заявку принимают, если `range_max(l − 1, r) < c`, и тогда делают `range_add(l − 1, r, 1)`.
````

````task
id: alg-ex-9-range-sum
title: Начисления по отделам
---
Напишите `process(n, ops)`: в начале у `n` сотрудников по 0 баллов. Операция `("add", l, r, v)` начисляет `v` баллов всем с индексами `[l, r)`, операция `("sum", l, r)` спрашивает сумму баллов на `[l, r)` (отрезки не пустые, индексы с 0). Верните список ответов на `sum`. Каждая операция — `O(log n)`: дерево отрезков с отложенным прибавлением.
---starter
def process(n, ops):
    pass


print(process(5, [("add", 0, 5, 2), ("sum", 0, 5), ("add", 1, 3, 10), ("sum", 0, 2), ("sum", 2, 5)]))
print(process(1, [("sum", 0, 1), ("add", 0, 1, -7), ("sum", 0, 1)]))
print(process(8, [("add", 0, 8, 1), ("add", 2, 6, 3), ("add", 5, 8, -1), ("sum", 0, 8), ("sum", 5, 6), ("sum", 6, 8)]))
---solution
class LazySum:
    def __init__(self, n):
        self.n = n
        self.sum = [0] * (4 * n)
        self.add = [0] * (4 * n)

    def _apply(self, node, lo, hi, v):
        self.sum[node] += v * (hi - lo)
        self.add[node] += v

    def _push(self, node, lo, hi):
        if self.add[node]:
            mid = (lo + hi) // 2
            self._apply(2 * node, lo, mid, self.add[node])
            self._apply(2 * node + 1, mid, hi, self.add[node])
            self.add[node] = 0

    def range_add(self, l, r, v, node=1, lo=0, hi=None):
        if hi is None:
            hi = self.n
        if r <= lo or hi <= l:
            return
        if l <= lo and hi <= r:
            self._apply(node, lo, hi, v)
            return
        self._push(node, lo, hi)
        mid = (lo + hi) // 2
        self.range_add(l, r, v, 2 * node, lo, mid)
        self.range_add(l, r, v, 2 * node + 1, mid, hi)
        self.sum[node] = self.sum[2 * node] + self.sum[2 * node + 1]

    def range_sum(self, l, r, node=1, lo=0, hi=None):
        if hi is None:
            hi = self.n
        if r <= lo or hi <= l:
            return 0
        if l <= lo and hi <= r:
            return self.sum[node]
        self._push(node, lo, hi)
        mid = (lo + hi) // 2
        return self.range_sum(l, r, 2 * node, lo, mid) + self.range_sum(l, r, 2 * node + 1, mid, hi)


def process(n, ops):
    tree = LazySum(n)
    answers = []
    for op in ops:
        if op[0] == "add":
            tree.range_add(op[1], op[2], op[3])
        else:
            answers.append(tree.range_sum(op[1], op[2]))
    return answers


print(process(5, [("add", 0, 5, 2), ("sum", 0, 5), ("add", 1, 3, 10), ("sum", 0, 2), ("sum", 2, 5)]))
print(process(1, [("sum", 0, 1), ("add", 0, 1, -7), ("sum", 0, 1)]))
print(process(8, [("add", 0, 8, 1), ("add", 2, 6, 3), ("add", 5, 8, -1), ("sum", 0, 8), ("sum", 5, 6), ("sum", 6, 8)]))
---tests
stdout:
[10, 14, 16]
[0, -7]
[17, 3, 0]
---hint
Узел хранит сумму своего куска `[lo, hi)` и пометку `add`. Прибавление `v` ко всему куску: `sum += v * (hi − lo)`, `add += v`. Перед спуском к детям передайте им пометку и обнулите её у узла.
````
