---
id: ai-edges
title: Градиенты и границы
summary: Граница как резкий перепад яркости; разности соседних пикселей; оператор Собеля по x и y; величина и направление градиента; карта границ порогом.
---

## Граница — это перепад

Для зрения важнее всего **границы**: контуры предметов, края теней, буквы. На границе яркость резко меняется. Скорость изменения — это производная (часть 2), а для картинки — **градиент**: две частные производные, по горизонтали и по вертикали. Пиксели дискретны, поэтому производную заменяют **разностью соседей**:

```python
import numpy as np

row = np.array([10, 10, 10, 10, 200, 200, 200], dtype=np.int64)    # a dark-to-bright step
print(np.diff(row))                       # differences of neighbours: big where the edge is
print("edge between pixels", np.argmax(np.abs(np.diff(row))), "and", np.argmax(np.abs(np.diff(row))) + 1)
```

## Оператор Собеля

Простая разность чувствительна к шуму. **Оператор Собеля** — свёртка с ядром, которое берёт разность «справа минус слева» и одновременно слегка сглаживает по вертикали (центральная строка с весом 2). Для вертикального направления ядро повёрнуто:

```text
Gx = [[-1, 0, 1],      Gy = [[-1, -2, -1],
      [-2, 0, 2],            [ 0,  0,  0],
      [-1, 0, 1]]            [ 1,  2,  1]]
```

`Gx` откликается на **вертикальные** границы (перепад слева направо), `Gy` — на **горизонтальные**. По двум компонентам считают **величину** градиента `√(gx² + gy²)` — силу границы — и **направление** `atan2(gy, gx)`.

```python
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

def convolve(img, k):
    p = k.shape[0] // 2
    return np.einsum("ijkl,kl->ij", sliding_window_view(np.pad(img, p, mode="edge"), k.shape), k)

GX = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float64)
GY = GX.T

square = np.zeros((7, 7))
square[2:5, 2:5] = 100                     # a bright square on a dark background
gx, gy = convolve(square, GX), convolve(square, GY)
print("gx:\n", gx.astype(np.int64))
print("magnitude:\n", np.hypot(gx, gy).round(0).astype(np.int64))
```

У левого края квадрата `gx` положителен (тёмное → светлое вправо), у правого — отрицателен. Величина градиента рисует контур квадрата.

## Карта границ на снимке

```python
import numpy as np
import matplotlib.pyplot as plt
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image

def convolve(img, k):
    p = k.shape[0] // 2
    return np.einsum("ijkl,kl->ij", sliding_window_view(np.pad(img, p, mode="edge"), k.shape), k)

GX = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float64)
gray = np.asarray(Image.open("china.png").convert("L")).astype(np.float64)

gx, gy = convolve(gray, GX), convolve(gray, GX.T)
magnitude = np.hypot(gx, gy)
edges = magnitude > 150                         # a threshold: strong edges only
print(f"max magnitude {magnitude.max():.1f}, edge pixels: {edges.mean():.3f} of the image")

fig, axes = plt.subplots(2, 2, figsize=(10, 6.8))
for ax, image, title in zip(axes.ravel(), (np.abs(gx), np.abs(gy), magnitude, edges),
                            ("|gx|: vertical edges", "|gy|: horizontal edges", "magnitude", "magnitude > 150")):
    ax.imshow(image, cmap="gray")
    ax.set_title(title)
    ax.axis("off")
plt.show()
```

Порог отделяет сильные границы от слабых. Граница получается «толстой» и разорванной там, где перепад слабее порога. Алгоритм **Кэнни** (часть 4, `cv2.Canny`) улучшает это: сначала сглаживает шум, затем оставляет только самые сильные точки поперёк границы (утончение) и соединяет их двумя порогами.

> [!TIP]
> Перед поиском границ снимок обычно слегка размывают гауссовым фильтром: иначе шум тоже даёт «перепады» и карта границ становится зернистой.

```quiz
? Что показывает величина градиента яркости в пикселе?
+ насколько резко меняется яркость рядом с пикселем — силу границы
- яркость пикселя
- цвет пикселя
> Большая величина — резкий перепад, то есть граница.

? На какие границы откликается ядро Собеля `Gx`?
+ на вертикальные: перепад слева направо
- на горизонтальные
- на углы
> Gx — производная по горизонтали.

? Чему равна величина градиента при gx = 3, gy = 4?
= 5
= 5.0
> √(9 + 16) = 5.

? Зачем перед поиском границ размывают снимок?
+ чтобы шум не давал ложных перепадов
- чтобы границы стали толще
- чтобы снимок стал меньше
> Сглаживание гасит мелкие случайные перепады.
```

## Практика

````task
id: ai-ex-3-sobel
title: Оператор Собеля
---
В первой строке ввода — размеры картинки `h w`, далее `h` строк по `w` чисел. Посчитайте `gx` и `gy` оператором Собеля (ядра из урока) с дополнением повторением краёв и напечатайте величину градиента `√(gx² + gy²)`, округлённую до целого (`np.round(…).astype(np.int64)`). Последней строкой — `max M at (i, j)`: наибольшая величина и её позиция (первая, если таких несколько).
---starter
import numpy as np

h, w = map(int, input().split())
image = np.array([input().split() for _ in range(h)], dtype=np.float64)
GX = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float64)
GY = GX.T
---solution
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

h, w = map(int, input().split())
image = np.array([input().split() for _ in range(h)], dtype=np.float64)
GX = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float64)
GY = GX.T
windows = sliding_window_view(np.pad(image, 1, mode="edge"), (3, 3))
gx = (windows * GX).sum(axis=(2, 3))
gy = (windows * GY).sum(axis=(2, 3))
mag = np.round(np.hypot(gx, gy)).astype(np.int64)
print(mag)
i, j = np.unravel_index(mag.argmax(), mag.shape)
print(f"max {mag.max()} at ({i}, {j})")
---tests
stdin: 4 4\n0 0 10 10\n0 0 10 10\n0 0 10 10\n0 0 10 10
stdout:
[[ 0 40 40  0]
 [ 0 40 40  0]
 [ 0 40 40  0]
 [ 0 40 40  0]]
max 40 at (0, 1)
===
stdin: 3 4\n0 0 0 0\n0 50 50 0\n0 0 0 0
stdout:
[[ 71 158 158  71]
 [100 100 100 100]
 [ 71 158 158  71]]
max 158 at (0, 1)
---hint
Окна всех пикселей — `sliding_window_view` по дополненной картинке; `gx` — сумма произведений окон на `GX`. Номер наибольшего элемента двумерного массива — `np.unravel_index(m.argmax(), m.shape)`.
````

````task
id: ai-ex-3-edge-share
title: Сколько на снимке границ
---
Загрузите `flower.png` в оттенках серого (`Image.open(…).convert("L")`, тип `float64`). В строке ввода — порог `t`. Посчитайте величину градиента Собеля (дополнение повторением краёв) и напечатайте долю пикселей, где она больше `t`, с 4 знаками: `edges share`. Второй строкой — `max M` — наибольшую величину (1 знак).
---starter
import numpy as np
from PIL import Image

gray = np.asarray(Image.open("flower.png").convert("L")).astype(np.float64)
t = float(input())
---solution
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image

gray = np.asarray(Image.open("flower.png").convert("L")).astype(np.float64)
t = float(input())
GX = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float64)
windows = sliding_window_view(np.pad(gray, 1, mode="edge"), (3, 3))
gx = np.einsum("ijkl,kl->ij", windows, GX)
gy = np.einsum("ijkl,kl->ij", windows, GX.T)
mag = np.hypot(gx, gy)
print("edges", round(float((mag > t).mean()), 4))
print("max", round(float(mag.max()), 1))
---tests
stdin: 150
stdout:
edges 0.0442
max 766.7
===
stdin: 50
stdout:
edges 0.1244
max 766.7
---rules
forbid /for \w+ in range\((gray|h|len)/ Compute the gradient with array operations, not a loop over pixels.
---hint
Как в примере урока: свёртка ядрами `GX` и `GX.T`, затем `np.hypot`; доля — `(mag > t).mean()`.
````
