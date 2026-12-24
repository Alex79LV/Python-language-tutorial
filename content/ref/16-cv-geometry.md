---
id: cv-geometry
title: Поворот и перспектива
group: OpenCV
track: ai
summary: Повернуть на любой угол, выпрямить снятое под углом, перенести точки, сдвинуть по карте.
---

Преобразование задаётся матрицей: 2 × 3 — сдвиг, поворот, масштаб, наклон (*аффинное*); 3 × 3 — ещё и перспектива. Размер результата везде — `(ширина, высота)`. Урок — [Геометрия](#/l/ai-geometry).

## cv2.warpAffine, cv2.getRotationMatrix2D — повернуть и сдвинуть {#affine}

```python norun
M = cv2.getRotationMatrix2D(center, angle, scale)
cv2.warpAffine(src, M, (width, height), flags=cv2.INTER_LINEAR, borderValue=0)
```

Угол — в градусах, **против** часовой стрелки. Размер холста сам не увеличивается: углы повёрнутого снимка обрежутся. Чтобы поместилось всё, увеличивают холст и добавляют сдвиг в последний столбец `M`. Для простого сдвига матрица — `[[1, 0, dx], [0, 1, dy]]`.

```python
import numpy as np
import cv2

img = np.zeros((5, 7), dtype=np.uint8)
img[2, 1:6] = 1
M = cv2.getRotationMatrix2D((3, 2), 90, 1.0)
for before, after in zip(img, cv2.warpAffine(img, M, (7, 5))):
    print("".join(".#"[v] for v in before), "".join(".#"[v] for v in after))
shift = np.array([[1, 0, 2], [0, 1, -1]], dtype=np.float32)
print(np.argwhere(cv2.warpAffine(img, shift, (7, 5)))[0])
```

## cv2.getAffineTransform, cv2.estimateAffinePartial2D — матрица по точкам {#getaffine}

```python norun
M = cv2.getAffineTransform(src3, dst3)
M, inliers = cv2.estimateAffinePartial2D(src, dst)
```

Первая — точно по **трём** парам точек `float32`. Вторая — по многим парам, с отбрасыванием ошибочных (RANSAC), и ищет только сдвиг, поворот и общий масштаб: то, что нужно, чтобы совместить деталь с эталоном.

```python
import numpy as np
import cv2

angle = np.radians(10)
R = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
src = np.array([[0, 0], [100, 0], [100, 60], [0, 60], [50, 30]], dtype=np.float32)
dst = (src @ R.T + [5, 7]).astype(np.float32)
M, inliers = cv2.estimateAffinePartial2D(src, dst)
print("angle", round(float(np.degrees(np.arctan2(M[1, 0], M[0, 0]))), 2), "shift", M[:, 2].round(2))
```

## cv2.getPerspectiveTransform, cv2.warpPerspective — выпрямить снятое под углом {#perspective}

```python norun
H = cv2.getPerspectiveTransform(src4, dst4)
flat = cv2.warpPerspective(src, H, (width, height))
```

Матрица — точно по **четырём** парам точек `float32`, порядок углов в `src` и `dst` одинаковый. Точек больше четырёх или есть ошибочные — `cv2.findHomography`. Три точки на одной прямой дают бессмысленный результат.

```python
import numpy as np
import cv2

photo = cv2.imread("document.png")
corners = np.array([[205, 45], [440, 75], [470, 390], [160, 360]], dtype=np.float32)
flat_corners = np.array([[0, 0], [219, 0], [219, 299], [0, 299]], dtype=np.float32)
H = cv2.getPerspectiveTransform(corners, flat_corners)
page = cv2.warpPerspective(photo, H, (220, 300))
print(H.shape, page.shape)
```

## cv2.perspectiveTransform — перенести точки, а не снимок {#points}

```python norun
cv2.perspectiveTransform(points, H)
```

Точки — `float32` или `float64` формы **`(n, 1, 2)` или `(1, n, 2)`**, иначе ошибка. Обратное преобразование — с `np.linalg.inv(H)`. Не путайте имена: снимок преобразует `cv2.warpPerspective`.

```python
import numpy as np
import cv2

corners = np.array([[205, 45], [440, 75], [470, 390], [160, 360]], dtype=np.float32)
flat = np.array([[0, 0], [210, 0], [210, 297], [0, 297]], dtype=np.float32)          # A4, mm
H = cv2.getPerspectiveTransform(corners, flat)
point = np.array([[[205, 45]], [[470, 390]]], dtype=np.float32)
print(np.abs(cv2.perspectiveTransform(point, H)).round(3).reshape(-1, 2))
```

## cv2.remap — взять каждый пиксель из заданного места {#remap}

```python norun
cv2.remap(src, map_x, map_y, interpolation)
```

`map_x[y, x]` и `map_y[y, x]` (`float32`) говорят, **откуда** взять пиксель результата. Так можно задать любое искажение; так же внутри работает `cv2.undistort`. Если искажение одно для всех кадров, карты считают один раз.

```python
import numpy as np
import cv2

img = np.arange(12, dtype=np.uint8).reshape(3, 4)
y, x = np.mgrid[0:3, 0:4].astype(np.float32)
print(cv2.remap(img, 3 - x, y, cv2.INTER_NEAREST))           # a mirror
```
