---
id: np-shape
title: Форма и соединение
group: NumPy
track: ai
summary: Узнать и изменить форму, добавить и убрать оси, склеить, разрезать, дополнить и повернуть.
---

Форма — кортеж длин по осям. Ось 0 — строки, ось 1 — столбцы, у цветного снимка ось 2 — каналы. Почти все функции здесь не копируют числа, а возвращают **вид** на те же данные, если это возможно (см. `np.shares_memory`).

## a.shape, a.ndim, a.size — сколько чисел и как они лежат {#size}

- `a.shape` — кортеж длин осей;
- `a.ndim` — число осей;
- `a.size` — число элементов; `len(a)` — только длина **первой** оси.

```python
import numpy as np

photo = np.zeros((480, 640, 3), dtype=np.uint8)
print(photo.shape, photo.ndim, photo.size, len(photo))
height, width = photo.shape[:2]
print(f"{width} x {height}")
```

## np.reshape, a.reshape, a.ravel, a.flatten — другая форма тех же чисел {#reshape}

```python norun
a.reshape(rows, cols)
a.reshape(-1, cols)
```

Число элементов должно совпасть, иначе `ValueError`. Одну длину можно заменить на `-1` — NumPy посчитает её сам. Числа берутся построчно.

`a.ravel()` вытягивает массив в одну ось без копии, `a.flatten()` — всегда копией.

```python
import numpy as np

a = np.arange(12, dtype=np.int64)
b = a.reshape(3, -1)
print(b)
b[0, 0] = 99                       # a view: a changes too
print(a[0], b.ravel()[:4])
```

> [!WARNING]
> `reshape` не поворачивает таблицу: `a.reshape(4, 3)` вместо `a.T` перемешает строки и столбцы.

## np.transpose, a.T, np.swapaxes, np.moveaxis — переставить оси {#transpose}

```python norun
a.T
a.transpose(2, 0, 1)
np.moveaxis(a, source, destination)
```

`a.T` меняет порядок осей на обратный: у матрицы строки становятся столбцами. Для трёх и более осей порядок указывают явно. Обычный случай — снимок `(высота, ширина, каналы)` для PyTorch нужен как `(каналы, высота, ширина)`.

```python
import numpy as np

m = np.array([[1, 2, 3], [4, 5, 6]], dtype=np.int64)
print(m.T)
photo = np.zeros((480, 640, 3))
print(photo.transpose(2, 0, 1).shape, np.moveaxis(photo, -1, 0).shape)
```

У одномерного массива `.T` ничего не делает: оси всего одна. Столбец получают через `v[:, None]`.

## np.newaxis, np.expand_dims, np.squeeze — добавить или убрать ось длины 1 {#newaxis}

```python norun
v[:, np.newaxis]
np.expand_dims(a, axis)
np.squeeze(a, axis=None)
```

`np.newaxis` — это просто `None`. Лишняя ось нужна для broadcasting и для функций, которые ждут «пачку» из одного элемента. `np.squeeze` убирает оси длины 1.

```python
import numpy as np

v = np.array([1, 2, 3], dtype=np.int64)
print(v[:, None].shape, v[None].shape)
print(v[:, None] * v)                          # a multiplication table
print(np.squeeze(np.zeros((1, 5, 1))).shape)
```

## np.concatenate, np.vstack, np.hstack — склеить вдоль оси {#concatenate}

```python norun
np.concatenate([a, b], axis=0)
```

Массивы передаются **списком**. Склеивает вдоль существующей оси; остальные длины должны совпадать. `np.vstack` — друг под другом, `np.hstack` — рядом.

В цикле не склеивайте: каждый раз всё копируется заново. Собирайте куски в список и склейте один раз.

```python
import numpy as np

a = np.array([[1, 2], [3, 4]], dtype=np.int64)
b = np.array([[5, 6]], dtype=np.int64)
print(np.concatenate([a, b], axis=0))
print(np.hstack([a, a * 10]))
```

## np.stack, np.column_stack — сложить стопкой, с новой осью {#stack}

```python norun
np.stack([a, b], axis=0)
```

В отличие от `np.concatenate` создаёт **новую** ось: три снимка `(h, w)` дают `(3, h, w)`. `np.column_stack` превращает векторы в столбцы таблицы.

```python
import numpy as np

frames = [np.full((2, 2), t, dtype=np.int64) for t in (3, 9, 4)]
movie = np.stack(frames)
print(movie.shape, np.median(movie, axis=0).tolist())
print(np.column_stack([[1, 2], [10, 20]]))
```

## np.split, np.array_split — разрезать на части {#split}

```python norun
np.split(a, parts_or_indices, axis=0)
np.array_split(a, parts, axis=0)
```

Число — на сколько равных частей; список — номера, **перед** которыми резать. `np.split` требует деления нацело, `np.array_split` допускает части разной длины.

```python
import numpy as np

a = np.arange(7, dtype=np.int64)
print([p.tolist() for p in np.array_split(a, 3)])
train, check, test = np.split(a, [4, 5])
print(train, check, test)
```

## np.pad — дополнить по краям {#pad}

```python norun
np.pad(a, pad_width, mode="constant", constant_values=0)
```

`pad_width`: одно число — со всех сторон; `((сверху, снизу), (слева, справа))` — отдельно по осям. Режимы: `constant` — числом, `edge` — крайним значением, `reflect` — отражением.

```python
import numpy as np

a = np.array([[1, 2], [3, 4]], dtype=np.int64)
print(np.pad(a, 1))
print(np.pad(a, ((0, 0), (1, 2)), mode="edge"))
```

## np.flip, np.rot90, np.roll — отразить, повернуть, сдвинуть по кругу {#flip}

```python norun
np.flip(a, axis=None)
np.rot90(a, k=1)
np.roll(a, shift, axis=None)
```

`np.rot90` поворачивает **против** часовой стрелки `k` раз. `np.roll` сдвигает, а вышедшее за край возвращает с другой стороны; без `axis` массив сдвигается как одна длинная строка.

```python
import numpy as np

a = np.array([[1, 2, 3], [4, 5, 6]], dtype=np.int64)
print(np.flip(a, axis=1).tolist())
print(np.rot90(a).tolist())
print(np.roll(a, 1, axis=1).tolist(), np.roll(a, 1).tolist())
```

## np.tile, np.repeat — повторить {#tile}

```python norun
np.tile(a, reps)
np.repeat(a, repeats, axis=None)
```

`np.tile` повторяет массив целиком, как плитку; `np.repeat` — каждый элемент подряд. Часто повторять не нужно вовсе: broadcasting сделает это без лишней памяти.

```python
import numpy as np

a = np.array([1, 2, 3], dtype=np.int64)
print(np.tile(a, 2), np.repeat(a, 2))
print(np.repeat(a, [3, 0, 1]))
```
