---
id: cv-contours
title: Контуры и форма
group: OpenCV
track: ai
summary: Найти границы объектов, измерить площадь, наклон и диаметр, упростить и сравнить форму.
---

Контур — массив точек `(x, y)` формы `(n, 1, 2)`; `c.reshape(-1, 2)` убирает лишнюю ось. Урок — [Контуры и измерение объектов](#/l/ai-contours).

## cv2.findContours — найти контуры на маске {#findcontours}

```python norun
contours, hierarchy = cv2.findContours(mask, mode, method)
```

Ищет границы **белого на чёрном**: если объект тёмный, маску переворачивают.

- `RETR_EXTERNAL` — только внешние; `RETR_CCOMP` — внешние и дырки; `RETR_TREE` — вся вложенность;
- `CHAIN_APPROX_SIMPLE` хранит только концы прямых участков, `CHAIN_APPROX_NONE` — все точки.

`hierarchy[0][i]` — `[следующий, предыдущий, первый вложенный, родитель]`, −1 — нет. Порядок контуров не обещан: сортируйте сами. В OpenCV 3 функция возвращала три значения — старый код с `_, contours, _ =` не работает.

```python
import numpy as np
import cv2

mask = np.zeros((50, 80), dtype=np.uint8)
cv2.rectangle(mask, (5, 5), (44, 44), 255, -1)
cv2.circle(mask, (25, 25), 8, 0, -1)                     # a hole
cv2.rectangle(mask, (55, 20), (74, 29), 255, -1)
outer, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
both, links = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
print(len(outer), len(both), "holes:", sum(1 for link in links[0] if link[3] >= 0))
print(sorted(len(c) for c in outer), "points")
```

## cv2.contourArea, cv2.arcLength — площадь и длина {#area}

```python norun
cv2.contourArea(c)
cv2.arcLength(c, closed=True)
```

Контур идёт **по центрам** крайних пикселей, поэтому площадь чуть меньше числа пикселей: у квадрата 10 × 10 выйдет 81. Дырки не вычитаются. Точное число пикселей даёт `cv2.countNonZero` или `cv2.connectedComponentsWithStats`.

```python
import numpy as np
import cv2

mask = np.zeros((30, 30), dtype=np.uint8)
mask[5:15, 5:15] = 255
c = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0][0]
print(cv2.contourArea(c), cv2.arcLength(c, True), cv2.countNonZero(mask))
```

## cv2.boundingRect, cv2.minAreaRect, cv2.boxPoints — рамка вокруг {#rect}

```python norun
x, y, w, h = cv2.boundingRect(c)
(cx, cy), (w, h), angle = cv2.minAreaRect(c)
corners = cv2.boxPoints(rect)
```

`boundingRect` — прямая рамка, целые числа. `minAreaRect` — **наименьшая повёрнутая**: размеры наклонной детали и её угол. Что назвать шириной, а что высотой, OpenCV решает сам, и угол зависит от этого; надёжнее брать `max(w, h)` и `min(w, h)`.

```python
import numpy as np
import cv2

part = cv2.boxPoints(((100, 100), (80, 30), 25)).astype(np.float32)      # an 80 x 30 part at 25 degrees
print("upright:", cv2.boundingRect(part)[2:])
(cx, cy), size, angle = cv2.minAreaRect(part)
print("rotated:", round(max(size)), round(min(size)), "centre", round(cx), round(cy))
```

## cv2.minEnclosingCircle, cv2.fitEllipse, cv2.fitLine — круг, эллипс, прямая {#circle}

```python norun
(x, y), radius = cv2.minEnclosingCircle(points)
(x, y), (d1, d2), angle = cv2.fitEllipse(points)
vx, vy, x0, y0 = cv2.fitLine(points, cv2.DIST_L2, 0, 0.01, 0.01)
```

`minEnclosingCircle` охватывает **все** точки: один заусенец увеличит радиус. `fitEllipse` проводит эллипс по всем точкам (нужно не меньше 5) и возвращает **диаметры**, а не радиусы; круг под наклоном виден эллипсом, и больший диаметр — настоящий.

```python
import numpy as np
import cv2

t = np.linspace(0, 2 * np.pi, 40, endpoint=False)
points = np.column_stack([50 + 20 * np.cos(t), 50 + 20 * np.sin(t)]).astype(np.float32)
burr = np.vstack([points, [[80, 50]]]).astype(np.float32)             # one burr
print("circle: ", round(cv2.minEnclosingCircle(points)[1], 1), round(cv2.minEnclosingCircle(burr)[1], 1))
print("ellipse:", [round(d / 2, 1) for d in cv2.fitEllipse(points)[1]])
```

## cv2.approxPolyDP, cv2.convexHull — упростить, натянуть оболочку {#approx}

```python norun
cv2.approxPolyDP(c, epsilon, closed=True)
cv2.convexHull(c)
```

`approxPolyDP` отбрасывает точки, лежащие ближе `epsilon` к упрощённой линии; обычно `epsilon = 0.02 * cv2.arcLength(c, True)`. Число вершин подсказывает форму. `convexHull` — «резинка» вокруг точек; отношение площади контура к площади оболочки меньше 1 — у фигуры есть впадины.

```python
import numpy as np
import cv2

star = np.array([[0, 0], [20, 5], [40, 0], [35, 20], [40, 40], [20, 35], [0, 40], [5, 20]], dtype=np.int32)
hull = cv2.convexHull(star)
print(len(star), "->", len(hull), "solidity", round(cv2.contourArea(star) / cv2.contourArea(hull), 2))
rough = np.array([[0, 0], [20, 1], [40, 0], [40, 30], [0, 30]], dtype=np.int32)
print(len(cv2.approxPolyDP(rough, 0.02 * cv2.arcLength(rough, True), True)), "corners")
```

## cv2.moments — центр масс {#moments}

```python norun
m = cv2.moments(c)
cx, cy = m["m10"] / m["m00"], m["m01"] / m["m00"]
```

Словарь; `m00` — площадь. У контура из точки или линии площадь 0, и деление упадёт: проверяйте `m["m00"] > 0`. Можно передать и маску: тогда считаются пиксели.

```python
import numpy as np
import cv2

triangle = np.array([[0, 0], [60, 0], [0, 30]], dtype=np.int32)
m = cv2.moments(triangle)
print(m["m00"], m["m10"] / m["m00"], m["m01"] / m["m00"])
print("a line:", cv2.moments(np.array([[0, 0], [5, 5]], dtype=np.int32))["m00"])
```

## cv2.pointPolygonTest — точка внутри или снаружи {#inside}

```python norun
cv2.pointPolygonTest(c, (x, y), measureDist)
```

`measureDist=False` — ответ 1 внутри, 0 на границе, −1 снаружи; `True` — расстояние до границы со знаком. Годится, чтобы проверить, попал ли центр детали в разрешённую зону.

```python
import numpy as np
import cv2

zone = np.array([[0, 0], [100, 0], [100, 50], [0, 50]], dtype=np.int32)
for point in ((50, 20), (100, 25), (130, 25)):
    print(point, cv2.pointPolygonTest(zone, point, False), cv2.pointPolygonTest(zone, point, True))
```

## cv2.matchShapes — похожа ли форма {#matchshapes}

```python norun
cv2.matchShapes(c1, c2, cv2.CONTOURS_MATCH_I1, 0)
```

Чем меньше число, тем больше похожи; 0 — одинаковы. Не зависит от места, размера и поворота. Зеркальную деталь тоже сочтёт такой же.

```python
import numpy as np
import cv2

part = np.array([[0, 0], [60, 0], [60, 20], [20, 20], [20, 50], [0, 50]], dtype=np.int32)      # an L shape
turned = np.array([[-y * 2 + 200, x * 2] for x, y in part], dtype=np.int32)
square = np.array([[0, 0], [40, 0], [40, 40], [0, 40]], dtype=np.int32)
print(round(cv2.matchShapes(part, turned, cv2.CONTOURS_MATCH_I1, 0), 3))
print(cv2.matchShapes(part, square, cv2.CONTOURS_MATCH_I1, 0) > 0.1)
```
