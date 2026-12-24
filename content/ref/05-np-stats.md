---
id: np-stats
title: Итоги, сортировка, подсчёт
group: NumPy
track: ai
summary: Сумма и среднее по осям, наибольшее и его номер, медиана и квантили, сортировка, подсчёт повторов, гистограмма.
---

Функции этого раздела сворачивают массив. Без `axis` — весь в одно число; `axis=0` идёт **вниз по строкам** и оставляет по числу на столбец, `axis=1` — по числу на строку. Названная ось исчезает из формы. Чтобы она осталась с длиной 1 (для broadcasting), добавьте `keepdims=True`.

## np.sum, np.mean, np.prod — сумма, среднее, произведение {#sum}

```python norun
a.sum(axis=None, keepdims=False)
np.mean(a, axis=None)
```

Есть и как методы: `a.sum()`, `a.mean()`. Среднее пустого массива — `nan` с предупреждением.

```python
import numpy as np

marks = np.array([[5, 3, 4], [2, 5, 5]], dtype=np.int64)
print(marks.sum(), marks.sum(axis=0), marks.sum(axis=1))
print(marks.mean(axis=1))
print(marks - marks.mean(axis=1, keepdims=True))
```

## np.std, np.var — разброс {#std}

```python norun
np.std(a, axis=None, ddof=0)
```

Стандартное отклонение и дисперсия. По умолчанию делят на `n`. Если данные — **выборка**, по которой судят обо всех, делят на `n − 1`: `ddof=1`. `statistics.stdev` и pandas делают это по умолчанию, поэтому их ответы отличаются.

```python
import numpy as np

x = np.array([49.9, 50.1, 50.0, 50.2])
print(np.std(x).round(4), np.std(x, ddof=1).round(4))
```

## np.max, np.min, np.argmax, np.argmin — крайние значения и их номера {#argmax}

```python norun
a.max(axis=None)
a.argmax(axis=None)
```

`argmax` возвращает **номер**, при равных — первый. У таблицы без `axis` номер сквозной, его раскладывает `np.unravel_index`. Большее из двух массивов — это другая функция, `np.maximum`.

```python
import numpy as np

p = np.array([[0.1, 0.7, 0.2], [0.6, 0.3, 0.1]])
print(p.max(axis=1), p.argmax(axis=1))
print(p.max(), int(p.argmax()))
```

## np.median, np.percentile, np.quantile — середина и доли {#median}

```python norun
np.median(a, axis=None)
np.percentile(a, 95)
np.quantile(a, 0.95)
```

Медиана почти не замечает выбросов — в отличие от среднего. `np.percentile` принимает проценты (0–100), `np.quantile` — доли (0–1); в остальном одно и то же. Между соседними числами берётся промежуточное значение.

```python
import numpy as np

x = np.array([10, 11, 9, 10, 500])
print(x.mean(), np.median(x))
print(np.quantile(x, [0.25, 0.75]), np.percentile(x, 25))
```

## np.any, np.all, np.count_nonzero — есть ли, все ли, сколько {#any}

Для условий: `(a > 5).any()`, `(a > 5).all()`. Количество `True` считает и `mask.sum()`, потому что `True` — это 1. Писать `if a > 5:` для массива нельзя: будет `ValueError`, потому что неясно, «хоть один» или «все».

```python
import numpy as np

a = np.array([3, 8, 6])
print((a > 5).any(), (a > 5).all(), np.count_nonzero(a > 5))
try:
    if a > 5:
        print("never printed")
except ValueError as error:
    print("ValueError:", str(error)[:55])
```

## np.sort, np.argsort — сортировка и порядок {#sort}

```python norun
np.sort(a, axis=-1)
np.argsort(a, axis=-1, kind=None)
```

`np.sort` возвращает отсортированную **копию**, а метод `a.sort()` сортирует на месте и возвращает `None`. `np.argsort` даёт номера в порядке возрастания: ими переставляют другие массивы. По убыванию — `np.argsort(-a)`. Чтобы равные сохранили порядок, укажите `kind="stable"`.

```python
import numpy as np

names = np.array(["bolt", "nut", "washer"])
price = np.array([7.5, 2.0, 0.5])
order = np.argsort(price)
print(order, names[order])
print(names[np.argsort(-price)][:2], np.sort(price)[::-1])
```

## np.searchsorted — куда вставить {#searchsorted}

```python norun
np.searchsorted(a, v, side="left")
```

Двоичный поиск в **отсортированном** массиве сразу для многих значений: номер, на который надо вставить `v`, чтобы порядок сохранился. При равных `left` — перед ними, `right` — после. Удобно раскладывать числа по диапазонам.

```python
import numpy as np

limits = np.array([60, 75, 90])             # marks: below 60, 60-74, 75-89, 90 and more
print(np.searchsorted(limits, [59, 60, 89, 100], side="right"))
```

## np.unique, np.bincount — разные значения и сколько их {#unique}

```python norun
np.unique(a, return_counts=False)
np.bincount(x, minlength=0)
```

`np.unique` сортирует и убирает повторы, с `return_counts=True` — ещё и считает. `np.bincount` быстрее, но только для **неотрицательных целых**: ячейка `i` — сколько раз встретилось `i`; `minlength` не даёт потерять нулевые ячейки в конце.

```python
import numpy as np

digits = np.array([3, 1, 3, 3, 0], dtype=np.int64)
values, counts = np.unique(digits, return_counts=True)
print(values, counts)
print(np.bincount(digits, minlength=6))
```

## np.histogram — сколько чисел в каждом промежутке {#histogram}

```python norun
counts, edges = np.histogram(a, bins=10, range=None)
```

Границ на одну больше, чем столбцов. Правая граница не входит в промежуток — кроме последнего. Числа вне `range` не считаются.

```python
import numpy as np

counts, edges = np.histogram([1, 2, 2, 3, 9, 10], bins=3, range=(1, 10))
print(counts, edges)
```
