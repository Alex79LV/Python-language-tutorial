---
id: ai-convolution
title: Свёртка и фильтры
summary: Скользящее окно и ядро, своя функция свёртки двумя способами, края изображения, размытие средним и по Гауссу, повышение резкости.
---

## Скользящее окно

Многие операции с изображением считают новый пиксель по его **окрестности**: окну 3 × 3, 5 × 5 вокруг него. Окно скользит по снимку, и в каждом положении элементы окна умножаются на числа **ядра** (*kernel*, фильтр) и складываются. Эта операция называется **свёрткой**. Именно её выполняют свёрточные слои нейросетей (часть 9) — только там числа ядра не задают вручную, а сеть подбирает их сама.

Начнём с маленькой «картинки» 5 × 5 и ядра 3 × 3, которое усредняет окрестность:

```python
import numpy as np

image = np.array([[0, 0, 0, 0, 0],
                  [0, 9, 9, 9, 0],
                  [0, 9, 9, 9, 0],
                  [0, 9, 9, 9, 0],
                  [0, 0, 0, 0, 0]], dtype=np.float64)
kernel = np.ones((3, 3)) / 9            # box blur: the mean of the 3 x 3 window

def convolve(img, k):
    """Output pixel (i, j) = sum of the window under the kernel; the window must fit inside."""
    kh, kw = k.shape
    out = np.zeros((img.shape[0] - kh + 1, img.shape[1] - kw + 1))
    for i in range(out.shape[0]):
        for j in range(out.shape[1]):
            out[i, j] = np.sum(img[i:i + kh, j:j + kw] * k)
    return out

print(convolve(image, kernel).round(2))
```

Окно 3 × 3 помещается в картинку 5 × 5 только в 3 × 3 положениях, поэтому результат меньше исходника.

> [!NOTE]
> В математике свёртка ещё «переворачивает» ядро; в обработке изображений и нейросетях обычно считают без переворота (это называется *взаимной корреляцией*, но все говорят «свёртка»). Для симметричных ядер — размытие, Гаусс — разницы нет.

## Края: дополнение

Чтобы результат был того же размера, картинку **дополняют** (*padding*) рамкой: нулями или повторением крайних пикселей. `np.pad` делает и то, и другое:

```python
import numpy as np

a = np.array([[1, 2], [3, 4]])
print(np.pad(a, 1))                       # zeros around
print(np.pad(a, 1, mode="edge"))          # repeat the edge pixels
```

## Свёртка без цикла по пикселям

Цикл по каждому пикселю снимка 640 × 427 в Python медленный — 270 тысяч повторов. NumPy умеет показать **все окна сразу**: `sliding_window_view` возвращает массив окон формы `(строки, столбцы, kh, kw)` без копирования данных. Остаётся умножить на ядро и сложить по двум последним осям:

```python
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

def convolve(img, k):
    """Same-size output: the image is padded by repeating its edge pixels."""
    ph, pw = k.shape[0] // 2, k.shape[1] // 2
    padded = np.pad(img, ((ph, ph), (pw, pw)), mode="edge")
    windows = sliding_window_view(padded, k.shape)          # shape (h, w, kh, kw)
    return np.einsum("ijkl,kl->ij", windows, k)             # sum(window * kernel) for every pixel

image = np.arange(25, dtype=np.float64).reshape(5, 5)
print(convolve(image, np.ones((3, 3)) / 9).round(2))
```

`np.einsum("ijkl,kl->ij", …)` — короткая запись «для каждого `i, j` сложить произведения по `k, l`». То же можно написать как `(windows * k).sum(axis=(2, 3))`.

## Размытие и резкость на снимке

Ядра задают, что делает фильтр:

| Ядро | Действие |
|---|---|
| все элементы `1/n²` | размытие средним (*box blur*) |
| гауссово: большие веса в центре, малые по краям | мягкое размытие, без «квадратных» артефактов |
| `[[0,−1,0],[−1,5,−1],[0,−1,0]]` | повышение резкости: центр усилен, соседи вычтены |

Гауссово ядро строят по формуле колокола из части 2 и нормируют так, чтобы сумма весов была 1 (иначе снимок станет светлее или темнее):

```python
import numpy as np
import matplotlib.pyplot as plt
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image

def convolve(img, k):
    ph, pw = k.shape[0] // 2, k.shape[1] // 2
    padded = np.pad(img, ((ph, ph), (pw, pw)), mode="edge")
    return np.einsum("ijkl,kl->ij", sliding_window_view(padded, k.shape), k)

def gaussian_kernel(size, sigma):
    ax = np.arange(size) - size // 2
    g = np.exp(-ax ** 2 / (2 * sigma ** 2))
    k = np.outer(g, g)                      # 2D bell = product of two 1D bells
    return k / k.sum()

gray = np.asarray(Image.open("china.png").convert("L")).astype(np.float64)[60:260, 150:450]
results = {
    "original": gray,
    "box 7x7": convolve(gray, np.ones((7, 7)) / 49),
    "gauss 7x7": convolve(gray, gaussian_kernel(7, 2.0)),
    "sharpen": np.clip(convolve(gray, np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], dtype=np.float64)), 0, 255),
}
print(gaussian_kernel(3, 1.0).round(3))
fig, axes = plt.subplots(1, 4, figsize=(12, 2.6))
for ax, (title, picture) in zip(axes, results.items()):
    ax.imshow(picture, cmap="gray", vmin=0, vmax=255)
    ax.set_title(title)
    ax.axis("off")
plt.show()
```

В OpenCV это готовые функции: `cv2.blur`, `cv2.GaussianBlur`, `cv2.filter2D` (часть 4). Свою свёртку мы написали, чтобы видеть, что внутри.

```quiz
? Какого размера получится результат свёртки картинки 8 × 8 ядром 3 × 3 без дополнения?
= 6 x 6
= 6×6
= 6x6
> 8 − 3 + 1 = 6 положений окна по каждой оси.

? Зачем веса гауссова ядра нормируют, чтобы их сумма была 1?
+ чтобы средняя яркость снимка не менялась
- чтобы ядро стало симметричным
- чтобы свёртка работала быстрее
> Сумма больше 1 осветлит снимок, меньше 1 — затемнит.

? Что делает ядро `[[0,−1,0],[−1,5,−1],[0,−1,0]]`?
- размывает
+ повышает резкость
- находит только вертикальные границы
> Центр усиливается, соседи вычитаются: перепады становятся сильнее. Сумма весов 1 — яркость сохраняется.

? Что возвращает `sliding_window_view(img, (3, 3))` для картинки 5 × 5?
+ массив всех окон 3 × 3 формы (3, 3, 3, 3)
- одну картинку 3 × 3
- копию картинки
> Окна — представления данных, без копирования.
```

## Практика

````task
id: ai-ex-3-convolve
title: Своя свёртка
---
В первой строке ввода — размеры картинки `h w`, далее `h` строк по `w` чисел. Затем строка с размером ядра `k` (нечётное) и `k` строк ядра. Посчитайте свёртку **без дополнения** (окно целиком внутри картинки) и напечатайте результат, округлённый до 2 знаков. К округлённому массиву прибавьте `0.0`, чтобы не было `-0.`.
---starter
import numpy as np

h, w = map(int, input().split())
image = np.array([input().split() for _ in range(h)], dtype=np.float64)
k = int(input())
kernel = np.array([input().split() for _ in range(k)], dtype=np.float64)
---solution
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

h, w = map(int, input().split())
image = np.array([input().split() for _ in range(h)], dtype=np.float64)
k = int(input())
kernel = np.array([input().split() for _ in range(k)], dtype=np.float64)
windows = sliding_window_view(image, kernel.shape)
out = (windows * kernel).sum(axis=(2, 3))
print(out.round(2) + 0.0)
---tests
stdin: 4 4\n1 2 3 4\n5 6 7 8\n9 10 11 12\n13 14 15 16\n3\n1 1 1\n1 1 1\n1 1 1
stdout:
[[54. 63.]
 [90. 99.]]
===
stdin: 3 5\n0 0 9 9 9\n0 0 9 9 9\n0 0 9 9 9\n3\n-1 0 1\n-2 0 2\n-1 0 1
stdout:
[[36. 36.  0.]]
---hint
Можно циклами по положениям окна (как в первом примере урока) или `sliding_window_view` и сумма по осям `(2, 3)`.
````

````task
id: ai-ex-3-gauss-kernel
title: Гауссово ядро
---
В строке ввода — размер ядра `size` (нечётный) и `sigma`. Постройте гауссово ядро: веса `exp(−x²/(2σ²))` для `x = −size//2 … size//2`, двумерное ядро — внешнее произведение (`np.outer`), нормированное на сумму. Напечатайте ядро с 4 знаками, а последней строкой — `center c sum s`: центральный вес (4 знака) и сумму всех весов (4 знака).
---starter
import numpy as np

size, sigma = input().split()
size, sigma = int(size), float(sigma)
---solution
import numpy as np

size, sigma = input().split()
size, sigma = int(size), float(sigma)
ax = np.arange(size) - size // 2
g = np.exp(-ax ** 2 / (2 * sigma ** 2))
kernel = np.outer(g, g)
kernel = kernel / kernel.sum()
print(kernel.round(4))
c = kernel[size // 2, size // 2]
print("center", round(float(c), 4), "sum", round(float(kernel.sum()), 4))
---tests
stdin: 3 1.0
stdout:
[[0.0751 0.1238 0.0751]
 [0.1238 0.2042 0.1238]
 [0.0751 0.1238 0.0751]]
center 0.2042 sum 1.0
===
stdin: 5 0.8
stdout:
[[0.0005 0.005  0.0109 0.005  0.0005]
 [0.005  0.0522 0.1141 0.0522 0.005 ]
 [0.0109 0.1141 0.2491 0.1141 0.0109]
 [0.005  0.0522 0.1141 0.0522 0.005 ]
 [0.0005 0.005  0.0109 0.005  0.0005]]
center 0.2491 sum 1.0
---hint
`np.arange(size) - size // 2` даёт смещения от центра; `np.outer(g, g)` — двумерный колокол; нормировка — деление на `sum()`.
````
