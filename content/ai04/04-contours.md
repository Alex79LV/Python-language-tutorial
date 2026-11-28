---
id: ai-contours
title: Контуры и измерение объектов
summary: Поиск контуров, площадь и периметр, ограничивающий прямоугольник, центр через моменты, число вершин после упрощения — распознавание формы без нейросети.
---

## Контур — граница объекта

**Контур** — замкнутая линия точек вдоль границы белого объекта на маске. `cv2.findContours` находит все контуры сразу и возвращает их список; каждый контур — массив точек `(x, y)`. Параметры: `RETR_EXTERNAL` — только внешние контуры (без дырок внутри), `CHAIN_APPROX_SIMPLE` — хранить только «угловые» точки прямых участков.

```python
import cv2

img = cv2.imread("shapes.png")
sat = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[:, :, 1]
_, mask = cv2.threshold(sat, 80, 255, cv2.THRESH_BINARY)
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
print("contours found:", len(contours))
print("first contour:", contours[0].shape, "points; the first three:", contours[0][:3].reshape(-1, 2).tolist())
```

Форма контура — `(N, 1, 2)`: `N` точек, лишняя ось 1 досталась от C++-интерфейса; `reshape(-1, 2)` убирает её.

## Что можно измерить

| Функция | Что даёт |
|---|---|
| `cv2.contourArea(c)` | площадь в пикселях |
| `cv2.arcLength(c, True)` | периметр (`True` — контур замкнут) |
| `cv2.boundingRect(c)` | прямоугольник `(x, y, w, h)` вокруг объекта |
| `cv2.moments(c)` | моменты; центр — `(m10 / m00, m01 / m00)` |
| `cv2.approxPolyDP(c, eps, True)` | упрощённый многоугольник: точки ближе `eps` к прямой отбрасываются |

Упрощение особенно полезно: у треугольника останется 3 вершины, у прямоугольника 4, у круга — много. А **округлость** `4π·S / P²` равна 1 у круга и меньше у других фигур — второй признак формы.

```python
import numpy as np
import cv2

img = cv2.imread("shapes.png")
sat = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[:, :, 1]
_, mask = cv2.threshold(sat, 80, 255, cv2.THRESH_BINARY)
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

def describe(c):
    area = cv2.contourArea(c)
    perimeter = cv2.arcLength(c, True)
    vertices = len(cv2.approxPolyDP(c, 0.03 * perimeter, True))
    roundness = 4 * np.pi * area / perimeter ** 2
    if vertices == 3:
        kind = "triangle"
    elif vertices == 4:
        kind = "rectangle"
    else:
        kind = "circle" if roundness > 0.8 else "other"
    return area, vertices, roundness, kind

for c in sorted(contours, key=lambda c: cv2.boundingRect(c)[0]):     # left to right
    x, y, w, h = cv2.boundingRect(c)
    area, vertices, roundness, kind = describe(c)
    print(f"x={x:3} y={y:3} {w:3}x{h:<3} area {area:7.0f}  vertices {vertices:2}  roundness {roundness:.2f}  {kind}")
```

Порог упрощения задают долей периметра (здесь 3 %): тогда он подходит и маленьким, и большим фигурам.

## Подпишем находки

Нарисуем контуры и подписи прямо на снимке — так проверяют, что программа «увидела» именно то, что нужно:

```python
import numpy as np
import cv2
import matplotlib.pyplot as plt

img = cv2.imread("shapes.png")
sat = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[:, :, 1]
_, mask = cv2.threshold(sat, 80, 255, cv2.THRESH_BINARY)
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

out = img.copy()
counts = {}
for c in contours:
    perimeter = cv2.arcLength(c, True)
    vertices = len(cv2.approxPolyDP(c, 0.03 * perimeter, True))
    kind = {3: "triangle", 4: "rectangle"}.get(vertices, "circle")
    counts[kind] = counts.get(kind, 0) + 1
    m = cv2.moments(c)
    cx, cy = int(m["m10"] / m["m00"]), int(m["m01"] / m["m00"])
    cv2.drawContours(out, [c], -1, (0, 0, 0), 2)
    cv2.putText(out, kind, (cx - 35, cy + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
print(dict(sorted(counts.items())))

plt.figure(figsize=(8, 5.4))
plt.imshow(cv2.cvtColor(out, cv2.COLOR_BGR2RGB))
plt.axis("off")
plt.show()
```

Это и есть «классическое» компьютерное зрение: порог → морфология → контуры → признаки → правило. Оно быстро и понятно, но правила пишет человек. Если фигуры перекрываются, тени сильные, а фон пёстрый, правила ломаются — тогда учат нейросеть (части 7–11).

```quiz
? Что возвращает `cv2.findContours`?
+ список контуров (массивы точек границ) и иерархию вложенности
- маску с границами
- число объектов
> Число объектов — длина списка контуров.

? Как найти центр объекта по моментам?
+ (m10 / m00, m01 / m00)
- (m00, m00)
- середина ограничивающего прямоугольника всегда точнее
> m00 — площадь, m10 и m01 — «суммы координат».

? Сколько вершин даст `approxPolyDP` у треугольника при разумном eps?
= 3
> Точки на сторонах лежат почти на прямых и отбрасываются.

? Чему равна округлость 4π·S/P² у идеального круга?
= 1
> S = πr², P = 2πr: 4π·πr² / 4π²r² = 1.
```

## Практика

````task
id: ai-ex-4-report
title: Отчёт об объектах
---
На маске «насыщенность > 80» снимка `shapes.png` найдите внешние контуры. В строке ввода — минимальная площадь `min_area`: контуры меньше её не учитывайте. Напечатайте найденные объекты **сверху вниз**, а при одинаковом `y` — слева направо (по `boundingRect`), строкой `x y w h area`, где `area` — `cv2.contourArea`, округлённая до целого (`round`). Последней строкой — `total N`.
---starter
import cv2

img = cv2.imread("shapes.png")
min_area = float(input())
sat = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[:, :, 1]
_, mask = cv2.threshold(sat, 80, 255, cv2.THRESH_BINARY)
---solution
import cv2

img = cv2.imread("shapes.png")
min_area = float(input())
sat = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[:, :, 1]
_, mask = cv2.threshold(sat, 80, 255, cv2.THRESH_BINARY)
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
found = []
for c in contours:
    area = cv2.contourArea(c)
    if area >= min_area:
        x, y, w, h = cv2.boundingRect(c)
        found.append((y, x, w, h, round(area)))
for y, x, w, h, area in sorted(found):
    print(x, y, w, h, area)
print("total", len(found))
---tests
stdin: 100
stdout:
210 40 101 111 11000
380 40 81 91 3659
42 42 97 97 7329
524 45 72 71 3919
150 170 101 81 4067
440 180 161 81 12800
270 240 121 121 11410
470 290 141 111 7775
40 300 81 91 7200
total 9
===
stdin: 8000
stdout:
210 40 101 111 11000
440 180 161 81 12800
270 240 121 121 11410
total 3
---hint
Сортировка по `(y, x)` — сложите кортежи с `y` первым и вызовите `sorted`.
````

````task
id: ai-ex-4-classify
title: Распознать форму
---
В первой строке ввода — число вершин многоугольника `n`, далее `n` строк `x y` — его вершины по порядку. Нарисуйте его закрашенным белым (`cv2.fillPoly`) на чёрной маске 200 × 200, найдите контур и определите форму, как в уроке: упрощение с `eps = 0.03 · периметр`, 3 вершины — `triangle`, 4 — `rectangle`, иначе `circle`, если округлость больше 0,8, или `other`. Напечатайте `vertices V roundness R kind`, где `R` — с 2 знаками.
---starter
import numpy as np
import cv2

n = int(input())
points = np.array([input().split() for _ in range(n)], dtype=np.int32)
mask = np.zeros((200, 200), np.uint8)
---solution
import numpy as np
import cv2

n = int(input())
points = np.array([input().split() for _ in range(n)], dtype=np.int32)
mask = np.zeros((200, 200), np.uint8)
cv2.fillPoly(mask, [points], 255)
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
c = max(contours, key=cv2.contourArea)
area = cv2.contourArea(c)
perimeter = cv2.arcLength(c, True)
vertices = len(cv2.approxPolyDP(c, 0.03 * perimeter, True))
roundness = 4 * np.pi * area / perimeter ** 2
if vertices == 3:
    kind = "triangle"
elif vertices == 4:
    kind = "rectangle"
else:
    kind = "circle" if roundness > 0.8 else "other"
print("vertices", vertices, "roundness", round(float(roundness), 2), kind)
---tests
stdin: 3\n20 180\n180 180\n100 30
stdout:
vertices 3 roundness 0.54 triangle
===
stdin: 4\n30 40\n170 40\n170 150\n30 150
stdout:
vertices 4 roundness 0.77 rectangle
===
stdin: 5\n100 20\n180 80\n150 170\n50 170\n20 80
stdout:
vertices 5 roundness 0.78 other
---hint
`cv2.fillPoly(mask, [points], 255)` рисует многоугольник. Дальше — как в примере урока.
````
