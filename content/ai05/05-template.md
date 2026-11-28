---
id: ai-template
title: Поиск по шаблону
summary: matchTemplate — скользящее сравнение образца со всеми местами снимка; меры сходства; несколько совпадений по порогу; почему шаблон боится поворота и масштаба.
---

## Скользящее сравнение

Самый прямой способ найти образец на снимке: приложить его к **каждому** месту и сравнить пиксели. Это свёртка из урока 3.4, только вместо ядра — сам образец, а вместо суммы произведений — мера сходства. `cv2.matchTemplate` возвращает карту: значение в `(y, x)` — сходство образца, приложенного левым верхним углом в эту точку. Карта меньше снимка: `(H − h + 1) × (W − w + 1)`.

| Метод | Мера | Лучшее место |
|---|---|---|
| `TM_SQDIFF` | сумма квадратов разностей | минимум |
| `TM_CCORR_NORMED` | нормированная сумма произведений | максимум |
| `TM_CCOEFF_NORMED` | корреляция за вычетом средних, от −1 до 1 | максимум |

`TM_CCOEFF_NORMED` — обычный выбор: она не зависит от общей яркости и контраста, а 1 означает точное совпадение. Лучшее место даёт `cv2.minMaxLoc`: минимум, максимум и их координаты `(x, y)`.

```python
import cv2

img = cv2.imread("china.png", cv2.IMREAD_GRAYSCALE)
template = img[150:210, 300:380].copy()                   # cut a 80 x 60 piece: we know where it is
result = cv2.matchTemplate(img, template, cv2.TM_CCOEFF_NORMED)
low, high, low_at, high_at = cv2.minMaxLoc(result)
print("map:", result.shape, "for the image", img.shape)
print("best score", round(high, 3), "at x, y =", high_at)

darker = (img * 0.6).astype(img.dtype)                    # the same photo, 40 % darker
result = cv2.matchTemplate(darker, template, cv2.TM_CCOEFF_NORMED)
print("darker photo: best score", round(cv2.minMaxLoc(result)[1], 3), "at", cv2.minMaxLoc(result)[3])
```

Найдено точно там, где вырезали: `x = 300, y = 150`. И на затемнённом снимке — тоже: нормированная мера не замечает общего изменения яркости.

## Несколько совпадений

На `icons.png` — сетка букв, многие повторяются. Вырежем одну букву и найдём все такие же. Лучшее место теперь не одно: берём все места, где сходство выше порога. Рядом с каждым совпадением выше порога сразу несколько соседних пикселей карты, поэтому склеиваем их связными компонентами — одно пятно, одна находка.

```python
import numpy as np
import cv2
import matplotlib.pyplot as plt

img = cv2.imread("icons.png", cv2.IMREAD_GRAYSCALE)
template = img[22:76, 16:58]                              # the letter K in the top-left cell
h, w = template.shape
result = cv2.matchTemplate(img, template, cv2.TM_CCOEFF_NORMED)

for threshold in (0.5, 0.7, 0.9):
    spots = (result >= threshold).astype(np.uint8)
    n, _ = cv2.connectedComponents(spots)
    print(f"threshold {threshold}: {n - 1} found")

n, labels, stats, centers = cv2.connectedComponentsWithStats((result >= 0.7).astype(np.uint8))
shown = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
for x, y, *_ in stats[1:]:
    cv2.rectangle(shown, (int(x), int(y)), (int(x) + w, int(y) + h), (0, 0, 255), 3)
fig, axes = plt.subplots(1, 2, figsize=(12, 3.6))
axes[0].imshow(result, cmap="gray")
axes[0].set_title("similarity map")
axes[1].imshow(shown[:, :, ::-1])
axes[1].set_title("K found at 0.7")
for ax in axes:
    ax.axis("off")
plt.show()
```

На карте сходства яркие точки — места букв K; другие буквы со штрихами тоже немного «похожи» (серые пятна). При пороге 0,5 к пяти K примешиваются другие буквы, при 0,7 и 0,9 остаются ровно пять K: копии отличаются от образца только шумом. На настоящих фото копии различаются сильнее (свет, размытие), и слишком высокий порог теряет правильные находки — порог подбирают на примерах.

## Слабое место шаблона

Шаблон сравнивается пиксель в пиксель, поэтому он не узнаёт образец, который повернули или изменили в размере:

```python
import cv2

img = cv2.imread("icons.png", cv2.IMREAD_GRAYSCALE)
template = img[22:76, 16:58]
variants = {
    "same": template,
    "rotated 10°": cv2.warpAffine(template, cv2.getRotationMatrix2D((21, 27), 10, 1), (42, 54), borderValue=235),
    "rotated 30°": cv2.warpAffine(template, cv2.getRotationMatrix2D((21, 27), 30, 1), (42, 54), borderValue=235),
    "smaller x0.7": cv2.resize(template, None, fx=0.7, fy=0.7),
    "bigger x1.5": cv2.resize(template, None, fx=1.5, fy=1.5),
}
for name, t in variants.items():
    best = cv2.minMaxLoc(cv2.matchTemplate(img, t, cv2.TM_CCOEFF_NORMED))[1]
    print(f"{name:13}: best score {best:.2f}")
```

Поворот на 10° или масштаб в полтора раза снижают сходство примерно до 0,6 — порог 0,7 уже не проходит, буква «потеряна». Отсюда правило выбора: **шаблон** — когда вид объекта не меняется (значок на экране, деталь на конвейере под одной камерой, поле в бланке); **особые точки** (уроки 5.2–5.4) — когда объект поворачивается, приближается и снимается под углом.

```quiz
? Какого размера карта `matchTemplate` для снимка 100 × 200 и шаблона 10 × 20 (высота × ширина)?
+ 91 × 181
- 100 × 200
- 10 × 20
> (H − h + 1) × (W − w + 1): шаблон должен целиком помещаться в снимок.

? Где лучшее совпадение для `TM_SQDIFF`?
+ в минимуме карты
- в максимуме карты
- в центре карты
> Сумма квадратов разностей равна нулю при точном совпадении.

? Почему при пороге одно совпадение даёт несколько точек карты?
+ сдвиг на пиксель-другой от точного места почти не снижает сходство
- `matchTemplate` ищет каждую букву несколько раз
- из-за цвета
> Поэтому соседние точки склеивают в одно пятно или оставляют только локальные максимумы.

? Когда поиск по шаблону подходит хуже особых точек?
+ объект может повернуться или изменить размер
- объект всегда одинаковый и снят одной камерой
- нужно найти иконку на скриншоте
> Шаблон сравнивается пиксель в пиксель.
```

## Практика

````task
id: ai-ex-5-ssd
title: Шаблон вручную
---
В первой строке ввода — размеры снимка `H W`, далее `H` строк по `W` чисел; затем размеры шаблона `h w` и `h` строк по `w` чисел. Посчитайте карту суммы квадратов разностей **сами**, двумя циклами по положениям шаблона, и сверьте её с `cv2.matchTemplate(…, cv2.TM_SQDIFF)` (массивы `np.float32`). Напечатайте карту (строки целых чисел через пробел), затем `best x y` — положение минимума (при равенстве — первое при обходе строк сверху вниз) и `same as OpenCV: True` или `False`.
---starter
import numpy as np
import cv2

H, W = map(int, input().split())
img = np.array([input().split() for _ in range(H)], dtype=np.float32)
h, w = map(int, input().split())
tpl = np.array([input().split() for _ in range(h)], dtype=np.float32)
---solution
import numpy as np
import cv2

H, W = map(int, input().split())
img = np.array([input().split() for _ in range(H)], dtype=np.float32)
h, w = map(int, input().split())
tpl = np.array([input().split() for _ in range(h)], dtype=np.float32)
ssd = np.zeros((H - h + 1, W - w + 1), dtype=np.float32)
for y in range(H - h + 1):
    for x in range(W - w + 1):
        ssd[y, x] = ((img[y:y + h, x:x + w] - tpl) ** 2).sum()
for row in ssd:
    print(" ".join(str(int(v)) for v in row))
y, x = np.unravel_index(int(ssd.argmin()), ssd.shape)
print("best", int(x), int(y))
print("same as OpenCV:", bool(np.allclose(ssd, cv2.matchTemplate(img, tpl, cv2.TM_SQDIFF))))
---tests
stdin: 3 4\n0 0 0 0\n0 9 8 0\n0 7 9 0\n2 2\n9 8\n7 9
stdout:
194 150 227
135 0 150
best 1 1
same as OpenCV: True
===
stdin: 2 3\n1 2 3\n4 5 6\n1 2\n5 6
stdout:
32 18
2 0
best 1 1
same as OpenCV: True
---hint
Карта размером `(H − h + 1) × (W − w + 1)`; минимум и его место — `argmin` и `np.unravel_index`. Порядок индексов numpy — `(y, x)`.
````

````task
id: ai-ex-5-count-letters
title: Сосчитать буквы
---
На `icons.png` (в оттенках серого) буквы стоят в сетке: клетка в строке `r` и столбце `c` (с нуля) начинается в `x = 16 + 80·c`, `y = 22 + 85·r`, буква помещается в прямоугольник 42 × 54 (ширина × высота). В строке ввода — `r c t`: из этой клетки вырежьте шаблон, найдите его на всём снимке (`TM_CCOEFF_NORMED`), отметьте места со сходством не ниже `t` и склейте их связными компонентами. Напечатайте `found N` и затем клетки найденных копий (по левому верхнему углу пятна `stats`: строка `round((y − 22) / 85)`, столбец `round((x − 16) / 80)`), отсортированные, по строке `r c`.
---starter
import numpy as np
import cv2

img = cv2.imread("icons.png", cv2.IMREAD_GRAYSCALE)
r, c, t = input().split()
r, c, t = int(r), int(c), float(t)
---solution
import numpy as np
import cv2

img = cv2.imread("icons.png", cv2.IMREAD_GRAYSCALE)
r, c, t = input().split()
r, c, t = int(r), int(c), float(t)
x0, y0 = 16 + 80 * c, 22 + 85 * r
template = img[y0:y0 + 54, x0:x0 + 42]
result = cv2.matchTemplate(img, template, cv2.TM_CCOEFF_NORMED)
n, labels, stats, centers = cv2.connectedComponentsWithStats((result >= t).astype(np.uint8))
cells = sorted((round((int(y) - 22) / 85), round((int(x) - 16) / 80)) for x, y, *_ in stats[1:])
print("found", n - 1)
for row, col in cells:
    print(row, col)
---tests
stdin: 0 1 0.7
stdout:
found 10
0 1
0 2
0 6
1 3
1 4
1 7
2 1
2 4
4 0
4 4
===
stdin: 2 2 0.7
stdout:
found 7
0 4
1 2
2 2
2 7
4 1
4 3
4 5
---hint
Маска мест: `(result >= t).astype(np.uint8)`; `stats[1:]` — строки `x, y, ширина, высота, площадь` для каждого пятна, кроме фона.
````
