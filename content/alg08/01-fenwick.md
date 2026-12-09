---
id: alg-fenwick
title: Дерево Фенвика
summary: Сумма на отрезке, когда массив меняется — дерево Фенвика за O(log n) на изменение и на вопрос; младший единичный бит i & -i; какие отрезки хранит каждая ячейка; прибавление на отрезке и значение в точке через разностный массив; подсчёт инверсий со сжатием координат.
---

## Когда префиксных сумм мало

Префиксные суммы (урок A 7.2) отвечают на вопрос «сумма с `l` по `r`» за `O(1)`, но только пока массив не меняется. Если между вопросами приходят изменения «к `a[i]` прибавить `v`», каждое изменение сдвигает все `pref[j]` при `j > i` — это `O(n)` на изменение. При `n = q = 200 000` вперемешку с изменениями получаем те же 4 · 10¹⁰ шагов.

Нужна структура, где **и изменение, и вопрос** стоят `O(log n)`. Самая короткая такая структура — **дерево Фенвика** (Fenwick tree, или binary indexed tree): один список и два цикла по пять строк.

## Младший бит

Ячейки дерева нумеруются с 1. Ячейка `i` хранит сумму **отрезка, который кончается на `i`**, а длина отрезка — младший единичный бит числа `i`. Его даёт выражение `i & -i`: в дополнительном коде `-i` — это инвертированное `i` плюс один, и общим у них остаётся только младшая единица.

```python
for i in range(1, 13):
    low = i & -i
    print(f"{i:2} {i:04b}  low bit {low:2}  covers a[{i - low}:{i}]")
```

Ячейка 8 хранит сумму первых восьми элементов, ячейка 12 — четырёх элементов `a[8:12]`, нечётные ячейки — по одному элементу.

**Сумма первых `i` элементов** собирается прыжками влево: взять ячейку `i`, отнять от `i` её длину `i & -i` и продолжить, пока `i > 0`. Например, 11 = 8 + 2 + 1: ячейки 11, 10 и 8 хранят `a[10:11]`, `a[8:10]` и `a[0:8]`. Каждый прыжок стирает одну единицу в двоичной записи, поэтому прыжков не больше, чем единиц в `i`:

```python
n = 10**6
print("most jumps for n = 10**6:", max(i.bit_count() for i in range(1, n + 1)))
```

**Изменение `a[i]`** надо внести во все ячейки, чьи отрезки содержат `i`. Их находят прыжками вправо: `i += i & -i`. Каждый прыжок переносит младшую единицу на разряд выше, так что их тоже не больше `log₂ n + 1`.

## Класс Fenwick

Снаружи индексы с 0, как у списков Python, внутри — с 1. Метод `prefix(i)` возвращает сумму `a[0] + … + a[i-1]`, то есть первых `i` элементов. Сумма полуинтервала `[l, r)` — `prefix(r) − prefix(l)`, как у префиксных сумм:

```python
class Fenwick:
    """Sums on a changing list: add and prefix in O(log n)."""

    def __init__(self, n):
        self.n = n
        self.tree = [0] * (n + 1)          # tree[0] is unused: cells start at 1

    def add(self, i, delta):
        """a[i] += delta (i counts from 0)."""
        i += 1
        while i <= self.n:
            self.tree[i] += delta
            i += i & -i                    # next cell whose segment contains i

    def prefix(self, i):
        """Sum of the first i elements: a[0] + ... + a[i-1]."""
        total = 0
        while i > 0:
            total += self.tree[i]
            i -= i & -i                    # jump to the segment on the left
        return total

    def range_sum(self, l, r):
        """Sum of a[l:r]."""
        return self.prefix(r) - self.prefix(l)


stock = [5, 3, 7, 9, 6, 4, 1, 2]           # boxes on each shelf
fw = Fenwick(len(stock))
for i, v in enumerate(stock):
    fw.add(i, v)

print(fw.range_sum(0, 8), fw.range_sum(2, 5), fw.range_sum(7, 8))
fw.add(3, -9)                              # shelf 3 is emptied
stock[3] -= 9
print(fw.range_sum(0, 8), fw.range_sum(2, 5))
print(fw.tree)
assert all(fw.range_sum(l, r) == sum(stock[l:r]) for l in range(9) for r in range(l, 9))
print("all ranges match sum()")
```

Последняя проверка сравнивает дерево с медленным `sum` на **всех** отрезках — это маленький стресс-тест (урок A 7.1). `print(fw.tree)` показывает, что дерево хранит не сами числа: в `tree[8]` — сумма всего склада, в `tree[4]` — первых четырёх полок.

Заполнение через `add` стоит `O(n log n)`; этого почти всегда хватает. Дерево Фенвика умеет только то, у чего есть **обратная операция**: сумму на `[l, r)` получают вычитанием двух префиксов. Для минимума вычитания нет — для него нужно дерево отрезков (урок A 8.2).

## Прибавить на отрезке, узнать в точке

Обратная задача: операции «прибавить `v` всем элементам `[l, r)`» и вопросы «чему сейчас равен `a[i]`». Это разностный массив (урок A 7.2), только с изменениями вперемешку с вопросами. Отметки `d[l] += v`, `d[r] -= v` кладут в дерево Фенвика, а значение `a[i]` — сумма `d[0] + … + d[i]`, то есть `prefix(i + 1)`:

```python
class Fenwick:
    def __init__(self, n):
        self.n = n
        self.tree = [0] * (n + 1)

    def add(self, i, delta):
        i += 1
        while i <= self.n:
            self.tree[i] += delta
            i += i & -i

    def prefix(self, i):
        total = 0
        while i > 0:
            total += self.tree[i]
            i -= i & -i
        return total


n = 10
bonus = Fenwick(n + 1)                     # one extra cell for the mark at r = n


def add_range(l, r, v):
    bonus.add(l, v)
    bonus.add(r, -v)


add_range(2, 6, 100)
add_range(0, 3, 50)
print([bonus.prefix(i + 1) for i in range(n)])
add_range(5, 10, -30)
print([bonus.prefix(i + 1) for i in range(n)])
```

## Инверсии

**Инверсия** — пара позиций `i < j`, где `a[i] > a[j]`. Число инверсий показывает, насколько список «не отсортирован»: столько обменов соседей сделала бы сортировка пузырьком (урок A 2.2). Перебор пар — `O(n²)`.

С деревом Фенвика идём **справа налево** и для каждого `x` спрашиваем: сколько уже встреченных (стоящих правее) чисел меньше `x`? Дерево считает, сколько раз встретилось каждое значение, а вопрос — префиксная сумма. Значения бывают огромными или отрицательными, поэтому сначала их **сжимают**: заменяют номером в отсортированном списке различных значений:

```python
import random


class Fenwick:
    def __init__(self, n):
        self.n = n
        self.tree = [0] * (n + 1)

    def add(self, i, delta):
        i += 1
        while i <= self.n:
            self.tree[i] += delta
            i += i & -i

    def prefix(self, i):
        total = 0
        while i > 0:
            total += self.tree[i]
            i -= i & -i
        return total


def inversions(a):
    rank = {v: k for k, v in enumerate(sorted(set(a)))}   # value -> 0, 1, 2, ...
    seen = Fenwick(len(rank))
    count = 0
    for x in reversed(a):
        count += seen.prefix(rank[x])      # smaller values already met on the right
        seen.add(rank[x], 1)
    return count


def inversions_slow(a):
    return sum(1 for i in range(len(a)) for j in range(i + 1, len(a)) if a[i] > a[j])


print(inversions([3, 1, 2]), inversions([1, 2, 3]), inversions([3, 2, 1]))
print(inversions([10**9, -5, 7, 7, 0]))

random.seed(8)
for _ in range(300):
    a = [random.randint(-3, 3) for _ in range(random.randint(0, 8))]
    assert inversions(a) == inversions_slow(a), a
print("300 random lists: same answers")
```

Равные числа инверсию не образуют: `prefix(rank[x])` считает только значения со строго меньшим номером. Сжатие стоит `O(n log n)` из-за сортировки, проход — тоже `O(n log n)`.

```quiz
? Что даёт выражение i & -i?
+ младший единичный бит числа i — длину отрезка, который хранит ячейка i
- старший бит числа i
- число i без младшего бита

? Сколько ячеек дерева Фенвика складывает prefix(i)?
+ столько, сколько единиц в двоичной записи i — не больше log₂ n + 1
- ровно i
- всегда одну

? Почему дерево Фенвика не годится для минимума на отрезке?
+ минимум отрезка [l, r) нельзя получить из двух префиксов: у минимума нет обратной операции, как вычитание у суммы
- минимум нельзя хранить в списке
- дерево Фенвика работает только с положительными числами

? Зачем при подсчёте инверсий сжимают значения?
+ чтобы номера ячеек дерева были от 0 до числа разных значений, даже если сами числа огромные или отрицательные
- чтобы отсортировать список
- чтобы равные числа считались инверсией
```

## Практика

````task
id: alg-ex-8-warehouse
title: Склад с изменениями
---
Первая строка — число полок `n`, вторая — сколько коробок на каждой полке. Третья — число операций `q`, затем `q` строк:

- `add i v` — на полку `i` положили `v` коробок (`v` может быть отрицательным — забрали);
- `sum l r` — сколько коробок на полках с `l`-й по `r`-ю **включительно**.

Полки нумеруются с 1. На каждую операцию `sum` напечатайте ответ отдельной строкой. Используйте дерево Фенвика: `sum()` по срезу на каждый вопрос слишком медленный.
---starter
import sys


class Fenwick:
    def __init__(self, n):
        self.n = n
        self.tree = [0] * (n + 1)

    def add(self, i, delta):
        pass

    def prefix(self, i):
        pass


def main():
    data = sys.stdin.read().split()
    # your code here


main()
---solution
import sys


class Fenwick:
    def __init__(self, n):
        self.n = n
        self.tree = [0] * (n + 1)

    def add(self, i, delta):
        i += 1
        while i <= self.n:
            self.tree[i] += delta
            i += i & -i

    def prefix(self, i):
        total = 0
        while i > 0:
            total += self.tree[i]
            i -= i & -i
        return total


def main():
    data = sys.stdin.read().split()
    n = int(data[0])
    fw = Fenwick(n)
    for i in range(n):
        fw.add(i, int(data[1 + i]))
    q = int(data[1 + n])
    pos = 2 + n
    out = []
    for _ in range(q):
        op, x, y = data[pos], int(data[pos + 1]), int(data[pos + 2])
        pos += 3
        if op == "add":
            fw.add(x - 1, y)
        else:
            out.append(fw.prefix(y) - fw.prefix(x - 1))
    print("\n".join(map(str, out)))


main()
---tests
stdin: 5\n4 0 2 7 1\n5\nsum 1 5\nadd 3 5\nsum 2 3\nadd 4 -7\nsum 1 5
stdout:
14
7
12
===
stdin: 1\n10\n3\nsum 1 1\nadd 1 -10\nsum 1 1
stdout:
10
0
===
stdin: 6\n1 1 1 1 1 1\n4\nadd 6 9\nsum 6 6\nsum 1 6\nsum 3 4
stdout:
10
15
2
---rules
forbid /\bsum\(/ Answer with the Fenwick tree, not sum().
---hint
Полки с 1, а дерево — с 0: `add i v` — это `fw.add(i - 1, v)`. Сумма полок с `l` по `r` включительно — первые `r` полок минус первые `l − 1`: `fw.prefix(r) - fw.prefix(l - 1)`.
````

````task
id: alg-ex-8-inversions
title: Беспорядок в очереди
---
Напишите `count_inversions(a)` — число пар `i < j`, где `a[i] > a[j]`, за `O(n log n)`: сжатие значений и дерево Фенвика, проход справа налево. Числа могут быть огромными, отрицательными и повторяться; равные числа инверсию не образуют.
---starter
class Fenwick:
    def __init__(self, n):
        self.n = n
        self.tree = [0] * (n + 1)

    def add(self, i, delta):
        i += 1
        while i <= self.n:
            self.tree[i] += delta
            i += i & -i

    def prefix(self, i):
        total = 0
        while i > 0:
            total += self.tree[i]
            i -= i & -i
        return total


def count_inversions(a):
    pass


print(count_inversions([2, 4, 1, 3, 5]))
print(count_inversions([5, 4, 3, 2, 1]))
print(count_inversions([]))
print(count_inversions([7, 7, 7]))
print(count_inversions([10**12, -10**12, 0, 10**12]))
print(count_inversions(list(range(2000, 0, -1))))
---solution
class Fenwick:
    def __init__(self, n):
        self.n = n
        self.tree = [0] * (n + 1)

    def add(self, i, delta):
        i += 1
        while i <= self.n:
            self.tree[i] += delta
            i += i & -i

    def prefix(self, i):
        total = 0
        while i > 0:
            total += self.tree[i]
            i -= i & -i
        return total


def count_inversions(a):
    rank = {v: k for k, v in enumerate(sorted(set(a)))}
    seen = Fenwick(len(rank))
    count = 0
    for x in reversed(a):
        count += seen.prefix(rank[x])
        seen.add(rank[x], 1)
    return count


print(count_inversions([2, 4, 1, 3, 5]))
print(count_inversions([5, 4, 3, 2, 1]))
print(count_inversions([]))
print(count_inversions([7, 7, 7]))
print(count_inversions([10**12, -10**12, 0, 10**12]))
print(count_inversions(list(range(2000, 0, -1))))
---tests
stdout:
3
10
0
0
2
1999000
---hint
`rank = {v: k for k, v in enumerate(sorted(set(a)))}` — номера значений. Идите по `reversed(a)`: сначала прибавьте к ответу `seen.prefix(rank[x])` (сколько меньших чисел уже было правее), потом отметьте `x`: `seen.add(rank[x], 1)`.
````
