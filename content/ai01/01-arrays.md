---
id: ai-arrays
title: Массивы NumPy
summary: Зачем нужен NumPy, как создать массив, его форма и тип элементов, поэлементная арифметика и переполнение чисел фиксированного размера.
---

## Зачем NumPy

Нейросеть — это в основном арифметика над большими таблицами чисел: изображение 100×100 — это 10 000 яркостей, слой сети — тысячи весов. Список Python для этого плох: каждый элемент — отдельный объект, и цикл по миллиону чисел идёт медленно.

**NumPy** — библиотека для работы с **массивами**: таблицами чисел одного типа, которые хранятся в памяти подряд, как в Си. Операция над массивом выполняется сразу над всеми элементами, внутри NumPy, без цикла на Python, и в десятки раз быстрее. На NumPy построены OpenCV, scikit-learn, pandas, а тензоры PyTorch устроены так же.

По традиции NumPy импортируют под коротким именем `np`:

```python
import numpy as np

a = np.array([1, 2, 3, 4])
print(a)
print(type(a))
```

Массив печатается без запятых — так его легко отличить от списка.

> [!NOTE]
> При первом запуске примера с NumPy браузер загружает пакет (несколько мегабайт), это занимает пару секунд. Дальше — быстро.

## Действия над всеми элементами

Арифметика с массивом выполняется **поэлементно**:

```python
import numpy as np

prices = np.array([100.0, 250.0, 80.0])
print(prices * 2)           # every element times 2
print(prices + 10)
print(prices * np.array([1, 0.5, 2]))   # element by element
print(prices ** 2)
```

Сравните со списком: для него `*` и `+` значат совсем другое.

```python
import numpy as np

items = [1, 2, 3]
print(items * 2)              # list: repeated
print(np.array(items) * 2)    # array: multiplied
print(items + [10])           # list: joined
print(np.array(items) + 10)   # array: added to every element
```

## Как создать массив

| Функция | Что даёт |
|---|---|
| `np.array(список)` | массив из списка (список списков — двумерный) |
| `np.zeros(n)`, `np.ones(n)` | `n` нулей или единиц |
| `np.full(n, x)` | `n` значений `x` |
| `np.arange(a, b, step)` | как `range`, но массив |
| `np.linspace(a, b, n)` | `n` равномерно расставленных чисел от `a` до `b` включительно |

```python
import numpy as np

print(np.zeros(4))
print(np.full(3, 7.5))
print(np.arange(0, 10, 2))
print(np.linspace(0, 1, 5))
```

## Форма: shape и ndim

Массив может быть **многомерным**. Двумерный массив — таблица: строки и столбцы. Изображение в оттенках серого — двумерный массив, цветное — трёхмерный (высота × ширина × 3 канала).

```python
import numpy as np

table = np.array([[1, 2, 3],
                  [4, 5, 6]])
print(table)
print("shape:", table.shape)   # (rows, columns)
print("ndim:", table.ndim)     # number of dimensions
print("size:", table.size)     # number of elements
print(np.zeros((2, 4)))        # shape is passed as a tuple
```

`shape` — **кортеж** с длиной по каждому измерению: `(2, 3)` — 2 строки, 3 столбца. Форму передают и функциям создания: `np.zeros((2, 4))`.

## Тип элементов: dtype

Все элементы массива — одного типа, он хранится в атрибуте `dtype`. Главные типы:

| dtype | Что хранит | Где встретится |
|---|---|---|
| `float64` | дробное число, 8 байт | вычисления, веса сетей |
| `float32` | дробное число, 4 байта | нейросети (экономия памяти) |
| `int64`, `int32` | целое со знаком, 8 или 4 байта | счётчики, индексы |
| `uint8` | целое от 0 до 255, 1 байт | **пиксели изображений** |
| `bool` | `True`/`False` | маски |

Тип задают параметром `dtype` или меняют методом `astype`:

```python
import numpy as np

a = np.array([1.7, 2.2, 3.9])
print(a.dtype)
print(a.astype(np.int64))           # fraction is cut off, not rounded
pixels = np.array([0, 128, 255], dtype=np.uint8)
print(pixels, pixels.dtype, pixels.itemsize, "byte each")
```

## Числа фиксированного размера переполняются

В отличие от `int` Python, который растёт без ограничений, число в массиве занимает фиксированное число байт. Если результат не помещается, он молча «заворачивается»:

```python
import numpy as np

pixels = np.array([250, 100], dtype=np.uint8)
print(pixels + 10)     # 250 + 10 = 260 does not fit into 0..255
print(260 % 256)
```

`260` не помещается в байт, остаётся `260 − 256 = 4`. С изображениями это частая ошибка: «осветлили» картинку — а белые места стали чёрными. Перед арифметикой пиксели переводят в больший тип: `pixels.astype(np.int64) + 10`.

> [!WARNING]
> Тип целых чисел **по умолчанию** зависит от компьютера: в 64-битной Windows и Linux `np.array([1, 2])` получает `int64`, а в браузере (32-битный WebAssembly) — `int32`, который переполняется уже на 2 147 483 647. Поэтому, когда целые числа могут быть большими, указывайте тип явно: `dtype=np.int64`. В примерах учебника так и сделано.

```quiz
? Что напечатает `print(np.array([1, 2, 3]) * 2)`?
- `[1, 2, 3, 1, 2, 3]`
+ `[2 4 6]`
- `[1 2 3 1 2 3]`
> Арифметика с массивом поэлементная: каждый элемент умножается на 2.

? Какая форма у массива `np.zeros((3, 5))`?
= (3, 5)
> 3 строки по 5 элементов.

? Какой dtype обычно у пикселей изображения?
- float64
+ uint8
- int64
- bool
> Яркость пикселя — целое от 0 до 255, ровно один байт: `uint8`.

? Что получится: `np.array([200], dtype=np.uint8) + 100`?
- `[300]`
- `[255]`
+ `[44]`
> 300 не помещается в байт: 300 − 256 = 44.

? Почему NumPy быстрее списков?
+ элементы одного типа хранятся подряд, а операции выполняются внутри NumPy без цикла Python
- NumPy использует видеокарту
- списки Python хранят числа в виде строк
> Видеокарту использует PyTorch, а не NumPy. Скорость NumPy — от плотного хранения и встроенных циклов на Си.
```

## Практика

````task
id: ai-ex-1-celsius
title: Перевод температур
---
В первой строке ввода — температуры в градусах Цельсия через пробел. Переведите их в градусы Фаренгейта по формуле `F = C × 9 / 5 + 32` **одной операцией над массивом**, без цикла, и напечатайте массив.

Например, для ввода `0 100 -40` вывод: `[ 32. 212. -40.]`.
---starter
import numpy as np

celsius = np.array(input().split(), dtype=np.float64)
# your code here
---solution
import numpy as np

celsius = np.array(input().split(), dtype=np.float64)
fahrenheit = celsius * 9 / 5 + 32
print(fahrenheit)
---tests
stdin: 0 100 -40
stdout:
[ 32. 212. -40.]
===
stdin: 36.6 20 -10.5
stdout:
[97.88 68.   13.1 ]
---rules
forbid /\bfor\b|\bwhile\b/ Do it without a loop: one operation on the whole array.
---hint
`input().split()` даёт список строк, `np.array(…, dtype=np.float64)` превращает его в массив чисел. Формула пишется над всем массивом сразу.
````

````task
id: ai-ex-1-shape
title: Таблица нулей
---
В строке ввода — два целых числа: число строк и число столбцов. Создайте массив нулей типа `uint8` такой формы и напечатайте:

1. сам массив;
2. строку `shape: …` с его формой;
3. строку `bytes: …` с размером массива в байтах (атрибут `nbytes`).
---starter
import numpy as np

rows, cols = map(int, input().split())
---solution
import numpy as np

rows, cols = map(int, input().split())
image = np.zeros((rows, cols), dtype=np.uint8)
print(image)
print("shape:", image.shape)
print("bytes:", image.nbytes)
---tests
stdin: 2 3
stdout:
[[0 0 0]
 [0 0 0]]
shape: (2, 3)
bytes: 6
===
stdin: 4 5
stdout:
[[0 0 0 0 0]
 [0 0 0 0 0]
 [0 0 0 0 0]
 [0 0 0 0 0]]
shape: (4, 5)
bytes: 20
---hint
Форма передаётся кортежем: `np.zeros((rows, cols), dtype=np.uint8)`.
````
