---
id: ai-cv-basics
title: Знакомство с OpenCV
summary: Чтение изображений в OpenCV и порядок каналов BGR, перевод цвета, рисование фигур и текста, сохранение, готовые фильтры вместо своих.
---

## OpenCV

**OpenCV** (*Open Source Computer Vision Library*) — самая известная библиотека компьютерного зрения: тысячи функций, написанных на C++ и очень быстрых. В Python она называется `cv2`, а изображения в ней — обычные массивы NumPy. Всё, что мы делали вручную в части 3, здесь есть готовым, и ещё много больше.

В учебнике появились два рисунка для этой части: `shapes.png` (цветные фигуры при неровном освещении) и `document.png` (лист с текстом, снятый под углом).

```python
import cv2

img = cv2.imread("shapes.png")
print(type(img), img.shape, img.dtype)
print("pixel at (90, 90):", img[90, 90])      # the centre of the red circle
gray = cv2.imread("shapes.png", cv2.IMREAD_GRAYSCALE)
print(gray.shape, gray.dtype)
```

## BGR, а не RGB

Центр красного круга напечатался как `[R G B]` наоборот: OpenCV по историческим причинам хранит каналы в порядке **BGR** — синий, зелёный, красный. matplotlib и Pillow ждут RGB. Поэтому перед показом через `plt.imshow` порядок меняют: `cv2.cvtColor(img, cv2.COLOR_BGR2RGB)` или срезом `img[:, :, ::-1]`.

```python
import cv2
import matplotlib.pyplot as plt

img = cv2.imread("shapes.png")
fig, axes = plt.subplots(1, 2, figsize=(10, 3.2))
axes[0].imshow(img)                                  # wrong: channels swapped
axes[0].set_title("BGR shown as RGB")
axes[1].imshow(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
axes[1].set_title("converted to RGB")
for ax in axes:
    ax.axis("off")
plt.show()
```

`cv2.cvtColor` переводит и в другие пространства: `COLOR_BGR2GRAY`, `COLOR_BGR2HSV` (часть 3), `COLOR_BGR2LAB`.

## Рисование

Функции рисования меняют массив **на месте** и принимают координаты как `(x, y)` — сначала столбец, потом строка, в отличие от индексов массива `[строка, столбец]`. Цвет — тройка BGR, толщина `-1` — закрасить фигуру.

```python
import numpy as np
import cv2
import matplotlib.pyplot as plt

canvas = np.full((200, 320, 3), 255, np.uint8)
cv2.rectangle(canvas, (20, 20), (140, 110), (0, 160, 0), 3)           # green frame
cv2.circle(canvas, (230, 70), 45, (0, 0, 255), -1)                    # filled red circle (BGR!)
cv2.line(canvas, (20, 150), (300, 180), (255, 0, 0), 2)               # blue line
cv2.putText(canvas, "OpenCV", (90, 145), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (40, 40, 40), 2)
cv2.imwrite("drawing.png", canvas)
print("pixel inside the circle:", canvas[70, 230])

plt.imshow(cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB))
plt.axis("off")
plt.show()
```

Файл, записанный `cv2.imwrite`, учебник тоже показывает под выводом. Рисование пригодится, чтобы отмечать найденные объекты: рамки, контуры, подписи.

## Готовые фильтры

Свёртку, размытие и Собеля из части 3 OpenCV делает одной функцией и в десятки раз быстрее:

| Функция | Что делает |
|---|---|
| `cv2.blur(img, (k, k))` | размытие средним |
| `cv2.GaussianBlur(img, (k, k), sigma)` | гауссово размытие (`k` нечётное; `sigma=0` — подобрать по `k`) |
| `cv2.medianBlur(img, k)` | медианный фильтр |
| `cv2.filter2D(img, -1, kernel)` | свёртка с любым ядром |
| `cv2.Sobel(img, cv2.CV_64F, 1, 0)` | производная по `x` |
| `cv2.resize(img, (w, h))` | изменение размера (внимание: сначала ширина!) |

```python
import numpy as np
import cv2

gray = cv2.imread("shapes.png", cv2.IMREAD_GRAYSCALE)
blurred = cv2.GaussianBlur(gray, (7, 7), 0)
median = cv2.medianBlur(gray, 5)
small = cv2.resize(gray, (160, 107))
print("noise (std of a flat patch):", round(float(gray[200:230, 5:35].std()), 2),
      "->", round(float(blurred[200:230, 5:35].std()), 2))
print(small.shape)

sharpen = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], dtype=np.float32)
sharp = cv2.filter2D(gray, -1, sharpen)          # -1: keep the input type (uint8, clipped)
print(sharp.dtype, sharp.min(), sharp.max())
```

> [!WARNING]
> В OpenCV размеры задают как `(ширина, высота)`, а форма массива — `(высота, ширина)`. `cv2.resize(img, (160, 107))` даёт массив формы `(107, 160)`.

```quiz
? В каком порядке хранит цвета изображение, прочитанное `cv2.imread`?
- RGB
+ BGR
- HSV
> Поэтому для `plt.imshow` его переводят в RGB.

? Какая форма массива получится после `cv2.resize(img, (300, 200))`?
- (300, 200, 3)
+ (200, 300, 3)
> OpenCV принимает (ширина, высота), а форма массива — (высота, ширина, каналы).

? Что означает толщина `-1` в `cv2.circle(img, center, r, color, -1)`?
+ закрасить круг целиком
- нарисовать пунктир
- ошибка
> Отрицательная толщина — заливка.

? Как в OpenCV задать красный цвет?
- (255, 0, 0)
+ (0, 0, 255)
> Порядок BGR: синий, зелёный, красный.
```

## Практика

````task
id: ai-ex-4-quadrants
title: Яркость по четвертям
---
Загрузите `document.png` в оттенках серого (`cv2.IMREAD_GRAYSCALE`). Разделите снимок на четыре четверти (половины по высоте и ширине, при нечётном размере середина — `h // 2`, `w // 2`) и напечатайте среднюю яркость каждой с 1 знаком в порядке: левая верхняя, правая верхняя, левая нижняя, правая нижняя — одной строкой через пробел. Второй строкой — название самой тёмной четверти: `darkest top-left` / `top-right` / `bottom-left` / `bottom-right`.
---starter
import cv2

gray = cv2.imread("document.png", cv2.IMREAD_GRAYSCALE)
h, w = gray.shape
---solution
import cv2

gray = cv2.imread("document.png", cv2.IMREAD_GRAYSCALE)
h, w = gray.shape
parts = {
    "top-left": gray[:h // 2, :w // 2],
    "top-right": gray[:h // 2, w // 2:],
    "bottom-left": gray[h // 2:, :w // 2],
    "bottom-right": gray[h // 2:, w // 2:],
}
means = {name: round(float(p.mean()), 1) for name, p in parts.items()}
print(*means.values())
print("darkest", min(means, key=means.get))
---tests
stdout:
79.7 50.8 77.5 53.0
darkest top-right
---hint
Четверть — срез, например `gray[:h // 2, w // 2:]`; средняя — `mean()`. Самую тёмную найдёт `min(словарь, key=словарь.get)`.
````

````task
id: ai-ex-4-blur-noise
title: Сколько шума убирает размытие
---
Загрузите `shapes.png` в оттенках серого. Шум удобно оценить по однородному участку фона — строки 200…229, столбцы 5…34 (`gray[200:230, 5:35]`): его стандартное отклонение. В строке ввода — нечётные размеры ядра через пробел. Для каждого `k` примените `cv2.GaussianBlur(gray, (k, k), 0)` и напечатайте `k std` (2 знака). Первой строкой напечатайте `0 std` для исходного снимка.
---starter
import cv2

gray = cv2.imread("shapes.png", cv2.IMREAD_GRAYSCALE)
sizes = list(map(int, input().split()))
---solution
import cv2

gray = cv2.imread("shapes.png", cv2.IMREAD_GRAYSCALE)
sizes = list(map(int, input().split()))
print(0, round(float(gray[200:230, 5:35].std()), 2))
for k in sizes:
    blurred = cv2.GaussianBlur(gray, (k, k), 0)
    print(k, round(float(blurred[200:230, 5:35].std()), 2))
---tests
stdin: 3 5 9
stdout:
0 2.9
3 1.39
5 1.17
9 1.01
===
stdin: 15
stdout:
0 2.9
15 0.85
---rules
require /GaussianBlur/ Use cv2.GaussianBlur.
---hint
Стандартное отклонение участка — `patch.std()`; размытие — `cv2.GaussianBlur(gray, (k, k), 0)`.
````
