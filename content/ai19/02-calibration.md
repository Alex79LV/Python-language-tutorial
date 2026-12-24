---
id: ai-ind-calib
title: Калибровка камеры
summary: Дисторсия — линза гнёт прямые линии; формула с коэффициентами k1 и k2; матрица камеры; калибровка по снимкам шахматной доски — углы, субпиксельное уточнение, calibrateCamera; что значит ошибка перепроецирования и почему её мало; выпрямление снимка; сколько снимков нужно.
---

## Линза гнёт прямые

Формула прошлого урока обещает, что прямая на детали останется прямой на снимке. Настоящая линза обещание нарушает: к краям кадра масштаб меняется, и прямые выгибаются. Это **дисторсия**. Чаще всего встречается **бочка**: края подтянуты к центру.

Описывают её просто: точка, которая должна была попасть на расстояние `r` от центра (в долях фокусного расстояния), попадает на `r · (1 + k1·r² + k2·r⁴)`. У бочки `k1` отрицательный. Возьмём камеру, которой «сняты» картинки этой части: фокусное расстояние 800 пикселей, `k1 = −0,3`, `k2 = 0,1`:

```python
k1, k2 = -0.30, 0.10
focal = 800

for pixels in (50, 100, 200, 300, 400):          # the distance from the image centre
    r = pixels / focal
    seen = pixels * (1 + k1 * r ** 2 + k2 * r ** 4)
    print(f"should be at {pixels} px, is at {seen:6.1f} px: shift {seen - pixels:6.1f}")
```

Около центра сдвиг незаметен, у края — почти 30 пикселей. Для фотографии это не страшно, для измерения — катастрофа.

## Доска вместо линейки

Чтобы узнать фокусное расстояние, центр и коэффициенты, камере показывают предмет, размеры которого **известны точно**. Удобнее всего шахматная доска: углы клеток легко найти, а их взаимное расположение мы знаем. **Калибровка** подбирает такие параметры камеры, при которых рассчитанные положения углов совпадают с увиденными.

В файле `calib.png` — шесть снимков одной доски (3 в ряд), клетка 10 мм, внутренних углов 9 × 6:

```python
import cv2
import matplotlib.pyplot as plt

sheet = cv2.imread("calib.png", cv2.IMREAD_GRAYSCALE)
views = [sheet[row * 480:(row + 1) * 480, col * 640:(col + 1) * 640] for row in range(2) for col in range(3)]

for number, view in enumerate(views):
    found, corners = cv2.findChessboardCorners(view, (9, 6))
    exact = cv2.cornerSubPix(view, corners.copy(), (5, 5), (-1, -1), (3, 30, 0.001))
    a, b = corners[0, 0], exact[0, 0]
    print(f"view {number}: found {found}, corners {len(corners)}, first corner "
          f"({a[0]:.1f}, {a[1]:.1f}) -> ({b[0]:.2f}, {b[1]:.2f})")

plt.figure(figsize=(9, 4.5))
plt.imshow(sheet, cmap="gray")
plt.axis("off")
plt.show()
```

`cv2.findChessboardCorners` находит углы и упорядочивает их по строкам, `cv2.cornerSubPix` уточняет каждый до сотых долей пикселя по окрестности 11 × 11 (тройка `(3, 30, 0.001)` — когда остановиться: 30 шагов или сдвиг меньше 0,001).

## Калибровка

Для каждого снимка нужны пары «где угол на доске, мм» — «где он на снимке, пиксели». Координаты на доске придумываем сами: первый угол — начало, шаг 10 мм, `Z = 0`, потому что доска плоская.

```python
import numpy as np
import cv2

sheet = cv2.imread("calib.png", cv2.IMREAD_GRAYSCALE)
views = [sheet[row * 480:(row + 1) * 480, col * 640:(col + 1) * 640] for row in range(2) for col in range(3)]

board = np.zeros((54, 3), np.float32)
board[:, :2] = np.mgrid[0:9, 0:6].T.reshape(-1, 2) * 10          # mm

image_points = []
for view in views:
    _, corners = cv2.findChessboardCorners(view, (9, 6))
    image_points.append(cv2.cornerSubPix(view, corners, (5, 5), (-1, -1), (3, 30, 0.001)))

flags = cv2.CALIB_FIX_K3 | cv2.CALIB_ZERO_TANGENT_DIST           # only k1 and k2
rms, K, dist, rvecs, tvecs = cv2.calibrateCamera([board] * 6, image_points, (640, 480), None, None, flags=flags)

print("camera matrix:")
print(K.round(1))
print("k1, k2:", dist.ravel()[:2].round(3))
print(f"reprojection error: {rms:.2f} px")
print("distance to the board, mm:", [round(float(t[2, 0])) for t in tvecs])
```

**Матрица камеры** собирает то, что мы искали: на диагонали — фокусное расстояние в пикселях (по горизонтали и вертикали), в последнем столбце — центр снимка. Истинные числа нашей камеры — 800 и (326, 235): калибровка узнала их, ни разу не увидев линейки, кроме самой доски. Заодно нашлось, на каком расстоянии была доска на каждом снимке.

`k2` вышел менее точным, чем `k1` (0,07 вместо 0,1). Это нормально: он заметен только у самых краёв кадра, где углов доски почти нет.

## Можно ли верить

**Ошибка перепроецирования** — на сколько пикселей в среднем (среднее квадратичное) рассчитанные углы расходятся с увиденными. Меньше 0,5 пикселя — обычно хорошо. Но малая ошибка говорит лишь, что модель согласна **с этими** снимками. Проверим, что будет, если снимков мало:

```python approx="0.002"
import numpy as np
import cv2

sheet = cv2.imread("calib.png", cv2.IMREAD_GRAYSCALE)
views = [sheet[row * 480:(row + 1) * 480, col * 640:(col + 1) * 640] for row in range(2) for col in range(3)]
board = np.zeros((54, 3), np.float32)
board[:, :2] = np.mgrid[0:9, 0:6].T.reshape(-1, 2) * 10
points = []
for view in views:
    _, corners = cv2.findChessboardCorners(view, (9, 6))
    points.append(cv2.cornerSubPix(view, corners, (5, 5), (-1, -1), (3, 30, 0.001)))

flags = cv2.CALIB_FIX_K3 | cv2.CALIB_ZERO_TANGENT_DIST
for used in ([0], [1, 2], [0, 1, 2, 3, 4, 5]):
    rms, K, dist, _, _ = cv2.calibrateCamera([board] * len(used), [points[i] for i in used], (640, 480),
                                             None, None, flags=flags)
    print(f"views {len(used)}: error {rms:.2f} px, focal {K[0, 0]:6.0f} {K[1, 1]:6.0f}, "
          f"centre ({K[0, 2]:.0f}, {K[1, 2]:.0f})")
```

По одному снимку «в лоб» ошибка почти так же мала, а фокусное расстояние вышло почти вдвое больше настоящего: доску прямо перед камерой нельзя отличить от большей доски подальше. Поэтому доску **наклоняют** в разные стороны и проводят по всему кадру, особенно по углам. На практике снимают 10–20 положений.

> [!WARNING]
> Калибровка верна, пока не тронули оптику. Повернули кольцо фокусировки, сменили линзу или разрешение — калибруйте заново. На станке резкость и диафрагму фиксируют винтами.

## Выпрямить снимок

Зная `K` и `dist`, `cv2.undistort` возвращает снимок, какой дала бы идеальная линза. Проверим на верхнем ряде углов первого снимка: на сколько он отходит от прямой, проведённой через его концы:

```python
import numpy as np
import cv2
import matplotlib.pyplot as plt

K = np.array([[800.2, 0, 325.4], [0, 800.3, 235.0], [0, 0, 1]])      # from the calibration above
dist = np.array([-0.298, 0.072, 0, 0, 0])
view = cv2.imread("calib.png", cv2.IMREAD_GRAYSCALE)[:480, :640]


def bend(image):
    """The largest distance of the first row of corners from the straight line through its ends."""
    _, corners = cv2.findChessboardCorners(image, (9, 6))
    row = cv2.cornerSubPix(image, corners, (5, 5), (-1, -1), (3, 30, 0.001))[:9, 0]
    line = row[-1] - row[0]
    offset = row - row[0]
    return float(np.abs(line[0] * offset[:, 1] - line[1] * offset[:, 0]).max() / np.hypot(*line))


flat = cv2.undistort(view, K, dist)
print(f"bend before: {bend(view):.2f} px, after: {bend(flat):.2f} px")

fig, axes = plt.subplots(1, 2, figsize=(9, 3.6))
for ax, image, title in zip(axes, (view, flat), ("as taken", "undistorted")):
    ax.imshow(image, cmap="gray")
    ax.axhline(110, color="red", lw=0.8)
    ax.set_title(title)
    ax.axis("off")
plt.show()
```

Если нужны не картинка, а несколько точек, быстрее выпрямить только их: `cv2.undistortPoints(points, K, dist, P=K)`.

```quiz
? Что показывает отрицательный k1?
+ бочкообразную дисторсию: края подтянуты к центру
- камеру, повёрнутую вверх ногами
- ошибку калибровки
> r · (1 + k1·r²) при k1 < 0 меньше r — точка ближе к центру, чем должна быть.

? Почему для калибровки мало одного снимка доски «в лоб»?
+ большую доску далеко не отличить от маленькой близко
- на одном снимке слишком мало углов
- функция принимает не меньше трёх снимков
> Наклон доски даёт перспективу, а она зависит от фокусного расстояния.

? Ошибка перепроецирования 0,1 пикселя. Что это значит?
+ модель камеры хорошо согласуется с использованными снимками
- размеры деталей будут измерены с ошибкой 0,1 мм
- калибровка гарантированно верна
> Согласие с этими снимками ещё не гарантия: по одному снимку ошибка тоже мала.

? После калибровки подкрутили резкость. Что делать?
+ калибровать заново
- ничего: калибровка не зависит от резкости
- исправить только k1
> Фокусировка сдвигает линзу — меняются и фокусное расстояние, и дисторсия.
```

## Практика

````task
id: ai-ex-19-distort
title: Куда попадёт точка
---
Камера: `K = [[800, 0, 326], [0, 800, 235], [0, 0, 1]]`. В первой строке ввода — `k1` и `k2`, во второй — число точек `n`, дальше `n` строк `X Y Z` — координаты точек перед камерой в миллиметрах.

Для каждой точки посчитайте **без** `cv2.projectPoints`: `x = X / Z`, `y = Y / Z`, `r² = x² + y²`, множитель `1 + k1·r² + k2·r⁴`, пиксели `u = 800 · x · множитель + 326`, `v = 800 · y · множитель + 235`. Напечатайте `u v` с 1 знаком и слово `outside`, если точка не попала в кадр 640 × 480 (`0 ≤ u < 640`, `0 ≤ v < 480`).
---starter
k1, k2 = map(float, input().split())
n = int(input())
---solution
k1, k2 = map(float, input().split())
n = int(input())
for _ in range(n):
    X, Y, Z = map(float, input().split())
    x, y = X / Z, Y / Z
    r2 = x * x + y * y
    factor = 1 + k1 * r2 + k2 * r2 * r2
    u, v = 800 * x * factor + 326, 800 * y * factor + 235
    inside = 0 <= u < 640 and 0 <= v < 480
    print(f"{u:.1f} {v:.1f}" + ("" if inside else " outside"))
---tests
stdin: -0.3 0.1\n4\n0 0 150\n50 30 150\n-60 -40 150\n70 0 150
stdout:
326.0 235.0
581.2 388.1
26.5 35.3
676.7 235.0 outside
===
stdin: 0 0\n2\n50 30 150\n-60 -40 150
stdout:
592.7 395.0
6.0 21.7
---hint
Сначала делим на `Z`, потом умножаем на множитель дисторсии и только затем — на фокусное расстояние. Множитель один и тот же для `x` и `y`.
````

````task
id: ai-ex-19-bend
title: Насколько изогнут ряд
approx: 0.03
---
В строке ввода — номер снимка доски `v` (0–5, как в уроке) и номер ряда углов `r` (0–5). Найдите углы, уточните их `cornerSubPix` с параметрами урока и возьмите ряд `r` — 9 точек. Напечатайте `before B after A`: наибольшее расстояние точек ряда от прямой через его концы — на исходном снимке и после выпрямления самих точек функцией `cv2.undistortPoints(row, K, dist, P=K)`. Два знака после точки; `K` и `dist` даны в заготовке.
---starter
import numpy as np
import cv2

K = np.array([[800.2, 0, 325.4], [0, 800.3, 235.0], [0, 0, 1]])
dist = np.array([-0.298, 0.072, 0, 0, 0])
v, r = map(int, input().split())
sheet = cv2.imread("calib.png", cv2.IMREAD_GRAYSCALE)
---solution
import numpy as np
import cv2

K = np.array([[800.2, 0, 325.4], [0, 800.3, 235.0], [0, 0, 1]])
dist = np.array([-0.298, 0.072, 0, 0, 0])
v, r = map(int, input().split())
sheet = cv2.imread("calib.png", cv2.IMREAD_GRAYSCALE)
top, left = v // 3 * 480, v % 3 * 640
view = sheet[top:top + 480, left:left + 640]


def bend(points):
    p = points.reshape(-1, 2)
    line, offset = p[-1] - p[0], p - p[0]
    return float(np.abs(line[0] * offset[:, 1] - line[1] * offset[:, 0]).max() / np.hypot(*line))


_, corners = cv2.findChessboardCorners(view, (9, 6))
corners = cv2.cornerSubPix(view, corners, (5, 5), (-1, -1), (3, 30, 0.001))
row = corners[r * 9:(r + 1) * 9]
print(f"before {bend(row):.2f} after {bend(cv2.undistortPoints(row, K, dist, P=K)):.2f}")
---tests
stdin: 0 0
stdout:
before 2.63 after 0.17
===
stdin: 0 3
stdout:
before 0.71 after 0.14
===
stdin: 3 5
stdout:
before 2.11 after 0.10
---hint
Снимок `v` — строка `v // 3`, столбец `v % 3` в сетке по 480 × 640. Углы идут по рядам: ряд `r` — это `corners[r * 9:(r + 1) * 9]`. Функция `bend` из урока подойдёт для обоих случаев.
````
