---
id: ai-histogram
title: Гистограмма, яркость и контраст
summary: Гистограмма яркостей, линейное растяжение контраста, гамма-коррекция, эквализация гистограммы через накопленную сумму.
---

## Гистограмма

**Гистограмма** яркости — сколько пикселей имеет каждое значение 0…255. По ней сразу видно, тёмный снимок или светлый, контрастный или «блёклый». `np.bincount` считает, сколько раз встречается каждое целое число:

```python
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image

gray = np.asarray(Image.open("china.png").convert("L"))
hist = np.bincount(gray.ravel(), minlength=256)
print("pixels:", hist.sum(), " darkest value:", gray.min(), " brightest:", gray.max())
print("most frequent value:", hist.argmax(), "occurs", hist.max(), "times")

fig, axes = plt.subplots(1, 2, figsize=(10, 2.8))
axes[0].imshow(gray, cmap="gray", vmin=0, vmax=255)
axes[0].axis("off")
axes[1].bar(np.arange(256), hist, width=1.0)
axes[1].set_title("histogram")
plt.show()
```

`ravel()` вытягивает картинку в одну строку: для гистограммы положение пикселя неважно.

## Яркость и контраст

Яркость — сдвиг всех значений, контраст — их растяжение относительно середины. Простейшее преобразование: `new = a·old + b`, с обрезкой результата в 0…255 (`np.clip`) и переводом в `uint8`. Если снимок блёклый — значения занимают узкую полосу, например 60…190, — **линейное растяжение** переводит самое тёмное значение в 0, а самое светлое в 255:

```python
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image

gray = np.asarray(Image.open("flower.png").convert("L")).astype(np.float64)
dull = 70 + gray * 0.45                         # make a washed-out version: values 70..185
low, high = dull.min(), dull.max()
stretched = (dull - low) / (high - low) * 255
print("dull:", round(low, 1), round(high, 1), " stretched:", stretched.min(), stretched.max())

fig, axes = plt.subplots(1, 2, figsize=(9, 2.8))
for ax, image, title in zip(axes, (dull, stretched), ("washed out", "stretched")):
    ax.imshow(image, cmap="gray", vmin=0, vmax=255)
    ax.set_title(title)
    ax.axis("off")
plt.show()
```

Реальные программы берут не минимум и максимум, а, например, 1-й и 99-й процентили (`np.percentile`), чтобы один яркий блик не испортил растяжение.

## Гамма-коррекция

Линейное преобразование меняет всё одинаково. **Гамма-коррекция** — нелинейное: `new = 255 · (old / 255) ** γ`. При `γ < 1` тёмные участки становятся светлее, а светлые почти не меняются — так «вытягивают» тени. При `γ > 1` — наоборот.

```python
import numpy as np

values = np.array([0, 32, 64, 128, 192, 255], dtype=np.float64)
for gamma in (0.5, 1.0, 2.0):
    print(f"gamma {gamma}:", np.round(255 * (values / 255) ** gamma).astype(np.int64))
```

## Эквализация гистограммы

**Эквализация** растягивает яркости так, чтобы каждое значение встречалось примерно одинаково часто. Новая яркость пикселя — доля пикселей, которые **не ярче** его, умноженная на 255. Эту долю даёт **накопленная сумма** гистограммы (`np.cumsum`):

```python
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image

gray = np.asarray(Image.open("china.png").convert("L"))
hist = np.bincount(gray.ravel(), minlength=256)
cdf = np.cumsum(hist) / gray.size              # share of pixels with value <= v
lut = np.round(cdf * 255).astype(np.uint8)     # a lookup table: old value -> new value
equalized = lut[gray]                           # fancy indexing applies the table to every pixel
print("before: std", round(float(gray.std()), 2), " after: std", round(float(equalized.std()), 2))

fig, axes = plt.subplots(2, 2, figsize=(9, 5))
axes[0, 0].imshow(gray, cmap="gray", vmin=0, vmax=255)
axes[0, 1].imshow(equalized, cmap="gray", vmin=0, vmax=255)
axes[1, 0].bar(np.arange(256), hist, width=1.0)
axes[1, 1].bar(np.arange(256), np.bincount(equalized.ravel(), minlength=256), width=1.0)
for ax in axes[0]:
    ax.axis("off")
plt.show()
```

Здесь пригодился приём **таблицы преобразования** (*lookup table*): для каждого из 256 старых значений новое значение считается один раз, а потом `lut[gray]` применяет таблицу ко всем пикселям — быстро и без цикла. В OpenCV эквализация — функция `cv2.equalizeHist` (часть 4).

```quiz
? Что показывает гистограмма яркости?
+ сколько пикселей имеет каждое значение яркости
- где на снимке находятся яркие пиксели
- среднюю яркость каждой строки
> Положение пикселей в гистограмме не учитывается.

? Снимок занимает яркости 60…190. Во что линейное растяжение переведёт значение 125?
- 125
+ около 127
- 190
> (125 − 60) / (190 − 60) · 255 = 127,5.

? Как изменятся тёмные участки при гамма-коррекции с γ = 0,5?
+ станут светлее
- станут темнее
- не изменятся
> (0,25)^0,5 = 0,5: значение 64 превращается примерно в 128.

? Что делает `lut[gray]`, если `lut` — массив из 256 чисел?
+ заменяет каждый пиксель значением из таблицы по его яркости
- выбирает 256 первых пикселей
- считает гистограмму
> Fancy indexing: яркость пикселя служит номером в таблице.
```

## Практика

````task
id: ai-ex-3-histogram
title: Гистограмма по интервалам
---
В первой строке ввода — число интервалов `bins` (делитель 256), во второй — яркости пикселей. Разбейте диапазон 0…255 на `bins` равных интервалов и напечатайте, сколько пикселей попало в каждый (массив). Второй строкой — `peak i` — номер самого заполненного интервала (если таких несколько — первый).
---starter
import numpy as np

bins = int(input())
pixels = np.array(input().split(), dtype=np.int64)
---solution
import numpy as np

bins = int(input())
pixels = np.array(input().split(), dtype=np.int64)
width = 256 // bins
counts = np.bincount(pixels // width, minlength=bins)
print(counts)
print("peak", counts.argmax())
---tests
stdin: 4\n0 10 70 80 90 130 200 250 255
stdout:
[2 3 1 3]
peak 1
===
stdin: 2\n1 2 3 200
stdout:
[3 1]
peak 0
---rules
forbid /\bfor\b|\bwhile\b/ Count without loops: integer division and np.bincount.
---hint
Номер интервала пикселя — `pixels // (256 // bins)`; `np.bincount(…, minlength=bins)` считает, сколько раз встречается каждый номер.
````

````task
id: ai-ex-3-stretch
title: Растяжение контраста
---
В строке ввода — яркости пикселей (не все одинаковые). Растяните контраст линейно: минимальное значение → 0, максимальное → 255, остальные — пропорционально; результат округлите (`np.round`) и переведите в `uint8`. Напечатайте результат и строку `mean before after` со средними до и после, по 2 знака.
---starter
import numpy as np

pixels = np.array(input().split(), dtype=np.float64)
---solution
import numpy as np

pixels = np.array(input().split(), dtype=np.float64)
low, high = pixels.min(), pixels.max()
out = np.round((pixels - low) / (high - low) * 255).astype(np.uint8)
print(out)
print("mean", round(float(pixels.mean()), 2), round(float(out.mean()), 2))
---tests
stdin: 60 100 125 190
stdout:
[  0  78 128 255]
mean 118.75 115.25
===
stdin: 10 11 12 13 14
stdout:
[  0  64 128 191 255]
mean 12.0 127.6
---hint
`(pixels - low) / (high - low)` даёт значения от 0 до 1; умножьте на 255 и округлите.
````
