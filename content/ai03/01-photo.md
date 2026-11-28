---
id: ai-photo
title: Фотография как массив
summary: Загрузка настоящего снимка, его размеры и тип, вырезание фрагмента, уменьшение (дискретизация) и сокращение числа уровней яркости (квантование).
---

## Загружаем снимок

В учебнике есть два тестовых снимка — `china.png` и `flower.png` (640 × 427 пикселей, цветные). Достаточно упомянуть имя файла в программе, и учебник положит его рядом с ней. Читать картинку будем библиотекой **Pillow** (`PIL`) и сразу превращать в массив NumPy:

```python
import numpy as np
from PIL import Image

img = np.asarray(Image.open("china.png"))
print(img.shape, img.dtype)            # (height, width, channels)
print("pixel at row 100, column 200:", img[100, 200])
print("min", img.min(), "max", img.max(), "mean", round(float(img.mean()), 2))
```

Формат PNG хранит пиксели **без потерь**, поэтому в браузере и на компьютере это одни и те же числа. Фотографии чаще хранят в JPEG: он сжимает сильнее, но с небольшими искажениями, и разные программы распаковывают его чуть по-разному.

```python
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image

china = np.asarray(Image.open("china.png"))
flower = np.asarray(Image.open("flower.png"))
fig, axes = plt.subplots(1, 2, figsize=(9, 3.2))
for ax, image, title in zip(axes, (china, flower), ("china.png", "flower.png")):
    ax.imshow(image)
    ax.set_title(f"{title} {image.shape}")
    ax.axis("off")
plt.show()
```

## Фрагмент — это срез

Вырезать прямоугольник (*ROI*, *region of interest* — область интереса) — значит взять срез по строкам и столбцам, как в части 1. Сам снимок при этом не копируется: срез — окно в те же данные.

```python
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image

img = np.asarray(Image.open("china.png"))
roof = img[30:200, 160:420]                 # rows 30..199, columns 160..419
print(roof.shape)
print("mean color of the fragment (R, G, B):", roof.mean(axis=(0, 1)).round(1))

plt.imshow(roof)
plt.axis("off")
plt.show()
```

`mean(axis=(0, 1))` усредняет по строкам и столбцам сразу — остаётся среднее по каждому из трёх каналов.

## Дискретизация: меньше пикселей

Цифровой снимок — это **выборка** яркости в узлах сетки. Чем реже сетка, тем меньше деталей. Самое простое уменьшение — брать каждый `k`-й пиксель по обеим осям: `img[::k, ::k]`.

```python
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image

img = np.asarray(Image.open("flower.png"))
fig, axes = plt.subplots(1, 4, figsize=(10, 2.4))
for ax, k in zip(axes, (1, 4, 8, 16)):
    small = img[::k, ::k]
    ax.imshow(small)
    ax.set_title(f"every {k}: {small.shape[1]}x{small.shape[0]}")
    ax.axis("off")
plt.show()
```

При сильном уменьшении появляются «лесенки» и мелкие детали пропадают. Лучше не выбрасывать пиксели, а **усреднять** блоки `k × k` — так поступают нормальные программы уменьшения (и слои пулинга в нейросетях, часть 9):

```python
import numpy as np
from PIL import Image

img = np.asarray(Image.open("flower.png")).astype(np.float64)
k = 8
h, w = img.shape[0] // k * k, img.shape[1] // k * k      # crop to a multiple of k
blocks = img[:h, :w].reshape(h // k, k, w // k, k, 3)    # split into k x k blocks
small = blocks.mean(axis=(1, 3))                          # average every block
print(img.shape, "->", small.shape)
```

## Квантование: меньше уровней яркости

Каждый канал пикселя — одно из 256 значений. **Квантование** сокращает число уровней: значения округляются вниз до ближайшего уровня сетки. При 4–8 уровнях на плавных переходах (небо, тени) появляются ступени — «постеризация».

```python
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image

img = np.asarray(Image.open("china.png"))
fig, axes = plt.subplots(1, 3, figsize=(10, 2.6))
for ax, levels in zip(axes, (256, 8, 3)):
    step = 256 // levels
    q = (img // step) * step                    # round every value down to a multiple of step
    ax.imshow(q)
    ax.set_title(f"{levels} levels: {len(np.unique(q[:, :, 0]))} red values")
    ax.axis("off")
plt.show()
```

Дискретизация и квантование — два способа «потерять» информацию при оцифровке: по пространству и по яркости.

```quiz
? Что означает форма `(427, 640, 3)`?
+ 427 строк, 640 столбцов, 3 канала цвета
- 427 столбцов, 640 строк, 3 канала
- три снимка размером 427 × 640
> Сначала высота, потом ширина, потом каналы.

? Почему тестовые снимки учебника хранятся в PNG, а не в JPEG?
+ PNG без потерь: пиксели одинаковы в любой программе
- PNG занимает меньше места
- JPEG не умеет хранить цвет
> JPEG сжимает с искажениями, и разные декодеры дают немного разные пиксели.

? Сколько пикселей останется от снимка 640 × 427 после `img[::4, ::4]`?
+ 160 × 107
- 160 × 106
- 640 × 107
> 640 / 4 = 160; 427 / 4 = 106,75, срез берёт строки 0, 4, …, 424 — их 107.

? Что даёт `(img // 64) * 64` для канала 0…255?
+ всего 4 уровня яркости: 0, 64, 128, 192
- уменьшение снимка в 64 раза
- яркость, увеличенную в 64 раза
> Квантование до 4 уровней.
```

## Практика

````task
id: ai-ex-3-roi
title: Средний цвет фрагмента
---
Загрузите `china.png`. В строке ввода — границы прямоугольника `top bottom left right` (концы не входят, как в срезах). Напечатайте форму фрагмента и средние значения каналов R, G, B, округлённые до 2 знаков: `shape (h, w, 3)` и `mean R G B`.
---starter
import numpy as np
from PIL import Image

img = np.asarray(Image.open("china.png"))
top, bottom, left, right = map(int, input().split())
---solution
import numpy as np
from PIL import Image

img = np.asarray(Image.open("china.png"))
top, bottom, left, right = map(int, input().split())
part = img[top:bottom, left:right]
m = part.mean(axis=(0, 1))
print("shape", part.shape)
print("mean", round(float(m[0]), 2), round(float(m[1]), 2), round(float(m[2]), 2))
---tests
stdin: 0 100 0 640
stdout:
shape (100, 640, 3)
mean 210.86 224.86 240.79
===
stdin: 300 427 200 300
stdout:
shape (127, 100, 3)
mean 101.53 80.6 54.65
---hint
Фрагмент — `img[top:bottom, left:right]`; средние по каналам — `mean(axis=(0, 1))`.
````

````task
id: ai-ex-3-quantize
title: Квантование
---
В первой строке ввода — число уровней `levels` (делитель 256: 2, 4, 8, 16…), во второй — яркости пикселей (0–255). Сократите число уровней: каждое значение округлите вниз до кратного `step = 256 // levels`. Напечатайте результат и вторую строку `distinct N` — сколько разных значений осталось.
---starter
import numpy as np

levels = int(input())
pixels = np.array(input().split(), dtype=np.int64)
---solution
import numpy as np

levels = int(input())
pixels = np.array(input().split(), dtype=np.int64)
step = 256 // levels
q = (pixels // step) * step
print(q)
print("distinct", len(np.unique(q)))
---tests
stdin: 4\n0 10 63 64 100 128 200 255
stdout:
[  0   0   0  64  64 128 192 192]
distinct 4
===
stdin: 2\n12 127 128 250
stdout:
[  0   0 128 128]
distinct 2
---rules
forbid /\bfor\b|\bwhile\b/ Quantize the whole array at once.
---hint
Целочисленное деление и умножение обратно: `(pixels // step) * step`. Разные значения — `np.unique`.
````
