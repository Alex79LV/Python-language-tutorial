---
id: ai-color
title: Цвет и цветовые пространства
summary: Каналы RGB по отдельности, перевод в оттенки серого, цветовое пространство HSV и выделение объекта по цвету маской.
---

## Три канала по отдельности

Цветной снимок — три слоя яркости: красный, зелёный и синий. Каждый слой — обычная серая картинка: там, где цвета много, она светлая.

```python
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image

img = np.asarray(Image.open("flower.png"))
fig, axes = plt.subplots(1, 4, figsize=(11, 2.4))
axes[0].imshow(img)
axes[0].set_title("RGB")
for ax, c, name in zip(axes[1:], range(3), ("R", "G", "B")):
    ax.imshow(img[:, :, c], cmap="gray", vmin=0, vmax=255)
    ax.set_title(f"{name}: mean {img[:, :, c].mean():.1f}")
for ax in axes:
    ax.axis("off")
plt.show()
```

## Оттенки серого

Многие алгоритмы зрения работают с одним каналом — **яркостью**. Её считают взвешенной суммой каналов: глаз сильнее всего чувствует зелёный и слабее всего синий. Стандартные веса (ITU-R BT.601) — `0.299 R + 0.587 G + 0.114 B`:

```python
import numpy as np
from PIL import Image

img = np.asarray(Image.open("china.png")).astype(np.float64)
gray = img @ np.array([0.299, 0.587, 0.114])        # weighted sum over the last axis
gray = np.round(gray).astype(np.uint8)
print(gray.shape, gray.dtype, gray.min(), gray.max())

# Pillow does the same conversion with mode "L"
gray_pil = np.asarray(Image.open("china.png").convert("L"))
print("pixels that differ by more than 1:", int(np.sum(np.abs(gray.astype(np.int64) - gray_pil) > 1)))
```

Простое среднее `(R + G + B) / 3` тоже даёт серую картинку, но зелёная трава в ней выглядит темнее, чем мы её видим.

## HSV: оттенок отдельно от яркости

В RGB «красный» прячется сразу в трёх числах, и при смене освещения меняются все три. Пространство **HSV** раскладывает цвет иначе:

- **H** (*hue*, оттенок) — «какой цвет» по кругу: красный, жёлтый, зелёный, голубой, синий, пурпурный, снова красный;
- **S** (*saturation*, насыщенность) — насколько цвет чистый, а не серый;
- **V** (*value*, яркость) — насколько он светлый.

В OpenCV для 8-битных картинок оттенок записан числом **0…179** (половина градусов круга: 0 — красный, 30 — жёлтый, 60 — зелёный, 120 — синий), насыщенность и яркость — 0…255. Перевод — одна функция:

```python
import numpy as np
import cv2
from PIL import Image

pixels = np.array([[[255, 0, 0], [255, 255, 0], [0, 255, 0], [0, 0, 255], [128, 128, 128]]], dtype=np.uint8)
hsv = cv2.cvtColor(pixels, cv2.COLOR_RGB2HSV)
for rgb, (h, s, v) in zip(pixels[0], hsv[0]):
    print(f"RGB {str(rgb):16} -> H {h:3} S {s:3} V {v:3}")
```

У серого пикселя насыщенность 0: оттенка у него нет.

## Объект по цвету

Чтобы найти объект определённого цвета, достаточно выбрать пиксели с нужным оттенком и достаточной насыщенностью — построить **маску** (часть 1). Найдём на снимке цветка жёлтые и оранжевые лепестки:

```python
import numpy as np
import matplotlib.pyplot as plt
import cv2
from PIL import Image

img = np.asarray(Image.open("flower.png"))
hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
h, s, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
mask = (h >= 10) & (h <= 35) & (s > 100) & (v > 80)      # orange to yellow, saturated, not dark
print(f"share of the image: {mask.mean():.3f}")

highlighted = img.copy()
highlighted[~mask] = (highlighted[~mask] * 0.25).astype(np.uint8)   # dim everything else

fig, axes = plt.subplots(1, 3, figsize=(11, 2.6))
for ax, picture, title in zip(axes, (img, mask, highlighted), ("image", "mask", "selected")):
    ax.imshow(picture, cmap="gray" if picture.ndim == 2 else None)
    ax.set_title(title)
    ax.axis("off")
plt.show()
```

Так работают простые системы зрения: найти мяч по цвету, отделить зелёный фон, отследить маркер. Пороги подбирают под освещение и камеру.

> [!WARNING]
> Красный цвет лежит на обоих концах круга оттенков: и около 0, и около 179. Маска для красного — объединение двух условий: `(h <= 10) | (h >= 170)`.

```quiz
? Почему в сером изображении зелёный канал имеет наибольший вес?
+ глаз сильнее всего чувствует зелёный свет
- в фотографиях больше всего зелёного
- так проще считать
> Веса 0,299, 0,587, 0,114 подобраны под чувствительность глаза.

? Что хранит компонента H в HSV?
+ оттенок — положение цвета на цветовом круге
- яркость
- насыщенность
> Hue — оттенок; S — насыщенность, V — яркость.

? Какая насыщенность у серого пикселя?
= 0
> Серый — это отсутствие оттенка.

? Почему красный выделяют двумя условиями по H?
+ красный находится на обоих концах круга оттенков: около 0 и около 179
- в OpenCV два красных канала
- одного условия недостаточно для точности
> Круг оттенков замыкается: 179 и 0 — соседи.
```

## Практика

````task
id: ai-ex-3-gray
title: Яркость пикселей
---
В первой строке ввода — число пикселей `n`, далее `n` строк `R G B`. Переведите пиксели в оттенки серого по формуле `0.299 R + 0.587 G + 0.114 B` с округлением до целого (`np.round`) и напечатайте массив `uint8`. Второй строкой напечатайте номер самого яркого пикселя: `brightest i`.
---starter
import numpy as np

n = int(input())
rgb = np.array([input().split() for _ in range(n)], dtype=np.float64)
---solution
import numpy as np

n = int(input())
rgb = np.array([input().split() for _ in range(n)], dtype=np.float64)
gray = np.round(rgb @ np.array([0.299, 0.587, 0.114])).astype(np.uint8)
print(gray)
print("brightest", gray.argmax())
---tests
stdin: 4\n255 0 0\n0 255 0\n0 0 255\n128 128 128
stdout:
[ 76 150  29 128]
brightest 1
===
stdin: 2\n10 20 30\n200 180 40
stdout:
[ 18 170]
brightest 1
---rules
forbid /\bfor\b(?![^\n]*range\(n\))/ Convert all pixels at once.
---hint
`rgb @ np.array([0.299, 0.587, 0.114])` — взвешенная сумма каждой строки.
````

````task
id: ai-ex-3-color-mask
title: Доля цвета на снимке
---
Загрузите `flower.png` и переведите в HSV (`cv2.cvtColor(img, cv2.COLOR_RGB2HSV)`). В строке ввода — границы оттенка `h_low h_high` и минимальная насыщенность `s_min`. Пиксель подходит, если `h_low <= H <= h_high` и `S >= s_min`. Напечатайте число подходящих пикселей и их долю с 4 знаками: `count share`.
---starter
import numpy as np
import cv2
from PIL import Image

img = np.asarray(Image.open("flower.png"))
h_low, h_high, s_min = map(int, input().split())
---solution
import numpy as np
import cv2
from PIL import Image

img = np.asarray(Image.open("flower.png"))
h_low, h_high, s_min = map(int, input().split())
hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
h, s = hsv[:, :, 0], hsv[:, :, 1]
mask = (h >= h_low) & (h <= h_high) & (s >= s_min)
print(int(mask.sum()), round(float(mask.mean()), 4))
---tests
stdin: 10 35 100
stdout:
54598 0.1998
===
stdin: 35 85 50
stdout:
77444 0.2834
---rules
forbid /\bfor\b|\bwhile\b/ Build the mask with array operations.
---hint
Маска — `(h >= h_low) & (h <= h_high) & (s >= s_min)`; число — `sum()`, доля — `mean()`.
````
