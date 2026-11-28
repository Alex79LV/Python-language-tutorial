---
id: ai-canny
title: Детектор границ Кэнни и преобразование Хафа
summary: Четыре шага алгоритма Кэнни, роль двух порогов и предварительного размытия; поиск кругов и прямых преобразованием Хафа.
---

## Алгоритм Кэнни

В части 3 мы получили границы оператором Собеля и порогом — толстые и рваные. **Алгоритм Кэнни** (1986) до сих пор — стандартный детектор границ. Его шаги:

1. **Сглаживание** гауссовым фильтром — гасит шум.
2. **Градиент** Собелем: величина и направление.
3. **Утончение** (*non-maximum suppression*): на каждой границе остаётся одна линия толщиной в пиксель — точки, где величина градиента максимальна поперёк границы.
4. **Два порога** (*hysteresis*): сильные точки (выше верхнего порога) — граница; слабые (между порогами) — граница, только если соединены с сильными; остальное отбрасывается. Так границы получаются непрерывными, а одиночный шум не проходит.

```python
import cv2
import matplotlib.pyplot as plt

gray = cv2.imread("china.png", cv2.IMREAD_GRAYSCALE)
blurred = cv2.GaussianBlur(gray, (5, 5), 0)
variants = {
    "Canny 50/150": cv2.Canny(blurred, 50, 150),
    "Canny 100/250": cv2.Canny(blurred, 100, 250),
    "no blur 50/150": cv2.Canny(gray, 50, 150),
}
for name, edges in variants.items():
    print(f"{name:15}: {(edges > 0).mean():.4f} of pixels are edges")

fig, axes = plt.subplots(1, 3, figsize=(12, 2.9))
for ax, (name, edges) in zip(axes, variants.items()):
    ax.imshow(edges, cmap="gray")
    ax.set_title(name)
    ax.axis("off")
plt.show()
```

Обычно верхний порог берут в 2–3 раза больше нижнего. Выше пороги — только самые резкие границы; без размытия — много мелочи от текстур и шума.

## Преобразование Хафа: прямые и круги

Границы — это отдельные точки. Чтобы найти **фигуры** — прямые, окружности, — используют **преобразование Хафа**. Идея: каждая точка границы «голосует» за все прямые (или окружности), которые могли бы через неё пройти. Фигура, набравшая много голосов, существует на снимке.

Найдём круги на `shapes.png`. `cv2.HoughCircles` сама вызывает Кэнни внутри (`param1` — его верхний порог), а `param2` — сколько голосов нужно окружности: меньше — найдёт больше, но и ложных. Жёлтый круг на сером фоне малоконтрастный: с `param1=100` его граница не проходит порог Кэнни и круг теряется, поэтому здесь `param1=60`.

```python
import numpy as np
import cv2
import matplotlib.pyplot as plt

img = cv2.imread("shapes.png")
gray = cv2.medianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 5)
circles = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, dp=1, minDist=40,
                           param1=60, param2=30, minRadius=20, maxRadius=80)
circles = np.round(circles[0]).astype(np.int64)
for x, y, r in sorted(circles.tolist()):
    print(f"circle at ({x}, {y}), radius {r}")

out = img.copy()
for x, y, r in circles:
    cv2.circle(out, (int(x), int(y)), int(r), (0, 0, 0), 3)
plt.imshow(cv2.cvtColor(out, cv2.COLOR_BGR2RGB))
plt.axis("off")
plt.show()
```

Сравните найденное с тем, как картинка рисовалась: круги с центрами `(90, 90)`, `(330, 300)`, `(560, 80)` и радиусами 48, 60, 35. Прямоугольники и треугольники не набрали достаточно голосов «за окружность» — их границы на окружности не ложатся.

Для прямых есть `cv2.HoughLinesP` — она возвращает отрезки `(x1, y1, x2, y2)`: так находят линии разметки на дороге или края листа.

```quiz
? Зачем алгоритму Кэнни два порога?
+ слабые точки границы сохраняются, только если связаны с сильными — линии непрерывны, шум отсекается
- один порог для x, другой для y
- для двух каналов цвета
> Это называется гистерезисом.

? Что делает шаг утончения?
+ оставляет на границе линию толщиной в один пиксель
- убирает шум
- соединяет разрывы
> Сохраняются только точки максимума градиента поперёк границы.

? Как изменится число найденных границ, если повысить оба порога Кэнни?
+ уменьшится
- увеличится
- не изменится
> Проходят только самые резкие перепады.

? Как работает преобразование Хафа?
+ точки границ голосуют за все фигуры, проходящие через них; побеждают фигуры с большим числом голосов
- сравнивает снимок с шаблоном круга
- ищет пиксели заданного цвета
> Голосование идёт в пространстве параметров фигуры: для окружности это (x, y, r).
```

## Практика

````task
id: ai-ex-4-canny
title: Пороги Кэнни
---
Загрузите `flower.png` в оттенках серого и размойте `cv2.GaussianBlur(gray, (5, 5), 0)`. В строке ввода — пары порогов `low:high` через пробел. Для каждой пары напечатайте `low high count`, где `count` — число пикселей границ (ненулевых в результате `cv2.Canny`).
---starter
import cv2

gray = cv2.imread("flower.png", cv2.IMREAD_GRAYSCALE)
blurred = cv2.GaussianBlur(gray, (5, 5), 0)
---solution
import cv2

gray = cv2.imread("flower.png", cv2.IMREAD_GRAYSCALE)
blurred = cv2.GaussianBlur(gray, (5, 5), 0)
for pair in input().split():
    low, high = map(int, pair.split(":"))
    edges = cv2.Canny(blurred, low, high)
    print(low, high, int((edges > 0).sum()))
---tests
stdin: 50:150 100:200 200:400
stdout:
50 150 8271
100 200 5664
200 400 2018
===
stdin: 10:30
stdout:
10 30 16208
---rules
require /cv2\.Canny/ Use cv2.Canny.
---hint
`"50:150".split(":")` даёт две строки; число ненулевых — `(edges > 0).sum()` или `cv2.countNonZero(edges)`.
````

````task
id: ai-ex-4-hough
title: Сколько кругов
---
Найдите круги на `shapes.png`: серый снимок, `cv2.medianBlur(…, 5)`, затем `cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, dp=1, minDist=40, param1=60, param2=P, minRadius=20, maxRadius=80)`. В строке ввода — значение `P`. Напечатайте число найденных кругов (`HoughCircles` возвращает `None`, если ничего не нашла) и, если они есть, радиус самого большого, округлённый до целого: `circles N largest R` или `circles 0`.
---starter
import numpy as np
import cv2

img = cv2.imread("shapes.png")
gray = cv2.medianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 5)
p = int(input())
---solution
import numpy as np
import cv2

img = cv2.imread("shapes.png")
gray = cv2.medianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 5)
p = int(input())
circles = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, dp=1, minDist=40,
                           param1=60, param2=p, minRadius=20, maxRadius=80)
if circles is None:
    print("circles 0")
else:
    radii = circles[0][:, 2]
    print("circles", len(radii), "largest", int(round(float(radii.max()))))
---tests
stdin: 30
stdout:
circles 3 largest 60
===
stdin: 90
stdout:
circles 0
---hint
Результат — массив формы `(1, N, 3)`: `circles[0]` — строки `x, y, r`. Проверьте `circles is None` до обращения к нему.
````
