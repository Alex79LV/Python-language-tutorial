---
id: cv-draw
title: Рисование
group: OpenCV
track: ai
summary: Линии, рамки, круги, многоугольники и подписи — чтобы показать, что нашла программа.
---

Все функции раздела **меняют переданный снимок**: рисуйте на копии `img.copy()`. Координаты — целые `(x, y)`. Цвет — `(B, G, R)`, для серого снимка — число. `thickness=-1` закрашивает фигуру, `cv2.LINE_AA` сглаживает края. Русские буквы `putText` не умеет.

## cv2.line, cv2.rectangle, cv2.circle — простые фигуры {#shapes}

```python norun
cv2.line(img, (x1, y1), (x2, y2), color, thickness=1)
cv2.rectangle(img, (x1, y1), (x2, y2), color, thickness=1)
cv2.circle(img, (x, y), radius, color, thickness=1)
```

Обе угловые точки прямоугольника **входят** в рисунок. Координаты из NumPy переведите в `int`: дробные числа вызовут ошибку.

```python
import numpy as np
import cv2

img = np.zeros((9, 16), dtype=np.uint8)
cv2.rectangle(img, (1, 1), (6, 7), 1)
cv2.circle(img, (11, 4), 3, 1, -1)
for row in img:
    print("".join(".#"[v] for v in row))
```

## cv2.polylines, cv2.fillPoly — многоугольники {#poly}

```python norun
cv2.polylines(img, [points], isClosed, color, thickness=1)
cv2.fillPoly(img, [points], color)
```

Точки — **целые**, обычно `int32` формы `(n, 2)`, и передаётся **список** таких массивов. С дробными будет непонятная ошибка `Assertion failed … CV_32S`: переведите `np.round(p).astype(np.int32)`. `fillPoly` удобно делать маску области.

```python
import numpy as np
import cv2

mask = np.zeros((6, 12), dtype=np.uint8)
corners = np.array([[1, 5], [6, 0], [11, 5]], dtype=np.int32)
cv2.fillPoly(mask, [corners], 1)
for row in mask:
    print("".join(".#"[v] for v in row))
```

## cv2.putText, cv2.getTextSize — подпись {#text}

```python norun
cv2.putText(img, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness)
(width, height), baseline = cv2.getTextSize(text, font, scale, thickness)
```

`(x, y)` — **левый нижний** угол надписи: при `y = 0` текст окажется за верхним краем. Есть только латиница, цифры и знаки; вместо каждой русской буквы нарисуется `??`. Размер надписи узнают заранее, чтобы подложить фон.

```python
import cv2

font = cv2.FONT_HERSHEY_SIMPLEX
(width, height), baseline = cv2.getTextSize("PART 42", font, 1.0, 2)
print(width > height, height, baseline)
```

## cv2.drawContours — нарисовать найденные контуры {#drawcontours}

```python norun
cv2.drawContours(img, contours, contourIdx, color, thickness=1)
```

`contourIdx=-1` — все сразу. Один контур передают списком `[c]`. С `thickness=-1` получается маска объекта.

```python
import numpy as np
import cv2

mask = np.zeros((60, 60), dtype=np.uint8)
cv2.rectangle(mask, (10, 10), (29, 19), 255, -1)
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
again = np.zeros_like(mask)
cv2.drawContours(again, contours, -1, 255, -1)
print(cv2.countNonZero(mask), cv2.countNonZero(again))
```
