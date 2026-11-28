---
id: ai-orb
title: Ключевые точки и дескрипторы ORB
summary: Ключевая точка — место, масштаб и направление; дескриптор — 256 бит сравнений яркости; расстояние Хэмминга; устойчивость к повороту и масштабу.
---

## Точка плюс описание

Чтобы найти ту же точку на другом снимке, у каждой точки должно быть **описание окрестности** — **дескриптор**: вектор, который почти не меняется при повороте, масштабе и смене освещения, но различается у разных мест. Пара «детектор + дескриптор» — основа классического зрения. Известные пары:

| Метод | Год | Дескриптор | Замечание |
|---|---|---|---|
| SIFT | 1999–2004 | 128 дробных чисел | точный, но медленный; патент истёк в 2020-м |
| SURF | 2006 | 64 дробных числа | быстрее SIFT, запатентован, в обычной сборке OpenCV нет |
| ORB | 2011 | 256 бит | быстрый и свободный: детектор FAST + дескриптор BRIEF с поворотом |

Мы возьмём **ORB** (*Oriented FAST and Rotated BRIEF*):

1. **FAST** находит углы: пиксель — угол, если на окружности из 16 пикселей вокруг него много подряд идущих заметно ярче или темнее его. Это быстрее Харриса; отбор лучших — по отклику Харриса.
2. **Пирамида**: снимок уменьшается в несколько раз (по умолчанию 8 уровней с шагом 1,2), и углы ищутся на каждом уровне — так точки находятся при любом масштабе.
3. **Направление** точки: куда смещён «центр тяжести» яркости в её окрестности. Окрестность поворачивают по этому направлению — так дескриптор не зависит от поворота.
4. **BRIEF**: 256 сравнений яркости пар пикселей окрестности («a ярче b?») — 256 бит, 32 байта.

```python
import numpy as np
import cv2

card = cv2.imread("card.png", cv2.IMREAD_GRAYSCALE)
orb = cv2.ORB_create(nfeatures=300)
keypoints, descriptors = orb.detectAndCompute(card, None)
print("keypoints:", len(keypoints))
print("descriptors:", descriptors.shape, descriptors.dtype)

best = max(keypoints, key=lambda k: k.response)
print("strongest point at", np.round(best.pt, 1).tolist(), "size", round(best.size, 1),
      "angle", round(best.angle), "pyramid level", best.octave)
print("its descriptor, first 4 bytes:", descriptors[keypoints.index(best)][:4].tolist())
```

У ключевой точки (`cv2.KeyPoint`) есть место `pt`, размер окрестности `size` (больше на верхних уровнях пирамиды), направление `angle` в градусах, сила `response` и уровень пирамиды `octave`.

## Расстояние Хэмминга

Дескрипторы ORB сравнивают **расстоянием Хэмминга**: сколько бит различаются. Это быстрая операция процессора (XOR и подсчёт единиц), поэтому ORB подходит даже для телефонов и микроконтроллеров. Сосчитаем вручную и сверим с OpenCV:

```python
import numpy as np
import cv2

card = cv2.imread("card.png", cv2.IMREAD_GRAYSCALE)
orb = cv2.ORB_create(nfeatures=300)
keypoints, descriptors = orb.detectAndCompute(card, None)

a, b = descriptors[0], descriptors[1]
bits_a, bits_b = np.unpackbits(a), np.unpackbits(b)       # 32 bytes -> 256 bits
print("bits:", bits_a.size)
print("by hand:", int((bits_a != bits_b).sum()))
print("OpenCV :", int(cv2.norm(a, b, cv2.NORM_HAMMING)))
print("a point with itself:", int(cv2.norm(a, a, cv2.NORM_HAMMING)))
```

У случайных разных точек различается около половины бит (около 128 из 256); у одной и той же точки на двух снимках — заметно меньше.

## Поворот и масштаб

Проверим обещание: найдутся ли те же точки на повёрнутой и уменьшенной открытке? Для каждой точки исходного снимка вычислим, куда она должна попасть, и посмотрим, есть ли там точка с близким дескриптором:

```python
import numpy as np
import cv2

card = cv2.imread("card.png", cv2.IMREAD_GRAYSCALE)
orb = cv2.ORB_create(nfeatures=300)
kp1, des1 = orb.detectAndCompute(card, None)

h, w = card.shape
M = cv2.getRotationMatrix2D((w / 2, h / 2), 40, 0.7)      # rotate by 40 degrees, scale 0.7
changed = cv2.warpAffine(card, M, (w, h))
kp2, des2 = orb.detectAndCompute(changed, None)

matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
matches = matcher.match(des1, des2)
correct = 0
for m in matches:
    expected = M @ np.array([*kp1[m.queryIdx].pt, 1.0])
    if np.linalg.norm(expected - kp2[m.trainIdx].pt) < 5:
        correct += 1
print("points:", len(kp1), "and", len(kp2))
print("matches:", len(matches), "correct:", correct)
```

Большая часть сопоставлений правильная, хотя ни один пиксель не остался на месте. Что такое `BFMatcher` и `crossCheck` — в следующем уроке.

```quiz
? Что такое дескриптор?
+ вектор, описывающий окрестность точки, чтобы узнать её на другом снимке
- координаты точки
- яркость пикселя в точке
> Место точки хранится в `KeyPoint.pt`, а дескриптор — отдельно, по строке на точку.

? Сколько байт в дескрипторе ORB?
= 32
> 256 бит сравнений яркости — 32 байта.

? Как сравнивают дескрипторы ORB?
+ расстоянием Хэмминга — числом различающихся бит
- евклидовым расстоянием
- по яркости центрального пикселя
> Для двоичных дескрипторов это быстрее и правильнее; евклидово берут для SIFT.

? Зачем ORB строит пирамиду изображений?
+ чтобы находить точки при разном масштабе объекта
- чтобы ускорить сравнение дескрипторов
- чтобы убрать шум
> На уменьшенном снимке «крупная» деталь становится углом обычного размера.
```

## Практика

````task
id: ai-ex-5-hamming
title: Расстояние Хэмминга
---
В первой строке ввода — число дескрипторов `n`, далее `n` строк: дескриптор в виде 8 шестнадцатеричных цифр (32 бита). Напечатайте таблицу расстояний Хэмминга `n × n`: строка таблицы — числа через пробел. Последней строкой — пара самых похожих **разных** дескрипторов: `closest i j d` (`i < j`, при равенстве — первая по порядку пара).
---starter
import numpy as np

n = int(input())
codes = [input().strip() for _ in range(n)]
---solution
import numpy as np

n = int(input())
codes = [input().strip() for _ in range(n)]
bits = np.array([np.unpackbits(np.frombuffer(bytes.fromhex(c), dtype=np.uint8)) for c in codes])
dist = (bits[:, None, :] != bits[None, :, :]).sum(axis=2)
for row in dist:
    print(" ".join(str(int(v)) for v in row))
best = None
for i in range(n):
    for j in range(i + 1, n):
        if best is None or dist[i, j] < best[2]:
            best = (i, j, int(dist[i, j]))
print("closest", *best)
---tests
stdin: 3\nffff0000\nfffe0001\n0000ffff
stdout:
0 2 32
2 0 30
32 30 0
closest 0 1 2
===
stdin: 4\n12345678\n12345679\n87654321\n12345678
stdout:
0 1 14 0
1 0 13 1
14 13 0 14
0 1 14 0
closest 0 3 0
---hint
`bytes.fromhex("ff00")` даёт байты, `np.frombuffer(…, dtype=np.uint8)` — массив, `np.unpackbits` — биты. Можно и без numpy: `bin(int(a, 16) ^ int(b, 16)).count("1")`.
````

````task
id: ai-ex-5-orb-scale
title: Точки на пирамиде
---
Найдите ключевые точки ORB на `card.png` (в оттенках серого): `cv2.ORB_create(nfeatures=N, nlevels=L)`, где `N L` — в строке ввода. Напечатайте общее число точек и затем, сколько точек найдено на каждом уровне пирамиды (`KeyPoint.octave`), от нижнего: `level k: count`. Уровни без точек не печатайте.
---starter
import cv2

card = cv2.imread("card.png", cv2.IMREAD_GRAYSCALE)
n, levels = map(int, input().split())
---solution
import cv2

card = cv2.imread("card.png", cv2.IMREAD_GRAYSCALE)
n, levels = map(int, input().split())
orb = cv2.ORB_create(nfeatures=n, nlevels=levels)
keypoints = orb.detect(card, None)
print("total", len(keypoints))
counts = {}
for k in keypoints:
    counts[k.octave] = counts.get(k.octave, 0) + 1
for level in sorted(counts):
    print(f"level {level}: {counts[level]}")
---tests
stdin: 300 8
stdout:
total 244
level 0: 65
level 1: 54
level 2: 45
level 3: 38
level 4: 31
level 5: 11
===
stdin: 100 1
stdout:
total 100
level 0: 100
---hint
Только точки, без дескрипторов, даёт `orb.detect(img, None)`. Счётчик уровней — словарь или `collections.Counter`.
````
