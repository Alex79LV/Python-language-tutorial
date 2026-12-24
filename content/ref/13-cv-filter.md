---
id: cv-filter
title: Фильтры, границы, контраст
group: OpenCV
track: ai
summary: Размыть и убрать шум, усилить детали, найти перепады яркости, выровнять контраст.
---

Как устроены фильтры — уроки [Свёртка и фильтры](#/l/ai-convolution), [Шум и сглаживающие фильтры](#/l/ai-noise) и [Градиенты и границы](#/l/ai-edges).

## cv2.GaussianBlur, cv2.blur — размыть {#gaussian}

```python norun
cv2.GaussianBlur(src, (kw, kh), sigmaX)
cv2.blur(src, (kw, kh))
```

Размер окна у Гаусса — **нечётный**. `sigmaX=0` — ширина подбирается по окну; наоборот, `(0, 0)` и заданная `sigmaX` подберут окно. Размытие перед порогом или `cv2.Canny` убирает мелкий шум, но сглаживает и края.

```python
import numpy as np
import cv2

spike = np.zeros((1, 7), dtype=np.uint8)
spike[0, 3] = 160
print(cv2.GaussianBlur(spike, (5, 1), 0)[0])
print(cv2.blur(spike, (5, 1))[0])
```

## cv2.medianBlur — убрать отдельные точки {#median}

```python norun
cv2.medianBlur(src, ksize)
```

Середина из окна: лучший выбор против «соли и перца», края при этом остаются резкими. `ksize` — одно нечётное число. Тонкие линии (тоньше половины окна) исчезнут.

```python
import numpy as np
import cv2

row = np.array([[10, 10, 255, 10, 10, 200, 200, 200]], dtype=np.uint8)
img = np.repeat(row, 5, axis=0)
img[:, 2] = 10
img[2, 2] = 255                      # one hot pixel
print(img[2], cv2.medianBlur(img, 3)[2])
```

## cv2.bilateralFilter — сгладить, сохранив края {#bilateral}

```python norun
cv2.bilateralFilter(src, d, sigmaColor, sigmaSpace)
```

Усредняет только соседей **похожей яркости**. `sigmaColor` — какая разница ещё считается похожей, `sigmaSpace` — как далеко смотреть, `d` — размер окна. Заметно медленнее Гаусса.

```python
import numpy as np
import cv2

step = np.array([[50, 52, 49, 51, 200, 198, 201, 199]], dtype=np.uint8)
img = np.repeat(step, 8, axis=0)
print("bilateral", cv2.bilateralFilter(img, 5, 30, 3)[4])
print("gaussian ", cv2.GaussianBlur(img, (5, 5), 0)[4])
```

## cv2.filter2D — своё ядро {#filter2d}

```python norun
cv2.filter2D(src, ddepth, kernel)
```

`ddepth=-1` — тип как у входа; если ответ бывает отрицательным, берите `cv2.CV_64F`. Ядро **не переворачивается** (это корреляция, а не свёртка в математическом смысле): для симметричных ядер разницы нет.

```python
import numpy as np
import cv2

sharpen = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], dtype=np.float32)
img = np.full((5, 5), 100, dtype=np.uint8)
img[:, 3:] = 140
print(img[2], cv2.filter2D(img, -1, sharpen)[2])
```

## cv2.Sobel, cv2.Laplacian — перепады яркости {#sobel}

```python norun
cv2.Sobel(src, ddepth, dx, dy, ksize=3)
cv2.Laplacian(src, ddepth)
```

`dx=1, dy=0` — перепад по горизонтали (находит вертикальные края). Главная ошибка — `ddepth=cv2.CV_8U`: переход от светлого к тёмному отрицателен и превратится в ноль, половина краёв пропадёт. Считайте в `cv2.CV_64F`.

Разброс `cv2.Laplacian(...).var()` — простая мера резкости снимка.

```python
import numpy as np
import cv2

img = np.zeros((5, 8), dtype=np.uint8)
img[:, 3:5] = 100
print(cv2.Sobel(img, cv2.CV_64F, 1, 0)[2])
print(cv2.Sobel(img, cv2.CV_8U, 1, 0)[2])
```

## cv2.Canny — тонкие границы {#canny}

```python norun
cv2.Canny(image, threshold1, threshold2)
```

Перепад выше верхнего порога — граница; между порогами — только если соединён с такой границей. Автор метода советовал отношение порогов от 2:1 до 3:1. Перед вызовом снимок обычно размывают. Урок — [Детектор границ Кэнни](#/l/ai-canny).

```python
import cv2

gray = cv2.GaussianBlur(cv2.imread("shapes.png", cv2.IMREAD_GRAYSCALE), (5, 5), 0)
for low, high in ((10, 30), (50, 150), (150, 450)):
    edges = cv2.Canny(gray, low, high)
    print(low, high, "->", "many" if cv2.countNonZero(edges) > 3000 else "fewer" if edges.any() else "none")
```

## cv2.equalizeHist, cv2.createCLAHE — выровнять контраст {#equalize}

```python norun
cv2.equalizeHist(gray)
cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
```

Растягивает яркости на весь диапазон. `equalizeHist` — одинаково по всему кадру; CLAHE — отдельно по клеткам и с ограничением `clipLimit`, поэтому справляется с тенью и меньше усиливает шум. Вход — серый `uint8`. В цвете выравнивают только яркость (канал `V` или `L`).

```python
import numpy as np
import cv2

dull = np.array([[100, 101, 102, 103]] * 4, dtype=np.uint8)
print(cv2.equalizeHist(dull)[0])
```

## cv2.normalize, cv2.LUT, cv2.calcHist — диапазон, таблица замены, гистограмма {#lut}

```python norun
cv2.normalize(src, None, 0, 255, cv2.NORM_MINMAX, cv2.CV_8U)
cv2.LUT(src, table)
cv2.calcHist([img], [channel], mask, [bins], [low, high])
```

- `normalize` с `NORM_MINMAX` растягивает числа в заданные границы — чтобы показать карту расстояний или ошибок как снимок;
- `LUT` заменяет каждый пиксель по таблице из 256 чисел: так быстро считают гамму;
- `calcHist` — гистограмма; верхняя граница не входит, поэтому для снимка пишут `[0, 256]`.

```python
import numpy as np
import cv2

print(cv2.normalize(np.array([[0.0, 0.5, 2.0]]), None, 0, 255, cv2.NORM_MINMAX, cv2.CV_8U))
gamma = np.round(255 * (np.arange(256) / 255) ** 0.5).astype(np.uint8)
img = np.array([[0, 16, 64, 255]], dtype=np.uint8)
print(cv2.LUT(img, gamma))
print(cv2.calcHist([img], [0], None, [4], [0, 256]).ravel())
```
