---
id: ai-channels
title: Каналы и фильтры
summary: Тензор (пачка, каналы, высота, ширина); свёртка по нескольким каналам; много фильтров — много карт признаков; свёртка 1 × 1; число параметров свёрточного слоя.
---

## Четыре оси

Цветной снимок — три **канала** (урок 3.2). В сети картинки идут пачками, и данные хранят в массиве с четырьмя осями: `(N, C, H, W)` — номер примера, канал, строка, столбец. Такой порядок принят в PyTorch (часть 10).

Свёрточный слой берёт `C` входных каналов и выдаёт `F` выходных. У каждого из `F` **фильтров** — ядро на **все** входные каналы сразу, форма `(C, k, k)`: в каждом месте фильтр смотрит на окно `k × k` во всех каналах и складывает всё в одно число. Значит, веса слоя — массив `(F, C, k, k)` и ещё `F` сдвигов. Выход — `F` **карт признаков** (*feature maps*), каждая показывает, где на картинке нашёлся «свой» узор.

```python
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def conv_layer(x, W, b, pad=0):
    """x: (N, C, H, W), W: (F, C, k, k), b: (F,) -> (N, F, H', W')."""
    k = W.shape[2]
    xp = np.pad(x, ((0, 0), (0, 0), (pad, pad), (pad, pad)))
    windows = sliding_window_view(xp, (k, k), axis=(2, 3))        # (N, C, H', W', k, k)
    return np.einsum("nchwij,fcij->nfhw", windows, W) + b[None, :, None, None]


rng = np.random.default_rng(0)
x = rng.random((2, 3, 6, 6))                 # 2 colour images 6 x 6
W = rng.normal(size=(4, 3, 3, 3))            # 4 filters, each sees all 3 channels through 3 x 3
b = np.zeros(4)
out = conv_layer(x, W, b, pad=1)
print("input", x.shape, "-> output", out.shape)
print("parameters:", W.size + b.size)

manual = sum((x[0, c, 0:3, 0:3] * W[2, c]).sum() for c in range(3))     # filter 2 at position (1, 1)
print("one value by hand:", round(float(manual), 6), " from the layer:", round(float(out[0, 2, 1, 1]), 6))
```

`einsum("nchwij,fcij->nfhw")` читается так: для каждого примера `n`, фильтра `f` и места `(h, w)` перемножить окно и ядро и сложить по каналам `c` и по окну `i, j`.

## Фильтры на настоящем снимке

Зададим руками два фильтра для цветного снимка: «краснота» — красный канал минус среднее зелёного и синего (ядро 1 × 1), и вертикальные границы — Собель, одинаковый во всех каналах:

```python
import numpy as np
import matplotlib.pyplot as plt
import cv2
from numpy.lib.stride_tricks import sliding_window_view


def conv_layer(x, W, b, pad=0):
    k = W.shape[2]
    xp = np.pad(x, ((0, 0), (0, 0), (pad, pad), (pad, pad)))
    windows = sliding_window_view(xp, (k, k), axis=(2, 3))
    return np.einsum("nchwij,fcij->nfhw", windows, W) + b[None, :, None, None]


rgb = cv2.cvtColor(cv2.imread("china.png"), cv2.COLOR_BGR2RGB)
small = cv2.resize(rgb, (160, 107), interpolation=cv2.INTER_AREA)
x = (small.astype(np.float64) / 255).transpose(2, 0, 1)[None]        # (1, 3, 107, 160)
print("input tensor:", x.shape)

redness = np.zeros((1, 3, 1, 1))
redness[0, :, 0, 0] = [1.0, -0.5, -0.5]                              # R - (G + B) / 2
sobel = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float64)
edges = np.stack([sobel / 3] * 3)[None]                              # the same kernel on all 3 channels

red_map = np.maximum(0, conv_layer(x, redness, np.zeros(1))[0, 0])
edge_map = np.abs(conv_layer(x, edges, np.zeros(1), pad=1)[0, 0])
print("red map:", red_map.shape, " edge map:", edge_map.shape)

fig, axes = plt.subplots(1, 3, figsize=(12, 2.8))
for ax, image, title in zip(axes, (small, red_map, edge_map), ("input", "filter 1: redness (1x1)", "filter 2: vertical edges")):
    ax.imshow(image, cmap="gray")
    ax.set_title(title)
    ax.axis("off")
plt.show()
```

Красные колонны дворца ярко горят на первой карте, вертикальные края — на второй. Обученная сеть сама находит десятки таких фильтров. Фильтр **1 × 1** не смотрит на соседей — он только смешивает каналы в каждом пикселе; в больших сетях им меняют число каналов (например, 256 → 64) почти даром.

## Сколько весов

| Слой | Параметры |
|---|---|
| свёрточный `C → F`, ядро `k × k` | `F · C · k · k + F` |
| полносвязный `n_in → n_out` | `n_in · n_out + n_out` |

Число весов свёрточного слоя **не зависит от размера картинки**: тот же слой работает и на 8 × 8, и на 1000 × 1000.

```python
def conv_params(c, f, k):
    return f * c * k * k + f


def dense_params(n_in, n_out):
    return n_in * n_out + n_out


print("conv 3 -> 64, 3x3          :", conv_params(3, 64, 3))
print("dense 224*224*3 -> 64      :", dense_params(224 * 224 * 3, 64))
print("conv 64 -> 64, 3x3         :", conv_params(64, 64, 3))
print("conv 256 -> 64, 1x1        :", conv_params(256, 64, 1))
```

Для одного и того же выхода в 64 признака свёртка тратит две тысячи весов, а полносвязный слой — почти десять миллионов.

```quiz
? Какой формы веса свёрточного слоя с 16 входными каналами, 32 фильтрами и ядром 3 × 3?
+ (32, 16, 3, 3)
- (16, 32, 3, 3)
- (32, 3, 3)
> (F, C, k, k): у каждого фильтра ядро на все входные каналы.

? Сколько карт признаков выдаёт слой с F фильтрами?
+ F
- столько, сколько входных каналов
- одну
> Каждый фильтр даёт свою карту.

? Что делает свёртка 1 × 1?
+ смешивает каналы в каждом пикселе, не глядя на соседей
- размывает картинку
- ничего, она бесполезна
> Ей меняют число каналов.

? Сколько параметров у слоя 3 → 8 с ядром 3 × 3 и сдвигами?
= 224
> 8·3·3·3 + 8.
```

## Практика

````task
id: ai-ex-9-params
title: Посчитать параметры сети
---
В первой строке ввода — число слоёв `m`. Далее `m` строк: `conv C F k` (свёрточный: входные каналы, фильтры, ядро) или `dense N M` (полносвязный). Для каждого слоя напечатайте его описание как во вводе, двоеточие и число параметров со сдвигами; последней строкой — `total T`.
---starter
m = int(input())
---solution
m = int(input())
total = 0
for _ in range(m):
    parts = input().split()
    if parts[0] == "conv":
        c, f, k = map(int, parts[1:])
        count = f * c * k * k + f
    else:
        n, out = map(int, parts[1:])
        count = n * out + out
    total += count
    print(" ".join(parts) + ":", count)
print("total", total)
---tests
stdin: 3\nconv 1 16 3\nconv 16 32 3\ndense 512 10
stdout:
conv 1 16 3: 160
conv 16 32 3: 4640
dense 512 10: 5130
total 9930
===
stdin: 2\nconv 3 64 7\ndense 4096 1000
stdout:
conv 3 64 7: 9472
dense 4096 1000: 4097000
total 4106472
---hint
Свёрточный: `F·C·k·k + F`; полносвязный: `N·M + M`.
````

````task
id: ai-ex-9-multichannel
title: Свёртка по каналам
---
В первой строке ввода — `C H W F k` (каналы, размер картинки, число фильтров, ядро). Далее `C·H` строк картинки: сначала `H` строк канала 0, затем канала 1 и т. д. (по `W` целых). Затем `F·C·k` строк ядер: для фильтра 0 — `k` строк по каналу 0, `k` строк по каналу 1…, затем фильтр 1. Сдвиги нулевые, отступа нет. Напечатайте каждую карту признаков: строку `map f` и её строки (целые через пробел).
---starter
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

C, H, W, F, k = map(int, input().split())
x = np.array([input().split() for _ in range(C * H)], dtype=np.int64).reshape(C, H, W)
kernels = np.array([input().split() for _ in range(F * C * k)], dtype=np.int64).reshape(F, C, k, k)
---solution
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

C, H, W, F, k = map(int, input().split())
x = np.array([input().split() for _ in range(C * H)], dtype=np.int64).reshape(C, H, W)
kernels = np.array([input().split() for _ in range(F * C * k)], dtype=np.int64).reshape(F, C, k, k)
windows = sliding_window_view(x, (k, k), axis=(1, 2))          # (C, H', W', k, k)
maps = np.einsum("chwij,fcij->fhw", windows, kernels)
for f, m in enumerate(maps):
    print("map", f)
    for row in m:
        print(*row.tolist())
---tests
stdin: 2 3 3 1 2\n1 2 3\n4 5 6\n7 8 9\n1 1 1\n1 1 1\n1 1 1\n1 0\n0 0\n0 0\n0 1
stdout:
map 0
2 3
5 6
===
stdin: 1 3 4 2 2\n1 2 3 4\n5 6 7 8\n9 10 11 12\n1 1\n1 1\n1 -1\n1 -1
stdout:
map 0
14 18 22
30 34 38
map 1
-2 -2 -2
-2 -2 -2
---hint
Окна по двум последним осям: `sliding_window_view(x, (k, k), axis=(1, 2))`; сумма по каналам и окну — в `einsum`.
````
