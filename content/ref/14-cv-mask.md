---
id: cv-mask
title: Пороги, маски, морфология
group: OpenCV
track: ai
summary: Отделить объект от фона, сложить и сравнить снимки, почистить маску, сосчитать пятна.
---

**Маска** — снимок `uint8`, где 255 — «наше», 0 — фон. Уроки: [Пороги](#/l/ai-threshold) и [Морфология](#/l/ai-morphology).

## cv2.threshold — один порог на весь снимок {#threshold}

```python norun
used, mask = cv2.threshold(src, thresh, maxval, type)
```

Возвращает **два** значения: применённый порог и маску. Пиксель проходит, если он **строго больше** порога. `THRESH_BINARY` — светлое станет белым, `THRESH_BINARY_INV` — тёмное.

С флагом `THRESH_OTSU` порог подбирается сам, `thresh` не важен. Метод Оцу хорош, когда на гистограмме два горба — фон и объект; при тени он ошибается.

```python
import numpy as np
import cv2

gray = np.array([[10, 20, 127, 128, 200, 210]], dtype=np.uint8)
print(cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)[1])
used, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
print(20 <= used < 200, mask[0, 0], mask[0, -1])
```

## cv2.adaptiveThreshold — свой порог для каждого места {#adaptive}

```python norun
cv2.adaptiveThreshold(src, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, blockSize, C)
```

Порог — среднее по окрестности минус `C`. Спасает при тени и неровном свете. `blockSize` — нечётный и **больше толщины** того, что ищете: в слишком маленьком окне крупный объект становится «средним» и внутри пустеет. `C` убирает шум на ровном фоне.

```python
import numpy as np
import cv2

light = np.linspace(60, 220, 120)                          # a strong shadow on the left
page = np.repeat(light[None], 40, axis=0)
page[15:25, 10::20] *= 0.6                                 # six dark strokes
page = page.astype(np.uint8)
simple = cv2.threshold(page, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
smart = cv2.adaptiveThreshold(page, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 15, 10)
for name, mask in (("otsu", simple), ("adaptive", smart)):
    print(name, cv2.connectedComponents(mask)[0] - 1, "objects")
```

## cv2.inRange — отбор по диапазону цвета {#inrange}

```python norun
mask = cv2.inRange(src, lower, upper)
```

Белые — пиксели, у которых **все** каналы между границами, границы входят. Цвет удобнее отбирать в HSV. Красный лежит на стыке шкалы тона, поэтому нужны два диапазона: 0…10 и 170…179.

```python
import numpy as np
import cv2

bgr = np.array([[[0, 0, 200], [30, 0, 200], [200, 0, 0]]], dtype=np.uint8)     # red, crimson, blue
hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
low = cv2.inRange(hsv, (0, 100, 50), (10, 255, 255))
high = cv2.inRange(hsv, (170, 100, 50), (179, 255, 255))
print(hsv[0, :, 0], low, high, low | high)
```

## cv2.bitwise_and, cv2.bitwise_or, cv2.bitwise_not — действия с масками {#bitwise}

```python norun
cv2.bitwise_and(img, img, mask=mask)
cv2.bitwise_not(mask)
```

«И» — общее у двух масок, «или» — вместе, «не» — наоборот. Первая запись — обычный приём: оставить снимок только под маской. Между масками работают и операторы `&`, `|`, `~`.

```python
import numpy as np
import cv2

img = np.array([[10, 20, 30, 40]], dtype=np.uint8)
mask = np.array([[0, 255, 255, 0]], dtype=np.uint8)
print(cv2.bitwise_and(img, img, mask=mask), cv2.bitwise_not(mask))
```

## cv2.absdiff, cv2.add, cv2.subtract, cv2.addWeighted — арифметика без переполнения {#absdiff}

```python norun
cv2.absdiff(a, b)
cv2.addWeighted(a, alpha, b, beta, gamma)
```

Результат зажимается в 0…255, а не идёт по кругу, как у `a + b` в NumPy. `absdiff` — модуль разности, основа поиска дефектов и движения. `addWeighted` смешивает: `a·alpha + b·beta + gamma`. Размеры и типы снимков должны совпадать.

```python
import numpy as np
import cv2

a, b = np.array([[200, 10]], dtype=np.uint8), np.array([[100, 20]], dtype=np.uint8)
print("numpy ", a + b, a - b)
print("opencv", cv2.add(a, b), cv2.subtract(a, b), cv2.absdiff(a, b))
print(cv2.addWeighted(a, 0.5, b, 0.5, 0))
```

## cv2.erode, cv2.dilate, cv2.morphologyEx, cv2.getStructuringElement — почистить маску {#morphology}

```python norun
kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
cv2.erode(mask, kernel, iterations=1)
cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
```

| Действие | Что делает с белым |
|---|---|
| `erode` | сужает, мелкое исчезает |
| `dilate` | расширяет, щели закрываются |
| `MORPH_OPEN` | сужает и расширяет: убирает **точки** снаружи |
| `MORPH_CLOSE` | расширяет и сужает: закрывает **дырки** внутри |
| `MORPH_GRADIENT` | контур: расширенное минус суженное |

Исчезает то, во что не помещается ядро: его размер и есть размер «мусора». У самого края снимка результат искажается: за краем нет фона, поэтому добавьте поля (`cv2.copyMakeBorder`).

```python
import numpy as np
import cv2

mask = np.zeros((9, 16), dtype=np.uint8)
mask[2:7, 2:8] = 1
mask[4, 4] = 0                       # a hole
mask[4, 12] = 1                      # a speck
kernel = np.ones((3, 3), dtype=np.uint8)
clean = cv2.morphologyEx(cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel), cv2.MORPH_OPEN, kernel)
for before, after in zip(mask, clean):
    print("".join(".#"[v] for v in before), "".join(".#"[v] for v in after))
```

## cv2.connectedComponents, cv2.connectedComponentsWithStats — отдельные пятна {#components}

```python norun
count, labels, stats, centres = cv2.connectedComponentsWithStats(mask, connectivity=8)
```

`labels` — снимок с номерами пятен, `stats` — строки `x, y, w, h, area`, `centres` — центры. **Номер 0 — фон**, поэтому пятен `count − 1`, а перебор начинают с 1. `connectivity=4` не считает соседями касание углами.

```python
import numpy as np
import cv2

mask = np.array([[1, 1, 0, 0, 0], [0, 0, 1, 0, 1], [0, 0, 0, 0, 1]], dtype=np.uint8)
count, labels, stats, centres = cv2.connectedComponentsWithStats(mask)
print(count - 1, stats[1:].tolist())
print("4-connected:", cv2.connectedComponents(mask, connectivity=4)[0] - 1)
```

## cv2.countNonZero — сколько белых пикселей {#count}

```python norun
cv2.countNonZero(src)
```

Площадь маски в пикселях. Вход — один канал.

```python
import numpy as np
import cv2

mask = np.zeros((10, 10), dtype=np.uint8)
mask[2:5, 2:8] = 255
print(cv2.countNonZero(mask), f"{cv2.countNonZero(mask) / mask.size:.0%}")
```

## cv2.distanceTransform — расстояние до фона {#distance}

```python norun
cv2.distanceTransform(mask, cv2.DIST_L2, 5)
```

Для каждого белого пикселя — расстояние до ближайшего чёрного (`float32`). Наибольшее значение — радиус вписанного круга, а отдельные вершины помогают **разделить слипшиеся** предметы.

```python
import numpy as np
import cv2

mask = np.zeros((60, 100), dtype=np.uint8)
cv2.circle(mask, (30, 30), 20, 255, -1)
cv2.circle(mask, (64, 30), 20, 255, -1)                # two touching discs
distance = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
cores = (distance > 0.7 * distance.max()).astype(np.uint8)
print("objects:", cv2.connectedComponents(mask)[0] - 1, "cores:", cv2.connectedComponents(cores)[0] - 1)
print("radius:", round(float(distance.max())))
```

## cv2.floodFill — заливка от точки {#floodfill}

```python norun
area, img, mask, rect = cv2.floodFill(img, None, (x, y), newVal)
```

Закрашивает связную область похожих пикселей, начиная с точки, и меняет сам снимок. Приём: залить фон от угла — всё, что осталось чёрным, это дырки внутри объектов.

```python
import numpy as np
import cv2

ring = np.zeros((9, 9), dtype=np.uint8)
cv2.rectangle(ring, (2, 2), (6, 6), 255, 1)
outside = ring.copy()
cv2.floodFill(outside, None, (0, 0), 255)
print("pixels in the hole:", cv2.countNonZero(cv2.bitwise_not(outside)))
```
