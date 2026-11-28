---
id: ai-masks
title: Маски, выбор и случайные числа
summary: Сравнения над массивами, булевы маски, подсчёт и выбор элементов, np.where, индексация списком индексов, сортировка, генератор случайных чисел с seed.
---

## Сравнения дают маску

Сравнение массива с числом или другим массивом тоже поэлементное. Результат — массив из `True` и `False`, его называют **маской**:

```python
import numpy as np

temps = np.array([-5.0, 3.0, 12.0, -1.0, 8.0])
frost = temps < 0
print(frost)
print(frost.dtype)
```

## Подсчёт и выбор

`True` при сложении считается единицей, поэтому сумма маски — число подходящих элементов, а среднее — их доля. Маска в квадратных скобках **выбирает** элементы, для которых она `True`:

```python
import numpy as np

temps = np.array([-5.0, 3.0, 12.0, -1.0, 8.0])
frost = temps < 0
print("frosty days:", frost.sum())
print("share:", frost.mean())
print("frosty temps:", temps[frost])
print("warm temps:", temps[temps > 5])
temps[frost] = 0.0          # replace all negatives with zero
print(temps)
```

Условия объединяют операторами `&` (и), `|` (или), `~` (не). Каждое сравнение — **в скобках**: у `&` приоритет выше, чем у `<`.

```python
import numpy as np

x = np.arange(10, dtype=np.int64)
print(x[(x > 2) & (x < 7)])
print(x[(x < 2) | (x > 8)])
print(x[~(x % 2 == 0)])
```

> [!WARNING]
> Слова `and`, `or`, `not` с массивами не работают: они спрашивают «истинен ли массив целиком», и NumPy отвечает ошибкой `ValueError: The truth value of an array with more than one element is ambiguous`. Для масок — только `&`, `|`, `~`.

## np.where: выбор из двух вариантов

`np.where(маска, a, b)` строит новый массив: где маска истинна — значение из `a`, где ложна — из `b`. Это «`if` для каждого элемента»:

```python
import numpy as np

pixels = np.array([12, 200, 90, 160, 255], dtype=np.int64)
binary = np.where(pixels > 128, 255, 0)     # threshold: black or white
print(binary)
print(np.where(pixels > 128))               # with one argument: indices
```

Последняя строка — вариант с одним аргументом: он возвращает **индексы** истинных элементов (кортеж — по массиву индексов на каждое измерение).

## Выбор списком индексов

В квадратных скобках можно передать список или массив индексов — получится массив выбранных элементов в нужном порядке. Это называют *fancy indexing*:

```python
import numpy as np

names = np.array(["cat", "dog", "fox", "owl"])
print(names[[2, 0, 0]])

scores = np.array([0.1, 0.7, 0.2], dtype=np.float64)
order = np.argsort(scores)        # indices that would sort the array
print(order, scores[order])
print(names[np.argsort(-np.array([5, 9, 1, 7], dtype=np.int64))])   # names by score, best first
```

`np.argsort` возвращает **индексы**, расставляющие массив по возрастанию. С их помощью сортируют один массив по значениям другого.

## Случайные числа

Случайные числа нужны везде: начальные веса сети, перемешивание данных, разбиение на обучающую и тестовую части. В NumPy их даёт **генератор** `np.random.default_rng(seed)`. Число `seed` («зерно») задаёт последовательность: с одним и тем же зерном она получится одинаковой при каждом запуске — и в браузере, и на компьютере. Без зерна — каждый раз новой.

```python
import numpy as np

rng = np.random.default_rng(42)
print(rng.integers(1, 7, size=10))       # dice rolls 1..6
print(rng.random(3).round(3))            # uniform in [0, 1)
print(rng.normal(0, 1, size=3).round(3)) # bell curve: mean 0, spread 1
print(rng.permutation(5))                # shuffled 0..4
```

В учебных примерах зерно задано всегда: так результаты можно проверить.

```quiz
? Что даст `np.array([4, 7, 1, 9]) > 5`?
+ `[False  True False  True]`
- `[7 9]`
- `True`
> Сравнение поэлементное, результат — маска.

? Как получить элементы `x`, которые больше 0 и меньше 10?
- `x[x > 0 and x < 10]`
+ `x[(x > 0) & (x < 10)]`
- `x[x > 0 & x < 10]`
> С массивами — оператор `&` и обязательные скобки вокруг сравнений.

? Что вернёт `np.where(np.array([3, 8, 5]) > 4, 1, 0)`?
= [0 1 1]
> Где условие истинно — 1, иначе 0.

? Что делает `np.random.default_rng(42)`?
+ создаёт генератор, который при каждом запуске даёт одну и ту же последовательность
- выдаёт число 42
- создаёт 42 случайных числа
> Зерно делает случайные числа повторяемыми.
```

## Практика

````task
id: ai-ex-1-threshold
title: Порог
---
Превратите строку пикселей в чёрно-белую: в первой строке ввода — порог `t`, во второй — яркости пикселей (0–255). Пиксель ярче `t` (строго больше) становится 255, остальные — 0. Напечатайте результат и вторую строку `white: N` — число белых пикселей. Без циклов.
---starter
import numpy as np

t = int(input())
pixels = np.array(input().split(), dtype=np.int64)
---solution
import numpy as np

t = int(input())
pixels = np.array(input().split(), dtype=np.int64)
binary = np.where(pixels > t, 255, 0)
print(binary)
print("white:", (pixels > t).sum())
---tests
stdin: 128\n12 200 90 160 255 128
stdout:
[  0 255   0 255 255   0]
white: 3
===
stdin: 50\n0 51 50 49 100
stdout:
[  0 255   0   0 255]
white: 2
---rules
forbid /\bfor\b|\bwhile\b/ Use a mask and np.where instead of loops.
---hint
`np.where(pixels > t, 255, 0)`; число истинных элементов маски — её сумма.
````

````task
id: ai-ex-1-top
title: Лучшие результаты
---
В первой строке ввода — имена через пробел, во второй — их баллы (целые). Напечатайте три лучших имени по убыванию балла, каждое на своей строке вместе с баллом: `name score`. Баллы различны.
---starter
import numpy as np

names = np.array(input().split())
scores = np.array(input().split(), dtype=np.int64)
---solution
import numpy as np

names = np.array(input().split())
scores = np.array(input().split(), dtype=np.int64)
best = np.argsort(-scores)[:3]
for name, score in zip(names[best], scores[best]):
    print(name, score)
---tests
stdin: ann bob cid dan eve\n70 95 60 88 91
stdout:
bob 95
eve 91
dan 88
===
stdin: x y z\n1 3 2
stdout:
y 3
z 2
x 1
---rules
require /argsort/ Use np.argsort.
---hint
`np.argsort(-scores)` — индексы по убыванию; первые три — срез `[:3]`.
````
