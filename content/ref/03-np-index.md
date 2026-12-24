---
id: np-index
title: Индексы, маски, виды
group: NumPy
track: ai
summary: Срезы и копии, отбор по условию, номера нужных элементов, скользящее окно.
---

Простые примеры индексов и срезов — в уроке [Индексы, срезы и форма](#/l/ai-indexing), маски — в уроке [Маски, выбор и случайные числа](#/l/ai-masks).

## a.copy, np.shares_memory — вид или копия {#copy}

```python norun
b = a[1:4]            # a view
b = a[1:4].copy()     # a copy
np.shares_memory(a, b)
```

**Срез — это вид**: он смотрит на те же числа, и запись в него меняет исходный массив. Отбор по маске или по списку номеров, наоборот, всегда даёт **копию**. Проверить помогает `np.shares_memory`.

```python
import numpy as np

a = np.arange(6, dtype=np.int64)
view, chosen = a[1:4], a[[1, 2, 3]]
view[0] = 100
chosen[1] = -1
print(a)
print(np.shares_memory(a, view), np.shares_memory(a, chosen))
```

Снимок обрезали срезом и собираетесь менять — сделайте `.copy()`.

## np.where — выбрать из двух по условию {#where}

```python norun
np.where(condition, x, y)
np.where(condition)
```

С тремя аргументами — поэлементный `x if condition else y`. Обе ветви считаются **целиком**, для всех элементов: деление на ноль в «ненужной» ветви всё равно выдаст предупреждение.

С одним аргументом возвращает кортеж номеров, где условие верно; понятнее `np.nonzero`.

```python
import numpy as np

t = np.array([18.5, 25.0, 31.2])
print(np.where(t > 24, "hot", "ok"))
print(np.where(t > 24, 24, t))
print(np.where(t > 24))
```

## np.nonzero, np.flatnonzero, np.argwhere — где не ноль {#nonzero}

```python norun
rows, cols = np.nonzero(mask)
np.flatnonzero(mask)
np.argwhere(mask)
```

- `np.nonzero` — отдельные массивы номеров по осям, годятся для индексации `a[rows, cols]`;
- `np.argwhere` — те же номера парами `(строка, столбец)`, удобно перебирать;
- `np.flatnonzero` — один массив номеров, для одномерных данных.

```python
import numpy as np

mask = np.array([[0, 1, 0], [1, 0, 1]], dtype=bool)
rows, cols = np.nonzero(mask)
print(rows, cols)
print(np.argwhere(mask).tolist())
print(np.flatnonzero(np.array([5, 0, 7, 0])))
```

## np.unravel_index — из сквозного номера в координаты {#unravel}

```python norun
np.unravel_index(index, shape)
```

`a.argmax()` у таблицы возвращает один номер — как если бы её вытянули в строку. `np.unravel_index` переводит его в `(строка, столбец)`.

```python
import numpy as np

a = np.array([[3, 8, 1], [9, 2, 4]], dtype=np.int64)
row, col = np.unravel_index(a.argmax(), a.shape)
print(a.argmax(), "->", int(row), int(col))
```

## np.take_along_axis — взять по найденным номерам {#take}

```python norun
np.take_along_axis(a, indices, axis)
```

Пара к `np.argsort` и `np.argmax` с осью: берёт из каждой строки её собственные номера. У `indices` должно быть столько же осей, сколько у `a`.

```python
import numpy as np

scores = np.array([[0.2, 0.7, 0.1], [0.5, 0.1, 0.4]])
order = np.argsort(-scores, axis=1)
print(order)
print(np.take_along_axis(scores, order, axis=1))
```

## np.lib.stride_tricks.sliding_window_view — скользящее окно {#window}

```python norun
np.lib.stride_tricks.sliding_window_view(x, window_shape, axis=None)
```

Все положения окна сразу, без цикла и без копирования. Новые оси окна добавляются **в конец**. Окон меньше, чем элементов: `n - k + 1`. Так в уроке [Свёртка и фильтры](#/l/ai-convolution) написана свёртка.

```python
import numpy as np

x = np.array([1, 5, 2, 8, 3], dtype=np.int64)
windows = np.lib.stride_tricks.sliding_window_view(x, 3)
print(windows)
print(windows.max(axis=1), windows.mean(axis=1).round(2))
```
