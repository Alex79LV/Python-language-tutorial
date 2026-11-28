---
id: ai-morphology
title: Морфология: эрозия, дилатация, открытие, закрытие
summary: Структурный элемент; эрозия и дилатация; открытие убирает мелкий мусор, закрытие заделывает дыры; связные компоненты.
---

## Структурный элемент

После порога маска редко бывает чистой: мелкие белые точки шума, дырки внутри объектов, рваные края. Исправляют это **морфологические операции**. Они двигают по маске маленький шаблон — **структурный элемент** (обычно квадрат или круг 3 × 3, 5 × 5) — и решают, оставить пиксель белым или нет.

- **Эрозия** (*erode*, «разъедание»): пиксель остаётся белым, только если **весь** элемент вокруг него белый. Объекты худеют, мелкие точки исчезают.
- **Дилатация** (*dilate*, «расширение»): пиксель становится белым, если под элементом есть **хоть один** белый. Объекты толстеют, дырки зарастают.

```python
import numpy as np
import cv2

mask = np.zeros((9, 11), np.uint8)
mask[2:7, 2:9] = 1          # a 5 x 7 block
mask[0, 10] = 1             # a lonely noise pixel
mask[4, 5] = 0              # a hole inside the block
kernel = np.ones((3, 3), np.uint8)
print("mask:\n", mask)
print("eroded:\n", cv2.erode(mask, kernel))
print("dilated:\n", cv2.dilate(mask, kernel))
```

## Открытие и закрытие

Эрозия и дилатация по отдельности меняют размер объектов. Их сочетания размер почти сохраняют:

| Операция | Последовательность | Что делает |
|---|---|---|
| **открытие** (*opening*) | эрозия, затем дилатация | убирает мелкие белые точки и тонкие выступы |
| **закрытие** (*closing*) | дилатация, затем эрозия | заделывает мелкие чёрные дырки и щели |

```python
import numpy as np
import cv2

mask = np.zeros((9, 11), np.uint8)
mask[2:7, 2:9] = 1
mask[0, 10] = 1
mask[4, 5] = 0
kernel = np.ones((3, 3), np.uint8)
print("opened:\n", cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel))
print("closed:\n", cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel))
```

Открытие убрало одиночный пиксель, но дырка в один пиксель «раскрылась» на всю высоту блока и разрезала его пополам; закрытие заделало дырку, но шум оставило. Поэтому их часто применяют по очереди, а размер элемента подбирают под размер мусора и дыр.

## На снимке: сколько объектов

Посчитаем объекты в маске порога Оцу по яркости из прошлого урока — той самой, где неровный свет дал много мусора. **Связные компоненты** — группы соприкасающихся белых пикселей; их считает `cv2.connectedComponents` (фон тоже считается компонентой с номером 0):

```python
import numpy as np
import cv2
import matplotlib.pyplot as plt

gray = cv2.imread("shapes.png", cv2.IMREAD_GRAYSCALE)
_, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))     # a round 7 x 7 element
opened = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

for name, m in (("threshold", mask), ("opened", opened)):
    n, labels = cv2.connectedComponents(m)
    print(f"{name:9}: {n - 1} components")

fig, axes = plt.subplots(1, 2, figsize=(10, 3.2))
for ax, image, title in zip(axes, (mask, opened), ("after threshold", "after opening 7x7")):
    ax.imshow(image, cmap="gray")
    ax.set_title(title)
    ax.axis("off")
plt.show()
```

Открытие убрало сотни соринок. Но порог по яркости уже «съел» часть фигур в тени — морфология не вернёт того, чего в маске нет. Хороший конвейер: правильный признак для порога (насыщенность, прошлый урок), затем открытие от мелочи и закрытие от дырок.

`cv2.getStructuringElement` строит элемент нужной формы: `MORPH_RECT`, `MORPH_ELLIPSE` (круг), `MORPH_CROSS`.

```quiz
? Что делает эрозия с белыми объектами?
+ уменьшает их; мелкие точки исчезают
- увеличивает их
- закрашивает дырки
> Пиксель остаётся белым, только если весь элемент вокруг белый.

? Какая операция убирает мелкий белый шум, почти не меняя крупные объекты?
+ открытие
- закрытие
- дилатация
> Открытие — эрозия, затем дилатация.

? Чем закрытие отличается от открытия?
+ закрытие — сначала дилатация, потом эрозия: заделывает дырки
- закрытие — только эрозия
- ничем
> Порядок операций обратный.

? Что возвращает `cv2.connectedComponents(mask)` первым значением?
+ число компонент вместе с фоном
- число белых пикселей
- площадь самой большой компоненты
> Фон — компонента 0, поэтому объектов на одну меньше.
```

## Практика

````task
id: ai-ex-4-morph
title: Морфология по шагам
---
В первой строке ввода — операция: `erode`, `dilate`, `open` или `close`; во второй — размеры маски `h w`; далее `h` строк из нулей и единиц без пробелов. Примените операцию с квадратным элементом 3 × 3 (`np.ones((3, 3), np.uint8)`) и напечатайте результат в том же виде — строками из нулей и единиц.
---starter
import numpy as np
import cv2

op = input().strip()
h, w = map(int, input().split())
mask = np.array([[int(c) for c in input().strip()] for _ in range(h)], dtype=np.uint8)
kernel = np.ones((3, 3), np.uint8)
---solution
import numpy as np
import cv2

op = input().strip()
h, w = map(int, input().split())
mask = np.array([[int(c) for c in input().strip()] for _ in range(h)], dtype=np.uint8)
kernel = np.ones((3, 3), np.uint8)
if op == "erode":
    out = cv2.erode(mask, kernel)
elif op == "dilate":
    out = cv2.dilate(mask, kernel)
elif op == "open":
    out = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
else:
    out = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
for row in out:
    print("".join(str(v) for v in row))
---tests
stdin: open\n5 7\n1000000\n0111100\n0111100\n0111100\n0000001
stdout:
0000000
0111100
0111100
0111100
0000000
===
stdin: close\n5 7\n0000000\n0111110\n0110110\n0111110\n0000000
stdout:
1111111
1111111
1111111
1111111
1111111
===
stdin: dilate\n3 3\n000\n010\n000
stdout:
111
111
111
---hint
Четыре операции: `cv2.erode`, `cv2.dilate` и `cv2.morphologyEx` с `MORPH_OPEN` или `MORPH_CLOSE`.
````

````task
id: ai-ex-4-count
title: Подсчёт фигур
---
Сосчитайте фигуры на `shapes.png`. В строке ввода — порог насыщенности `s` и размер круглого элемента открытия `k` (нечётный). Постройте маску «насыщенность > s» (канал S из HSV), примените открытие с элементом `cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))` и напечатайте число связных компонент без фона: `objects N`.
---starter
import cv2

img = cv2.imread("shapes.png")
s, k = map(int, input().split())
---solution
import cv2

img = cv2.imread("shapes.png")
s, k = map(int, input().split())
sat = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[:, :, 1]
_, mask = cv2.threshold(sat, s, 255, cv2.THRESH_BINARY)
kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
n, _ = cv2.connectedComponents(mask)
print("objects", n - 1)
---tests
stdin: 80 5
stdout:
objects 9
===
stdin: 20 3
stdout:
objects 38
---hint
Насыщенность — `cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[:, :, 1]`; порог — `cv2.threshold(sat, s, 255, cv2.THRESH_BINARY)`; без фона — `n - 1`.
````
