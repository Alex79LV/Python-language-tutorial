---
id: ai-image-array
title: Изображение — это массив
summary: Оттенки серого и цвет, каналы RGB, как показать массив картинкой (matplotlib) и сохранить его в файл (OpenCV), простые преобразования срезами и арифметикой.
---

## Пиксели

Цифровое изображение — прямоугольная сетка точек, **пикселей**. В изображении в оттенках серого у каждого пикселя одно число — яркость: 0 — чёрный, 255 — белый. Значит, такое изображение — двумерный массив `uint8` формы `(высота, ширина)`.

Нарисуем картинку прямо из массива: горизонтальный градиент и белый квадрат. Чтобы увидеть массив картинкой, используем библиотеку **matplotlib**: `plt.imshow` рисует массив, `plt.show()` показывает рисунок — в учебнике он появляется под выводом программы.

```python
import numpy as np
import matplotlib.pyplot as plt

height, width = 60, 100
gradient = np.linspace(0, 255, width).astype(np.uint8)   # one row: dark to bright
image = np.tile(gradient, (height, 1))                   # repeat the row 60 times
image[20:40, 40:60] = 255                                # a white square

print(image.shape, image.dtype, image.min(), image.max())
plt.imshow(image, cmap="gray", vmin=0, vmax=255)
plt.title("gradient")
plt.show()
```

Параметры `imshow`: `cmap="gray"` — рисовать оттенками серого (иначе matplotlib раскрасит числа условными цветами), `vmin` и `vmax` — какие числа считать чёрным и белым.

> [!NOTE]
> Здесь нет окна на экране: и в браузере, и на сервере учебника `plt.show()` сохраняет рисунок в файл `figure_1.png`, а страница показывает его под выводом. В обычной программе на компьютере откроется окно.

## Строки, столбцы и координаты

Индекс массива — `image[строка, столбец]`, то есть сначала **y** (сверху вниз), потом **x** (слева направо). В графических программах координаты обычно пишут наоборот, `(x, y)`, — это частый источник путаницы.

```python
import numpy as np

image = np.zeros((4, 6), dtype=np.uint8)
image[1, 4] = 255         # row 1 (y), column 4 (x)
print(image)
```

## Цвет: три канала

Цветной пиксель задают три числа: яркости красного, зелёного и синего — **каналы** RGB. Цветное изображение — трёхмерный массив формы `(высота, ширина, 3)`:

```python
import numpy as np
import matplotlib.pyplot as plt

image = np.zeros((40, 120, 3), dtype=np.uint8)
image[:, :40] = [255, 0, 0]        # red stripe
image[:, 40:80] = [0, 255, 0]      # green stripe
image[:, 80:] = [0, 0, 255]        # blue stripe
print(image.shape)
print(image[0, 0], image[0, 60], image[0, 100])

plt.imshow(image)
plt.axis("off")
plt.show()
```

Присваивание `image[:, :40] = [255, 0, 0]` — broadcasting: тройка чисел растянулась на все пиксели полосы.

Каналы достают срезом по последнему измерению: `image[:, :, 0]` — красный канал, двумерный массив. Перевести цвет в оттенки серого можно взвешенной суммой каналов: глаз сильнее всего чувствует зелёный, слабее всего — синий.

```python
import numpy as np

pixel = np.array([[[200, 100, 50]]], dtype=np.uint8)    # one orange pixel
gray = pixel @ np.array([0.299, 0.587, 0.114])          # weighted sum over the last axis
print(gray.round(1))
```

> [!WARNING]
> Библиотека OpenCV хранит каналы в порядке **BGR** (синий, зелёный, красный), а matplotlib и Pillow — в порядке RGB. Картинка из OpenCV, показанная через matplotlib без перестановки, получит перепутанные цвета. Подробно — в части 3.

## Простые преобразования

Многие операции с изображениями — это срезы и арифметика из прошлых уроков:

```python
import numpy as np
import matplotlib.pyplot as plt

y, x = np.mgrid[0:80, 0:80]                       # coordinates of every pixel
image = ((x // 10 + y // 10) % 2 * 255).astype(np.uint8)   # chessboard
image[30:50, 30:50] = 128

variants = {
    "original": image,
    "negative": 255 - image,
    "mirror": image[:, ::-1],
    "half size": image[::2, ::2],
}
fig, axes = plt.subplots(1, 4, figsize=(8, 2.4))
for ax, (title, picture) in zip(axes, variants.items()):
    ax.imshow(picture, cmap="gray", vmin=0, vmax=255)
    ax.set_title(title)
    ax.axis("off")
plt.show()
print({title: picture.shape for title, picture in variants.items()})
```

`np.mgrid` даёт два массива координат — номер строки и номер столбца для каждого пикселя. Из них, как из формулы, строят узоры.

## Сохранить картинку в файл

Изображение сохраняют функцией `cv2.imwrite` из OpenCV (или Pillow, или `plt.imsave`). Файл, записанный программой, учебник тоже показывает под выводом:

```python
import numpy as np
import cv2

image = np.zeros((50, 50, 3), dtype=np.uint8)
image[:, :] = [255, 0, 0]          # OpenCV reads this as BGR: blue
ok = cv2.imwrite("blue.png", image)
print("saved:", ok)
```

```quiz
? Какая форма у цветного изображения шириной 640 и высотой 480?
- (640, 480, 3)
+ (480, 640, 3)
- (3, 480, 640)
> Сначала высота (строки), потом ширина (столбцы), потом каналы.

? Что делает `255 - image` с изображением `uint8`?
+ делает негатив: светлое становится тёмным
- осветляет изображение
- переворачивает изображение
> Яркость 0 становится 255 и наоборот.

? Как отразить изображение по горизонтали (слева направо)?
- `image[::-1]`
+ `image[:, ::-1]`
- `image.T`
> Разворачиваются столбцы; `image[::-1]` перевернёт сверху вниз, `.T` — транспонирует.

? В каком порядке хранит каналы OpenCV?
= BGR
> Синий, зелёный, красный — в отличие от RGB у matplotlib и Pillow.
```

## Практика

````task
id: ai-ex-1-brightness
title: Ярче без переполнения
---
В первой строке ввода — число `d` (на сколько сделать ярче), во второй — яркости пикселей (0–255). Прибавьте `d` к каждому пикселю так, чтобы значения больше 255 стали ровно 255 (а не «завернулись»). Результат — массив `uint8`. Напечатайте его и строку `max: …`.

Подсказка к идее: переведите массив в больший тип, прибавьте, ограничьте сверху и верните в `uint8`. Ограничить значения диапазоном удобно функцией `np.clip(a, low, high)`.
---starter
import numpy as np

d = int(input())
pixels = np.array(input().split(), dtype=np.uint8)
brighter = pixels + d          # careful: uint8 wraps around!
print(brighter)
---solution
import numpy as np

d = int(input())
pixels = np.array(input().split(), dtype=np.uint8)
brighter = np.clip(pixels.astype(np.int64) + d, 0, 255).astype(np.uint8)
print(brighter)
print("max:", brighter.max())
---tests
stdin: 50\n0 100 200 250 255
stdout:
[ 50 150 250 255 255]
max: 255
===
stdin: 10\n1 2 3
stdout:
[11 12 13]
max: 13
---hint
`pixels.astype(np.int64) + d` уже не переполняется. Потом `np.clip(…, 0, 255)` и `.astype(np.uint8)`.
````

````task
id: ai-ex-1-gray
title: Цвет в оттенки серого
---
В первой строке ввода — число пикселей `n`, далее `n` строк по три числа `R G B`. Переведите каждый пиксель в яркость по формуле `0.299·R + 0.587·G + 0.114·B`, округлите до целого (`np.round`) и напечатайте массив `uint8`. Без циклов (чтение ввода циклом — можно).
---starter
import numpy as np

n = int(input())
rgb = np.array([input().split() for _ in range(n)], dtype=np.float64)
---solution
import numpy as np

n = int(input())
rgb = np.array([input().split() for _ in range(n)], dtype=np.float64)
weights = np.array([0.299, 0.587, 0.114])
gray = np.round(rgb @ weights).astype(np.uint8)
print(gray)
---tests
stdin: 3\n255 0 0\n0 255 0\n0 0 255
stdout:
[ 76 150  29]
===
stdin: 2\n200 100 50\n255 255 255
stdout:
[124 255]
---rules
forbid /\bfor\b(?![^\n]*range\(n\))/ Use a weighted sum over the whole array instead of loops.
---hint
Массив `rgb` имеет форму `(n, 3)`; `rgb @ weights` — взвешенная сумма каждой строки. Можно и так: `(rgb * weights).sum(axis=1)`.
````
