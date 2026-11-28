---
id: ai-geometry
title: Геометрия: поворот, масштаб, перспектива
summary: Изменение размера и интерполяция, поворот матрицей 2 × 3, перспективное преобразование по четырём точкам; мини-проект — «сканер документов».
---

## Масштаб и интерполяция

При увеличении снимка новых пикселей больше, чем старых, — их значения надо **интерполировать**. При уменьшении — наоборот, несколько старых сливаются в один.

| Флаг `cv2.resize` | Как считает | Когда брать |
|---|---|---|
| `INTER_NEAREST` | ближайший пиксель | маски, метки: значения не смешиваются |
| `INTER_LINEAR` | среднее четырёх соседей с весами | увеличение, по умолчанию |
| `INTER_AREA` | среднее по площади | уменьшение без «ряби» |
| `INTER_CUBIC` | по 16 соседям | качественное увеличение |

```python
import numpy as np
import cv2

tiny = np.array([[0, 100], [200, 255]], dtype=np.uint8)
print(cv2.resize(tiny, (4, 4), interpolation=cv2.INTER_NEAREST))
print(cv2.resize(tiny, (4, 4), interpolation=cv2.INTER_LINEAR))
```

## Поворот: матрица 2 × 3

В части 2 точки поворачивали матрицей 2 × 2 вокруг начала координат. Чтобы повернуть вокруг центра снимка и заодно сдвинуть, в OpenCV используют матрицу **2 × 3**: к повороту добавлен столбец сдвига. `cv2.getRotationMatrix2D(центр, угол, масштаб)` строит её, `cv2.warpAffine` применяет к снимку:

```python
import cv2
import matplotlib.pyplot as plt

img = cv2.imread("china.png")
h, w = img.shape[:2]
M = cv2.getRotationMatrix2D((w / 2, h / 2), 30, 0.8)     # 30 degrees counterclockwise, scale 0.8
print(M.round(3))
rotated = cv2.warpAffine(img, M, (w, h), borderValue=(255, 255, 255))
flipped = cv2.flip(img, 1)                               # 1: mirror left-right, 0: upside down

fig, axes = plt.subplots(1, 2, figsize=(10, 3.4))
for ax, image, title in zip(axes, (rotated, flipped), ("rotated 30°, scale 0.8", "flipped")):
    ax.imshow(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
    ax.set_title(title)
    ax.axis("off")
plt.show()
```

Точка `(x, y)` переходит в `M @ [x, y, 1]` — та же матричная арифметика, что в части 2, только с «единицей» для сдвига.

## Перспектива: четыре точки

Лист бумаги, снятый под углом, выглядит не прямоугольником, а произвольным четырёхугольником. **Перспективное преобразование** (матрица 3 × 3) переводит любой четырёхугольник в любой другой. Достаточно знать, куда переходят четыре угла: `cv2.getPerspectiveTransform` находит матрицу, `cv2.warpPerspective` выпрямляет снимок.

Соберём мини-«сканер документов» из всего, что было в этой части:

1. порог и контуры: лист — самый большой светлый объект;
2. `approxPolyDP`: контур листа упрощается до 4 углов;
3. углы упорядочиваются: левый верхний — наименьшая сумма `x + y`, правый нижний — наибольшая; правый верхний — наименьшая разность `y − x`, левый нижний — наибольшая;
4. перспектива выпрямляет лист;
5. адаптивный порог делает «скан» чёрно-белым.

```python
import numpy as np
import cv2
import matplotlib.pyplot as plt

img = cv2.imread("document.png")
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

# 1-2. the page is the largest bright region; simplify its outline to 4 corners
_, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))   # fill the text holes
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
page = max(contours, key=cv2.contourArea)
corners = cv2.approxPolyDP(page, 0.02 * cv2.arcLength(page, True), True).reshape(-1, 2)
print("corners found:", len(corners))

# 3. order: top-left, top-right, bottom-right, bottom-left
s, d = corners.sum(axis=1), np.diff(corners, axis=1).ravel()
ordered = np.array([corners[s.argmin()], corners[d.argmin()], corners[s.argmax()], corners[d.argmax()]],
                   dtype=np.float32)
print(ordered.astype(np.int64).tolist())

# 4. straighten into a 300 x 420 page
target = np.float32([[0, 0], [299, 0], [299, 419], [0, 419]])
M = cv2.getPerspectiveTransform(ordered, target)
flat = cv2.warpPerspective(gray, M, (300, 420))

# 5. black-and-white "scan"
scan = cv2.adaptiveThreshold(flat, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 10)

fig, axes = plt.subplots(1, 3, figsize=(12, 3.6))
shown = img.copy()
cv2.polylines(shown, [ordered.astype(np.int32)], True, (0, 0, 255), 3)
for ax, image, title in zip(axes, (cv2.cvtColor(shown, cv2.COLOR_BGR2RGB), flat, scan),
                            ("photo with the found page", "straightened", "scan")):
    ax.imshow(image, cmap="gray")
    ax.set_title(title)
    ax.axis("off")
plt.show()
```

Так работают приложения-«сканеры» в телефонах. Нейросети в этом конвейере нет — только пороги, контуры и геометрия.

```quiz
? Какой способ интерполяции брать, чтобы уменьшить маску с номерами объектов?
+ INTER_NEAREST
- INTER_LINEAR
- INTER_CUBIC
> Остальные смешивают значения и создают несуществующие номера.

? Сколько точек нужно знать для перспективного преобразования?
- 2
- 3
+ 4
> Три точки задают аффинное преобразование (параллельные линии остаются параллельными), четыре — перспективное.

? Зачем в матрице поворота OpenCV третий столбец?
+ для сдвига: поворот вокруг центра снимка, а не вокруг начала координат
- для третьего канала цвета
- для масштаба
> Точка (x, y) умножается как (x, y, 1).

? Как найти левый верхний угол среди четырёх точек?
+ у него наименьшая сумма x + y
- у него наименьший x
- у него наибольшая разность y − x
> Наибольшая сумма — правый нижний; по разности y − x различают правый верхний и левый нижний.
```

## Практика

````task
id: ai-ex-4-rotation
title: Куда переедет точка
---
В первой строке ввода — центр поворота `cx cy`, угол в градусах и масштаб. Далее — число точек `n` и `n` строк `x y`. Постройте матрицу `cv2.getRotationMatrix2D((cx, cy), angle, scale)` и напечатайте её (3 знака, прибавьте `0.0`, чтобы не было `-0.`), а затем новые координаты каждой точки (`M @ [x, y, 1]`), по 2 знака: `x' y'`.
---starter
import numpy as np
import cv2

cx, cy, angle, scale = map(float, input().split())
n = int(input())
points = [tuple(map(float, input().split())) for _ in range(n)]
---solution
import numpy as np
import cv2

cx, cy, angle, scale = map(float, input().split())
n = int(input())
points = [tuple(map(float, input().split())) for _ in range(n)]
M = cv2.getRotationMatrix2D((cx, cy), angle, scale)
print(M.round(3) + 0.0)
for x, y in points:
    nx, ny = M @ np.array([x, y, 1.0])
    print(round(float(nx), 2) + 0.0, round(float(ny), 2) + 0.0)
---tests
stdin: 0 0 90 1\n2\n1 0\n0 1
stdout:
[[ 0.  1.  0.]
 [-1.  0.  0.]]
0.0 -1.0
1.0 0.0
===
stdin: 100 50 180 0.5\n2\n100 50\n200 50
stdout:
[[ -0.5   0.  150. ]
 [  0.   -0.5  75. ]]
100.0 50.0
50.0 50.0
---hint
`M` — массив 2 × 3; новая точка — `M @ np.array([x, y, 1.0])`. Положительный угол в OpenCV поворачивает против часовой стрелки так, как это видно на экране: начало координат — в левом верхнем углу, ось y направлена вниз. Поэтому точка `(1, 0)` при повороте на 90° уходит «вверх», в `(0, −1)`.
````

````task
id: ai-ex-4-order-corners
title: Упорядочить углы
---
В первой строке ввода — 4 точки углов четырёхугольника в произвольном порядке: `x1 y1 x2 y2 x3 y3 x4 y4`. Упорядочите их, как в уроке: левый верхний (наименьшая сумма `x + y`), правый верхний (наименьшая разность `y − x`), правый нижний (наибольшая сумма), левый нижний (наибольшая разность). Напечатайте их в этом порядке, по точке на строке: `x y`. Затем найдите матрицу перспективы, переводящую их в прямоугольник `0 0 / W−1 0 / W−1 H−1 / 0 H−1`, где `W H` — во второй строке ввода, и напечатайте, куда она переводит центр масс исходных четырёх точек (2 знака): `center x y`.
---starter
import numpy as np
import cv2

pts = np.array(input().split(), dtype=np.float32).reshape(4, 2)
w, h = map(int, input().split())
---solution
import numpy as np
import cv2

pts = np.array(input().split(), dtype=np.float32).reshape(4, 2)
w, h = map(int, input().split())
s = pts.sum(axis=1)
d = pts[:, 1] - pts[:, 0]
ordered = np.array([pts[s.argmin()], pts[d.argmin()], pts[s.argmax()], pts[d.argmax()]], dtype=np.float32)
for x, y in ordered:
    print(int(x), int(y))
target = np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
M = cv2.getPerspectiveTransform(ordered, target)
c = pts.mean(axis=0)
p = M @ np.array([c[0], c[1], 1.0])
print("center", round(float(p[0] / p[2]), 2), round(float(p[1] / p[2]), 2))
---tests
stdin: 440 75 205 45 160 360 470 390\n300 420
stdout:
205 45
440 75
470 390
160 360
center 147.47 238.26
===
stdin: 0 0 10 0 10 10 0 10\n11 11
stdout:
0 0
10 0
10 10
0 10
center 5.0 5.0
---hint
Перспектива возвращает однородные координаты: `p = M @ [x, y, 1]`, а настоящая точка — `(p[0] / p[2], p[1] / p[2])`.
````
