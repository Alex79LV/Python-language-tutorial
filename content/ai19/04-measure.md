---
id: ai-ind-measure
title: Измерение в миллиметрах
summary: От пикселей к миллиметрам — выпрямление, четыре метки и гомография, вид строго сверху; край точнее пикселя; диаметр отверстия по площади с учётом серых пикселей; что даёт калибровка (51 мм против 50); разброс и систематическая ошибка; допуск, запас и решение «годен — брак — перемерить».
---

## Что мерим

На `part.png` — пластина в приспособлении. По чертежу: ширина 50 мм, высота 30 мм, отверстия Ø10 и Ø6, допуск ±0,1 мм. Известно также, где стоят метки: левые верхние углы — в точках (0, 0), (72, 0), (72, 47) и (0, 47) мм, сторона метки 8 мм.

Камера наклонена, поэтому прямоугольник на снимке — перекошенный четырёхугольник, и одного масштаба «мм на пиксель» нет: слева он один, справа другой. План такой:

1. выпрямить дисторсию (`K` и `dist` — из [калибровки](#/l/ai-ind-calib));
2. найти метки и построить **гомографию** (урок [Гомография](#/l/ai-homography)) «пиксель → миллиметр»;
3. перерисовать снимок так, будто камера смотрит строго сверху и 1 мм — ровно 10 пикселей;
4. мерить на этой картинке.

```python
import numpy as np
import cv2
import matplotlib.pyplot as plt

K = np.array([[800.2, 0, 325.4], [0, 800.3, 235.0], [0, 0, 1]])
dist = np.array([-0.298, 0.072, 0, 0, 0])
MARKERS = {0: (0, 0), 1: (72, 0), 2: (72, 47), 3: (0, 47)}         # top left corners, mm
SCALE = 10                                                         # pixels per mm on the flat view


def flat_view(img):
    """The fixture seen strictly from above, and the largest error of the marker corners in mm."""
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    corners, ids, _ = cv2.aruco.ArucoDetector(dictionary).detectMarkers(img)
    seen, real = [], []
    for quad, number in zip(corners, ids.ravel()):
        seen.append(cv2.cornerSubPix(img, quad[0].copy(), (3, 3), (-1, -1), (3, 30, 0.001)))
        x, y = MARKERS[int(number)]
        real.append([(x, y), (x + 8, y), (x + 8, y + 8), (x, y + 8)])
    seen, real = np.concatenate(seen), np.float32(real).reshape(-1, 2)
    H, _ = cv2.findHomography(seen, real)
    error = np.abs(cv2.perspectiveTransform(seen[None], H)[0] - real).max()
    zoom = np.diag([SCALE, SCALE, 1.0])
    return cv2.warpPerspective(img, zoom @ H, (80 * SCALE, 55 * SCALE)), float(error)


img = cv2.imread("part.png", cv2.IMREAD_GRAYSCALE)
for name, picture in (("as taken", img), ("undistorted", cv2.undistort(img, K, dist))):
    flat, error = flat_view(picture)
    print(f"{name:12} marker corners fit within {error:.2f} mm")

plt.figure(figsize=(7, 4.8))
plt.imshow(flat, cmap="gray", extent=(0, 80, 55, 0))
plt.xlabel("mm")
plt.show()
```

Точек 16, а гомографии хватило бы четырёх. Лишние не пропали: по ним видно, **насколько модель верна**. Без выпрямления углы меток не сходятся на треть миллиметра — предупреждение, что с дисторсией допуск 0,1 мм проверять нельзя.

## Край точнее пикселя

Край детали почти никогда не проходит по границе пикселей: пиксель на краю накрыт деталью частично, и потому он **серый**. Насколько серый — столько и накрыто. Значит, место края можно найти между пикселями: там, где яркость пересекает середину между «тёмным» и «светлым».

```python
import numpy as np


def crossings(profile, level):
    """Positions (with fractions) where the brightness crosses the level."""
    p = np.asarray(profile, dtype=np.float64)
    k = np.flatnonzero((p[:-1] >= level) != (p[1:] >= level))
    return k + (level - p[k]) / (p[k + 1] - p[k])


profile = [205, 205, 176, 60, 60, 60, 60, 118, 205, 205]     # light - dark part - light
level = (205 + 60) / 2
edges = crossings(profile, level)
print("edges at", edges.round(2).tolist())
print("subpixel width:", round(float(edges[1] - edges[0]), 2))
print("whole pixels darker than the level:", sum(v < level for v in profile))
```

По целым пикселям ширина — 5, а с дробной частью — 4,79. Счёт целыми пикселями может ошибиться почти на пиксель, а у нашей камеры это 0,15 мм — больше допуска.

## Мерим деталь

Ширину берём не по одной строке, а по многим: среднее спокойнее, а разброс показывает, насколько можно верить. С отверстием поступим ещё проще. Сложим «светлоту» всех пикселей вокруг него: белый — 1, чёрный — 0, серый — доля. Получится **площадь** с точностью до долей пикселя, а из неё — диаметр: `d = 2·√(S / π)`.

```python
import numpy as np
import cv2

K = np.array([[800.2, 0, 325.4], [0, 800.3, 235.0], [0, 0, 1]])
dist = np.array([-0.298, 0.072, 0, 0, 0])
MARKERS = {0: (0, 0), 1: (72, 0), 2: (72, 47), 3: (0, 47)}
SCALE, DARK, LIGHT = 10, 60, 205


def flat_view(img):
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    corners, ids, _ = cv2.aruco.ArucoDetector(dictionary).detectMarkers(img)
    seen, real = [], []
    for quad, number in zip(corners, ids.ravel()):
        seen.append(cv2.cornerSubPix(img, quad[0].copy(), (3, 3), (-1, -1), (3, 30, 0.001)))
        x, y = MARKERS[int(number)]
        real.append([(x, y), (x + 8, y), (x + 8, y + 8), (x, y + 8)])
    H, _ = cv2.findHomography(np.concatenate(seen), np.float32(real).reshape(-1, 2))
    return cv2.warpPerspective(img, np.diag([SCALE, SCALE, 1.0]) @ H, (80 * SCALE, 55 * SCALE))


def crossings(profile, level=(DARK + LIGHT) / 2):
    p = np.asarray(profile, dtype=np.float64)
    k = np.flatnonzero((p[:-1] >= level) != (p[1:] >= level))
    return k + (level - p[k]) / (p[k + 1] - p[k])


def span(profiles):
    """Mean and spread, in mm, of the distance between the outer edges."""
    sizes = [(e[-1] - e[0]) / SCALE for e in map(crossings, profiles)]
    return np.mean(sizes), np.std(sizes)


def diameter(flat, x, y, reach):
    window = flat[int((y - reach) * SCALE):int((y + reach) * SCALE), int((x - reach) * SCALE):int((x + reach) * SCALE)]
    area = np.clip((window.astype(np.float64) - DARK) / (LIGHT - DARK), 0, 1).sum() / SCALE ** 2
    return 2 * np.sqrt(area / np.pi)


img = cv2.imread("part.png", cv2.IMREAD_GRAYSCALE)
for name, picture in (("as taken", img), ("undistorted", cv2.undistort(img, K, dist))):
    flat = flat_view(picture)
    width, w_spread = span(flat[y, 100:700] for y in range(150, 200, 5))
    height, h_spread = span(flat[80:470, x] for x in range(180, 230, 5))
    print(name)
    print(f"  width  {width:.2f} mm (spread {w_spread:.2f})")
    print(f"  height {height:.2f} mm (spread {h_spread:.2f})")
    print(f"  holes  {diameter(flat, 30, 27.5, 7):.2f} and {diameter(flat, 52, 27.5, 5):.2f} mm")
```

Снимок нарисован для учебника, поэтому правду мы знаем: 50 × 30 мм, отверстия 10,0 и **6,2** мм. После калибровки все размеры совпали с истинными до 0,02 мм — это примерно восьмая часть пикселя снимка. И стало видно, что второе отверстие действительно бракованное: 6,2 вместо 6,0.

## Разброс и сдвиг — разные беды

Посмотрите на верхнюю половину вывода. Без калибровки ширина вышла 51 мм, а **разброс мал**: прибор уверенно врёт. У погрешности две части:

- **случайная** — шум, дрожание. Видна по разбросу повторных замеров; усреднение её уменьшает;
- **систематическая** — неверный масштаб, дисторсия, толщина детали. По разбросу **не видна**, и усреднение не помогает. Её находят, только измерив предмет с заранее известным размером — **эталон**.

Поэтому рядом со станком держат эталонную деталь и меряют её каждую смену: если «ушла» — разбираться с камерой, а не с деталями.

## Решение с запасом

Допуск 6,0 ± 0,1 и измерение 6,08 при погрешности ±0,05: годна деталь или нет? Настоящий размер может быть и 6,03, и 6,13. Честный ответ — **не знаем**. Поэтому допуск сужают на погрешность: годно то, что годно наверняка, а в сомнительной полосе деталь перемеряют точнее:

```python
def decide(value, nominal, tolerance, uncertainty):
    off = abs(value - nominal)
    if off <= tolerance - uncertainty:
        return "OK"
    if off > tolerance + uncertainty:
        return "NG"
    return "measure again"

for value in (6.02, 6.08, 6.13, 6.21):
    print(f"{value:.2f}:", decide(value, nominal=6.0, tolerance=0.1, uncertainty=0.05))
```

> [!WARNING]
> Измерение камерой, от которого зависит безопасность людей, не заменяет датчиков и защит станка. Камера может ослепнуть, загрязниться, потерять связь — «нет ответа» программа станка должна понимать как «нельзя».

```quiz
? Зачем нужны 16 точек меток, если гомографии хватает четырёх?
+ по лишним точкам видно, насколько верна модель, и шум усредняется
- OpenCV не принимает меньше 16
- чтобы найти дисторсию
> Если точки не сходятся, что-то не так: дисторсия, сдвинутая метка, неплоская подложка.

? Пиксель на краю детали наполовину серый. Что это значит?
+ край проходит примерно посередине пикселя
- камера неисправна
- у детали там фаска
> Яркость пикселя — средняя по его площади.

? Сто замеров подряд дали 51,04 ± 0,03 мм, а деталь 50 мм. Поможет ли тысяча замеров?
+ нет: ошибка систематическая
- да, среднее придёт к 50
- да, если выбросить крайние
> Усреднение убирает случайный разброс, но не неверный масштаб.

? Допуск ±0,1, погрешность измерения ±0,05, отклонение 0,12. Что делать с деталью?
+ перемерить точнее
- точно брак
- точно годна
> Настоящее отклонение может быть от 0,07 до 0,17.
```

## Практика

````task
id: ai-ex-19-edges
title: Ширина по профилю
---
В первой строке ввода — уровни тёмного и светлого и масштаб в мм на пиксель. Во второй — яркости пикселей вдоль линии поперёк детали (целые через пробел).

Найдите все места, где яркость пересекает середину между тёмным и светлым, — с дробной частью, как в уроке. Напечатайте `edges` и координаты с 2 знаками, затем `width W mm` — расстояние между первым и последним краем с 3 знаками. Если краёв меньше двух — вместо второй строки `no part`.
---starter
dark, light, scale = map(float, input().split())
profile = [float(v) for v in input().split()]
---solution
dark, light, scale = map(float, input().split())
profile = [float(v) for v in input().split()]
level = (dark + light) / 2
edges = []
for i in range(len(profile) - 1):
    a, b = profile[i], profile[i + 1]
    if (a >= level) != (b >= level):
        edges.append(i + (level - a) / (b - a))
print("edges", *(f"{e:.2f}" for e in edges))
if len(edges) < 2:
    print("no part")
else:
    print(f"width {(edges[-1] - edges[0]) * scale:.3f} mm")
---tests
stdin: 60 205 0.15\n205 205 176 60 60 60 60 118 205 205
stdout:
edges 2.38 7.17
width 0.719 mm
===
stdin: 0 200 0.1\n200 200 0 0 200 200 0 0 0 200
stdout:
edges 1.50 3.50 5.50 8.50
width 0.700 mm
===
stdin: 0 200 0.1\n200 190 60 0 0
stdout:
edges 1.69
no part
===
stdin: 0 200 0.1\n0 100 200 100 0
stdout:
edges 1.00 3.00
width 0.200 mm
---hint
Между пикселями `i` и `i + 1` яркость меняется от `a` до `b`; доля пути до уровня — `(level - a) / (b - a)`. Сравнивайте обе стороны через `>= level`, тогда пиксель ровно на уровне не посчитается дважды.
````

````task
id: ai-ex-19-gauge
title: Годен, брак или перемерить
---
В первой строке ввода: номинал, допуск и систематическая погрешность `s` (мм). Во второй — число деталей `n`, дальше `n` строк: имя детали и её повторные замеры (не меньше двух).

Для каждой детали посчитайте среднее, стандартное отклонение `np.std(..., ddof=1)` и погрешность `u = s + 2 · std / √N`, где `N` — число замеров. Решение: `OK`, если отклонение среднего от номинала не больше `допуск − u`; `NG`, если больше `допуск + u`; иначе `RECHECK`. Напечатайте `имя mean M u U решение`, числа — с 3 знаками.
---starter
import numpy as np

nominal, tolerance, s = map(float, input().split())
n = int(input())
---solution
import numpy as np

nominal, tolerance, s = map(float, input().split())
n = int(input())
for _ in range(n):
    name, *values = input().split()
    x = np.array(values, dtype=np.float64)
    u = s + 2 * np.std(x, ddof=1) / np.sqrt(len(x))
    off = abs(x.mean() - nominal)
    verdict = "OK" if off <= tolerance - u else "NG" if off > tolerance + u else "RECHECK"
    print(f"{name} mean {x.mean():.3f} u {u:.3f} {verdict}")
---tests
stdin: 6.0 0.1 0.02\n4\nA1 6.01 6.03 6.02 6.02\nA2 6.20 6.22 6.21 6.19\nA3 6.08 6.10 6.09 6.11\nA4 5.8 6.2 5.9 6.1
stdout:
A1 mean 6.020 u 0.028 OK
A2 mean 6.205 u 0.033 NG
A3 mean 6.095 u 0.033 RECHECK
A4 mean 6.000 u 0.203 RECHECK
===
stdin: 50 0.05 0.06\n1\nB1 50.00 50.00
stdout:
B1 mean 50.000 u 0.060 RECHECK
---hint
`name, *values = input().split()` отделит имя от замеров. Последний тест показывает интересный случай: погрешность больше допуска — тогда «OK» не бывает вовсе, такой прибор для этой детали не годится.
````
