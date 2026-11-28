---
id: ai-threshold
title: Пороги: от снимка к маске
summary: Простой порог, порог Оцу, адаптивный порог при неровном освещении; выбор канала для порога (насыщенность вместо яркости).
---

## Бинарное изображение

Чтобы найти и сосчитать объекты, снимок обычно превращают в **бинарный**: объект — белый (255), фон — чёрный (0). Простейший способ — **порог**: пиксели ярче `t` становятся белыми. В OpenCV это `cv2.threshold`, она возвращает пару: использованный порог и результат.

```python
import numpy as np
import cv2

row = np.array([[10, 60, 120, 128, 129, 200, 250]], dtype=np.uint8)
t, binary = cv2.threshold(row, 128, 255, cv2.THRESH_BINARY)        # > 128 -> 255
_, inverse = cv2.threshold(row, 128, 255, cv2.THRESH_BINARY_INV)   # > 128 -> 0
print(t, binary, inverse)
```

`THRESH_BINARY_INV` нужен, когда объекты **темнее** фона — например, текст на бумаге.

## Порог Оцу

Какой порог выбрать? Если на гистограмме два «горба» — фон и объекты, — хороший порог лежит во впадине между ними. **Метод Оцу** находит его автоматически: перебирает все пороги и выбирает тот, при котором две группы пикселей внутри себя наиболее однородны (минимальна суммарная дисперсия). Порог передают нулём и добавляют флаг `THRESH_OTSU`:

```python
import numpy as np
import cv2

pixels = np.array([[20, 25, 30, 22, 28, 200, 210, 190, 205, 215]], dtype=np.uint8)
t, binary = cv2.threshold(pixels, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
print("Otsu threshold:", t)
print(binary)
```

## Когда одного порога мало

Сфотографированный лист с тенью: слева бумага яркая (около 155), справа заметно темнее (около 130). Порог, подобранный по светлой части, — например, 150 — справа считает «тёмной» уже всю бумагу. Оцу выбирает порог по гистограмме всего снимка и здесь справляется, потому что тень не очень глубокая; в глубокой тени не справится и он:

```python
import cv2
import matplotlib.pyplot as plt

gray = cv2.imread("document.png", cv2.IMREAD_GRAYSCALE)
_, fixed = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)
t, otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
adaptive = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                 cv2.THRESH_BINARY, 31, 10)
print("Otsu threshold:", t)

fig, axes = plt.subplots(2, 2, figsize=(10, 6.8))
for ax, image, title in zip(axes.ravel(), (gray, fixed, otsu, adaptive),
                            ("photo", "fixed t = 150", f"Otsu, t = {t:g}", "adaptive")):
    ax.imshow(image, cmap="gray")
    ax.set_title(title)
    ax.axis("off")
plt.show()
```

**Адаптивный порог** считает свой порог для каждого пикселя — по окрестности (здесь 31 × 31): пиксель белый, если он ярче взвешенного среднего окрестности минус `C` (здесь 10). Тень меняется медленно, а внутри окна она почти одинакова — поэтому текст отделяется при любой глубине тени. Параметры: размер окна (нечётный, больше «буквы») и `C` (чем больше, тем меньше ложных точек на чистой бумаге).

## Какой канал брать

Порог по яркости не единственный вариант. На `shapes.png` фигуры разноцветные, а освещение неровное: тёмно-синий круг и серый фон в правой части по яркости почти одинаковы. Зато фон **серый** — у него почти нет насыщенности, а у фигур она высокая. Порог по каналу S из HSV отделяет их сразу:

```python
import numpy as np
import cv2
import matplotlib.pyplot as plt

img = cv2.imread("shapes.png")
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
saturation = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[:, :, 1]

_, by_gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
_, by_sat = cv2.threshold(saturation, 80, 255, cv2.THRESH_BINARY)
print("white share: by gray", round(float((by_gray > 0).mean()), 3), " by saturation", round(float((by_sat > 0).mean()), 3))

fig, axes = plt.subplots(1, 2, figsize=(10, 3.2))
for ax, image, title in zip(axes, (by_gray, by_sat), ("Otsu on brightness", "saturation > 80")):
    ax.imshow(image, cmap="gray")
    ax.set_title(title)
    ax.axis("off")
plt.show()
```

Выбор признака, по которому объект лучше всего отличается от фона, — половина успеха в классическом зрении. В нейросетях этот выбор делает сама сеть.

```quiz
? Что делает метод Оцу?
+ автоматически выбирает порог, лучше всего делящий пиксели на две группы
- считает порог для каждого пикселя отдельно
- убирает шум
> Он ищет впадину между двумя «горбами» гистограммы.

? Когда нужен адаптивный порог?
+ когда освещение неровное и один порог не подходит ко всему снимку
- когда снимок цветной
- когда объектов много
> Порог считается по окрестности каждого пикселя.

? Текст тёмный на светлой бумаге. Какой флаг сделает буквы белыми?
- THRESH_BINARY
+ THRESH_BINARY_INV
> INV — инверсия: тёмное становится белым.

? Почему фигуры на сером фоне удобно отделять по насыщенности?
+ у серого фона насыщенность близка к нулю, а у цветных фигур высокая
- насыщенность не зависит от цвета
- канал S всегда ярче
> Насыщенность почти не меняется от неровного освещения, в отличие от яркости.
```

## Практика

````task
id: ai-ex-4-otsu
title: Порог Оцу
---
В строке ввода — яркости пикселей (0–255). Найдите порог Оцу (`cv2.threshold` с `THRESH_OTSU`; массив сделайте формы `(1, n)` и типа `uint8`) и напечатайте: `threshold t` (целым числом), затем бинарный результат одной строкой из нулей и единиц (1 — пиксель ярче порога), например `0011`.
---starter
import numpy as np
import cv2

pixels = np.array([input().split()], dtype=np.uint8)
---solution
import numpy as np
import cv2

pixels = np.array([input().split()], dtype=np.uint8)
t, binary = cv2.threshold(pixels, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
print("threshold", int(t))
print("".join("1" if v else "0" for v in binary[0]))
---tests
stdin: 20 25 30 22 28 200 210 190 205 215
stdout:
threshold 30
0000011111
===
stdin: 0 10 100 110 120 250
stdout:
threshold 120
000001
---rules
require /THRESH_OTSU/ Use Otsu's method.
---hint
`t, binary = cv2.threshold(pixels, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)`. Значения `binary` — 0 или 255.
````

````task
id: ai-ex-4-shadow
title: Текст в тени
---
Загрузите `document.png` в оттенках серого. Сделайте две маски «тёмных» пикселей: общим порогом 150 (`cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY_INV)`) и адаптивным порогом `cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 31, 10)`. Для обеих напечатайте долю белых пикселей в **левой** и **правой** половине листа — прямоугольниках строк 120…249 и столбцов 230…319 (левый) и 330…419 (правый), по 3 знака: `global L R` и `adaptive L R`.
---starter
import cv2

gray = cv2.imread("document.png", cv2.IMREAD_GRAYSCALE)
left = (slice(120, 250), slice(230, 320))
right = (slice(120, 250), slice(330, 420))
---solution
import cv2

gray = cv2.imread("document.png", cv2.IMREAD_GRAYSCALE)
left = (slice(120, 250), slice(230, 320))
right = (slice(120, 250), slice(330, 420))
_, glob = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY_INV)
adapt = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 31, 10)
for name, mask in (("global", glob), ("adaptive", adapt)):
    l = (mask[left] > 0).mean()
    r = (mask[right] > 0).mean()
    print(name, round(float(l), 3), round(float(r), 3))
---tests
stdout:
global 0.495 0.998
adaptive 0.33 0.344
---hint
Срез по паре `slice` работает как `mask[120:250, 230:320]`. Доля белых — `(mask[...] > 0).mean()`. Сравните числа: на светлой половине оба порога близки, а в тени общий порог считает «тёмным» почти всё.
````
