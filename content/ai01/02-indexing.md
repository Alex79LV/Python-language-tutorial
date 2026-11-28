---
id: ai-indexing
title: Индексы, срезы и форма
summary: Доступ к элементам и частям массива, двумерные срезы, представления и копии, изменение формы, склейка массивов.
---

## Индексы

Индексы в NumPy работают как в списках: с нуля, отрицательные считают с конца. В двумерном массиве индексы строки и столбца пишут **через запятую** в одних скобках:

```python
import numpy as np

a = np.array([10, 20, 30, 40, 50])
print(a[0], a[-1])

grid = np.array([[1, 2, 3],
                 [4, 5, 6],
                 [7, 8, 9]])
print(grid[1, 2])      # row 1, column 2
print(grid[-1, 0])     # last row, first column
grid[0, 0] = 100       # arrays can be changed
print(grid)
```

Запись `grid[1][2]` тоже работает, но медленнее: сначала создаётся строка, потом из неё берётся элемент. Пишите `grid[1, 2]`.

## Срезы

Срез `начало:конец:шаг` — тоже как у списков, конец не входит. В двумерном массиве срез задаётся по каждому измерению; одиночное `:` значит «всё»:

```python
import numpy as np

a = np.arange(10, dtype=np.int64)
print(a[2:5])
print(a[::3])
print(a[::-1])

grid = np.arange(1, 13, dtype=np.int64).reshape(3, 4)
print(grid)
print(grid[0])         # first row
print(grid[:, 1])      # second column
print(grid[:2, 1:3])   # rows 0-1, columns 1-2
```

Для изображений это главный инструмент: `image[10:50, 20:80]` — вырезать прямоугольник, `image[::2, ::2]` — уменьшить вдвое.

## Срез — это представление, а не копия

Срез списка — новый список. Срез массива — **представление** (*view*): окно в тот же кусок памяти. Если изменить представление, изменится и исходный массив:

```python
import numpy as np

a = np.zeros((3, 4), dtype=np.int64)
corner = a[:2, :2]
corner[:, :] = 7          # writes into a itself
print(a)

safe = a[:2, :2].copy()   # an independent copy
safe[:, :] = 1
print(a[0, 0], safe[0, 0])
```

Так NumPy экономит память и время. Нужна независимая часть — вызывайте `.copy()`.

Срезу можно присвоить сразу всё значение — так рисуют прямоугольник на картинке:

```python
import numpy as np

canvas = np.zeros((5, 8), dtype=np.uint8)
canvas[1:4, 2:6] = 1
print(canvas)
```

## Изменение формы

`reshape` раскладывает те же элементы в другую форму; число элементов должно совпасть. Вместо одного размера можно написать `-1`: NumPy вычислит его сам.

```python
import numpy as np

a = np.arange(12, dtype=np.int64)
print(a.reshape(3, 4))
print(a.reshape(2, -1))     # -1: "as many as needed" (6)
print(a.reshape(3, 4).T)    # .T transposes: rows become columns
print(a.reshape(3, 4).ravel())   # back to one dimension
```

```python error="ValueError"
import numpy as np

a = np.arange(12, dtype=np.int64)
print(a.reshape(5, 2))      # 12 elements do not fit into 5 x 2
```

В нейросетях `reshape` встречается постоянно: картинку 8×8 «вытягивают» в вектор из 64 чисел, чтобы подать на вход сети.

## Склейка массивов

```python
import numpy as np

a = np.array([1, 2, 3], dtype=np.int64)
b = np.array([4, 5, 6], dtype=np.int64)
print(np.concatenate([a, b]))   # one long array
print(np.stack([a, b]))         # a new axis: 2 rows
print(np.vstack([a, b]))        # rows on top of each other
print(np.hstack([a, b]))        # side by side
```

```quiz
? Что даёт `grid[:, 0]` для двумерного массива?
- первую строку
+ первый столбец
- первый элемент
> `:` — все строки, `0` — нулевой столбец.

? Изменится ли `a`, если выполнить `b = a[1:3]` и затем `b[0] = 99`?
+ да: срез — представление тех же данных
- нет: срез — копия
- будет ошибка
> Чтобы получить копию, нужен `a[1:3].copy()`.

? Какую форму даст `np.arange(24).reshape(4, -1)`?
= (4, 6)
> 24 элемента на 4 строки — по 6 в каждой.

? Чем `np.stack([a, b])` отличается от `np.concatenate([a, b])` для двух массивов из 3 элементов?
+ `stack` даёт массив формы (2, 3), `concatenate` — (6,)
- ничем
- `stack` складывает элементы попарно
> `stack` добавляет новое измерение, `concatenate` склеивает вдоль существующего.
```

## Практика

````task
id: ai-ex-1-crop
title: Вырезать фрагмент
---
Программа строит «картинку» 6×6 с числами от 0 до 35 (по строкам). В строке ввода — четыре числа: `top bottom left right`. Напечатайте фрагмент: строки с `top` до `bottom` и столбцы с `left` до `right` (концы не входят, как в срезах).
---starter
import numpy as np

image = np.arange(36, dtype=np.int64).reshape(6, 6)
top, bottom, left, right = map(int, input().split())
---solution
import numpy as np

image = np.arange(36, dtype=np.int64).reshape(6, 6)
top, bottom, left, right = map(int, input().split())
print(image[top:bottom, left:right])
---tests
stdin: 1 3 2 5
stdout:
[[ 8  9 10]
 [14 15 16]]
===
stdin: 0 6 0 1
stdout:
[[ 0]
 [ 6]
 [12]
 [18]
 [24]
 [30]]
---rules
forbid /\bfor\b/ Use one slice instead of loops.
---hint
Срез по двум измерениям: `image[top:bottom, left:right]`.
````

````task
id: ai-ex-1-flatten
title: Картинка в вектор и обратно
---
На вход сети картинку подают «вытянутой» в одну строку. В первой строке ввода — ширина `w`, во второй — `h × w` чисел через пробел (картинка по строкам). Напечатайте:

1. картинку в виде двумерного массива формы `(h, w)` (число строк `h` вычислите сами — через `-1`);
2. её транспонированную версию (строки становятся столбцами).
---starter
import numpy as np

w = int(input())
pixels = np.array(input().split(), dtype=np.int64)
---solution
import numpy as np

w = int(input())
pixels = np.array(input().split(), dtype=np.int64)
image = pixels.reshape(-1, w)
print(image)
print(image.T)
---tests
stdin: 3\n1 2 3 4 5 6
stdout:
[[1 2 3]
 [4 5 6]]
[[1 4]
 [2 5]
 [3 6]]
===
stdin: 2\n0 255 255 0 9 9 7 7
stdout:
[[  0 255]
 [255   0]
 [  9   9]
 [  7   7]]
[[  0 255   9   7]
 [255   0   9   7]]
---hint
`reshape(-1, w)`: столбцов `w`, строк — сколько получится.
````
