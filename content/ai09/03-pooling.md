---
id: ai-pooling
title: Пулинг
summary: Максимум по окну 2 × 2 уменьшает карту вдвое; пулинг через reshape; устойчивость к маленьким сдвигам; средний пулинг и глобальный пулинг.
---

## Максимум по окну

После свёртки карта признаков того же размера, что и картинка, а нужен ответ «есть ли на снимке кошка». Размер уменьшают **пулингом** (*pooling*): карту делят на окна, обычно 2 × 2 без перекрытия, и из каждого окна берут **максимум**. Карта становится вдвое меньше по каждой стороне, а сильный отклик признака сохраняется — неважно, в каком из четырёх пикселей окна он был.

У пулинга **нет весов**: это фиксированная операция. Для окон 2 × 2 без перекрытия хватает `reshape`: разбить оси высоты и ширины на пары и взять максимум по ним:

```python
import numpy as np

fmap = np.array([[1, 3, 2, 0],
                 [4, 6, 1, 1],
                 [0, 2, 9, 5],
                 [1, 1, 7, 8]])
h, w = fmap.shape
blocks = fmap.reshape(h // 2, 2, w // 2, 2)            # axes: block row, row in block, block col, col in block
print("max pooling:\n", blocks.max(axis=(1, 3)))
print("average pooling:\n", blocks.mean(axis=(1, 3)))
```

Для пачки карт `(N, C, H, W)` то же самое: `x.reshape(N, C, H // 2, 2, W // 2, 2).max(axis=(3, 5))`. **Средний пулинг** берёт среднее вместо максимума; максимальный в свёрточных сетях встречается чаще: он отвечает на вопрос «был ли признак где-то в окне».

## Устойчивость к сдвигу

Свёртка **эквивариантна** сдвигу: сдвинули картинку на пиксель — карта признаков сдвинулась на тот же пиксель. Пулинг добавляет немного **инвариантности**: если признак сдвинулся внутри своего окна, результат пулинга не изменился.

```python
import numpy as np


def max_pool(x):
    h, w = x.shape
    return x.reshape(h // 2, 2, w // 2, 2).max(axis=(1, 3))


fmap = np.zeros((6, 6), dtype=np.int64)
fmap[2, 2] = 9                                         # a strong response of some feature
for shift in (0, 1, 2):
    moved = np.roll(fmap, shift, axis=1)               # the same feature, shifted right
    pooled = max_pool(moved)
    row, col = np.argwhere(pooled == 9)[0]
    print(f"shift {shift}: feature at column {2 + shift}, after pooling at block column {col}")
```

Сдвиг на 1 пиксель внутри окна — после пулинга ничего не изменилось; сдвиг на 2 пикселя — признак перешёл в соседнее окно. Каждый пулинг удваивает «допуск» к сдвигам, поэтому в глубокой сети с несколькими пулингами ответ всё меньше зависит от точного положения объекта.

## Глобальный пулинг

Если взять максимум или среднее по **всей** карте, от неё остаётся одно число: «насколько сильно признак есть на картинке вообще». Это **глобальный пулинг** (*global average pooling*). Многие современные сети заканчиваются так: свёртки → глобальный средний пулинг → полносвязный слой на `F` чисел. Такая сеть принимает картинки любого размера.

```python
import numpy as np

rng = np.random.default_rng(0)
maps = rng.random((2, 4, 6, 6))                        # 2 images, 4 feature maps 6 x 6
print("max pooled:", maps.reshape(2, 4, 3, 2, 3, 2).max(axis=(3, 5)).shape)
print("global average:", maps.mean(axis=(2, 3)).shape)
print(maps.mean(axis=(2, 3)).round(3))
```

```quiz
? Сколько весов у слоя максимального пулинга 2 × 2?
= 0
> Это фиксированная операция.

? Какого размера станет карта 16 × 16 после пулинга 2 × 2 с шагом 2?
+ 8 × 8
- 16 × 16
- 4 × 4
> Каждая сторона уменьшается вдвое.

? Что значит, что свёртка эквивариантна сдвигу?
+ сдвиг картинки сдвигает карту признаков так же
- сдвиг картинки не меняет карту признаков
- свёртка сама сдвигает картинку
> Инвариантность (неизменность) добавляют пулинг и обучение.

? Что остаётся от карты после глобального среднего пулинга?
+ одно число — среднее по всей карте
- карта вдвое меньше
- максимум каждой строки
> От формы (N, C, H, W) остаётся (N, C).
```

## Практика

````task
id: ai-ex-9-pool
title: Пулинг с окном и шагом
---
В первой строке ввода — `H W size stride mode` (`mode` — `max` или `avg`), далее `H` строк карты (целые). Окна `size × size` идут с шагом `stride` (окна, не поместившиеся целиком, отбрасываются). Напечатайте результат строками через пробел (`avg` — с 2 знаками) и последней строкой `shape h w`.
---starter
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

H, W, size, stride, mode = input().split()
H, W, size, stride = int(H), int(W), int(size), int(stride)
fmap = np.array([input().split() for _ in range(H)], dtype=np.int64)
---solution
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

H, W, size, stride, mode = input().split()
H, W, size, stride = int(H), int(W), int(size), int(stride)
fmap = np.array([input().split() for _ in range(H)], dtype=np.int64)
windows = sliding_window_view(fmap, (size, size))[::stride, ::stride]
out = windows.max(axis=(2, 3)) if mode == "max" else windows.mean(axis=(2, 3)).round(2)
for row in out:
    print(*row.tolist())
print("shape", *out.shape)
---tests
stdin: 4 4 2 2 max\n1 3 2 0\n4 6 1 1\n0 2 9 5\n1 1 7 8
stdout:
6 2
2 9
shape 2 2
===
stdin: 3 5 3 2 avg\n1 2 3 4 5\n6 7 8 9 10\n11 12 13 14 15
stdout:
7.0 9.0
shape 1 2
===
stdin: 4 4 3 1 max\n1 0 0 0\n0 0 0 0\n0 0 5 0\n0 0 0 0
stdout:
5 5
5 5
shape 2 2
---hint
Окна с шагом — как у свёртки: `sliding_window_view(…)[::stride, ::stride]`; потом максимум или среднее по двум последним осям.
````

````task
id: ai-ex-9-shift-pool
title: Где признак после пулинга
---
В строке ввода — размер карты `n` (чётный), строка `r` и столбец `c` единственного ненулевого пикселя и число пулингов `p`. Примените `p` раз максимальный пулинг 2 × 2 (без перекрытия) и напечатайте для каждого шага `after pooling i: size s, feature at (R, C)` — размер карты и положение ненулевого значения. Затем — сколько разных столбцов исходной карты в той же строке `r` дают **тот же** итоговый столбец: `same result for K columns`.
---starter
import numpy as np

n, r, c, p = map(int, input().split())
---solution
import numpy as np

n, r, c, p = map(int, input().split())


def pool_position(r, c, p):
    fmap = np.zeros((n, n), dtype=np.int64)
    fmap[r, c] = 1
    steps = []
    for _ in range(p):
        h = fmap.shape[0]
        fmap = fmap.reshape(h // 2, 2, h // 2, 2).max(axis=(1, 3))
        rr, cc = np.argwhere(fmap == 1)[0]
        steps.append((fmap.shape[0], int(rr), int(cc)))
    return steps


steps = pool_position(r, c, p)
for i, (size, rr, cc) in enumerate(steps, start=1):
    print(f"after pooling {i}: size {size}, feature at ({rr}, {cc})")
final = steps[-1][2]
print("same result for", sum(pool_position(r, col, p)[-1][2] == final for col in range(n)), "columns")
---tests
stdin: 8 3 5 1
stdout:
after pooling 1: size 4, feature at (1, 2)
same result for 2 columns
===
stdin: 16 7 9 3
stdout:
after pooling 1: size 8, feature at (3, 4)
after pooling 2: size 4, feature at (1, 2)
after pooling 3: size 2, feature at (0, 1)
same result for 8 columns
---hint
После `p` пулингов признак «размазан» по окну `2^p` пикселей: все столбцы этого окна дают один результат.
````
