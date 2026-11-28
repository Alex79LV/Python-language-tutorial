---
id: ai-homography
title: Гомография и RANSAC: найти объект на сцене
summary: Гомография — перспектива по парам точек; RANSAC отбрасывает ложные пары; контур найденного объекта и его выпрямление.
---

## От пар точек к преобразованию

В уроке 4.6 перспективная матрица 3 × 3 строилась по четырём углам листа. Такая матрица называется **гомографией**: она переводит одну плоскость в другую — открытку в её снимок под углом. У неё 8 неизвестных (девятое число — масштаб, его принимают за 1), и каждая пара точек даёт два уравнения, для `x` и для `y`. Поэтому хватает **четырёх** пар.

Пар у нас десятки, и часть из них ложные. Если решить систему по всем парам методом наименьших квадратов (как прямую по точкам в уроке 2.5), ложные пары утянут ответ в сторону. Нужен способ, который их **не замечает**.

## RANSAC

**RANSAC** (*random sample consensus*, Фишлер и Боллс, 1981) — «согласие случайной выборки»:

1. взять случайно минимальный набор — для гомографии 4 пары;
2. построить по нему матрицу;
3. посчитать, сколько **остальных** пар с ней согласны — после преобразования точка попадает не дальше порога (например, 5 пикселей) от своей пары; это **inliers**;
4. повторить много раз и оставить матрицу с наибольшим числом согласных;
5. уточнить её по всем согласным парам.

Если правильных пар хотя бы половина, случайная четвёрка из одних правильных попадётся очень быстро, а ложные пары никогда не наберут согласия: каждая «врёт» по-своему.

```python approx="0.05"
import numpy as np
import cv2

card = cv2.imread("card.png", cv2.IMREAD_GRAYSCALE)
scene = cv2.imread("scene.png", cv2.IMREAD_GRAYSCALE)
orb = cv2.ORB_create(nfeatures=500)
kp1, des1 = orb.detectAndCompute(card, None)
kp2, des2 = orb.detectAndCompute(scene, None)
pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(des1, des2, k=2)
good = [a for a, b in pairs if a.distance < 0.8 * b.distance]

src = np.float32([kp1[m.queryIdx].pt for m in good])
dst = np.float32([kp2[m.trainIdx].pt for m in good])
H, inliers = cv2.findHomography(src, dst, cv2.RANSAC, 5.0)
print("pairs:", len(good), "agree with H:", int(inliers.sum()))

moved = cv2.perspectiveTransform(src.reshape(-1, 1, 2), H).reshape(-1, 2)
error = np.linalg.norm(moved - dst, axis=1)[inliers.ravel() == 1]
print("at the agreeing points: median error", round(float(np.median(error)), 1), "px")

h, w = card.shape
corners = np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]]).reshape(-1, 1, 2)
found = cv2.perspectiveTransform(corners, H).reshape(-1, 2)
truth = np.array([[330, 95], [560, 140], [535, 335], [300, 300]])      # where the card was drawn
corner_error = np.linalg.norm(found - truth, axis=1)
print("corners: largest error under 20 px:", bool(corner_error.max() < 20))
print("corners: all under 5 px:", bool(corner_error.max() < 5))
```

`findHomography` возвращает матрицу и маску: 1 у пар, согласных с ней. `cv2.perspectiveTransform` применяет гомографию к точкам — так мы узнали, где на сцене углы открытки. Сцену рисовали мы сами (`tools/make_data.py`), поэтому знаем правильные углы.

В точках, по которым строилась матрица, она точна — около пикселя. А углы открытки найдены с ошибкой до полутора десятков пикселей (точные числа немного разные на компьютере и в браузере): точки сосредоточены на дворце, а на гладком небе справа их нет; углы лежат далеко от точек, и малая неточность матрицы там вырастает. Это общее правило: гомография надёжна там, где есть точки, и тем хуже, чем дальше от них. Чтобы найти объект точнее, нужны точки по всей его площади.

## Обвести и выпрямить

```python
import numpy as np
import cv2
import matplotlib.pyplot as plt

card = cv2.imread("card.png")
scene = cv2.imread("scene.png")
orb = cv2.ORB_create(nfeatures=500)
kp1, des1 = orb.detectAndCompute(cv2.cvtColor(card, cv2.COLOR_BGR2GRAY), None)
kp2, des2 = orb.detectAndCompute(cv2.cvtColor(scene, cv2.COLOR_BGR2GRAY), None)
pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(des1, des2, k=2)
good = [a for a, b in pairs if a.distance < 0.8 * b.distance]
src = np.float32([kp1[m.queryIdx].pt for m in good])
dst = np.float32([kp2[m.trainIdx].pt for m in good])
H, _ = cv2.findHomography(src, dst, cv2.RANSAC, 5.0)

h, w = card.shape[:2]
corners = np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]]).reshape(-1, 1, 2)
outline = cv2.perspectiveTransform(corners, H)
shown = cv2.polylines(scene.copy(), [np.int32(outline)], True, (255, 255, 255), 3)
straight = cv2.warpPerspective(scene, np.linalg.inv(H), (w, h))     # the inverse H: scene -> card

fig, axes = plt.subplots(1, 3, figsize=(13, 3.4), gridspec_kw={"width_ratios": [1, 2.2, 1]})
for ax, image, title in zip(axes, (card, shown, straight), ("sample", "found in the scene", "straightened back")):
    ax.imshow(image[:, :, ::-1])
    ax.set_title(title)
    ax.axis("off")
plt.show()
```

Обратная матрица `np.linalg.inv(H)` переводит сцену обратно в плоскость открытки — выпрямленный кусок почти совпадает с образцом. Так работают склейка панорам (снимки соседних кадров связаны гомографией), дополненная реальность на плоских метках и поиск книг или упаковок по фото.

Ограничение: гомография описывает **плоский** объект или поворот камеры на месте. Объёмный предмет, снятый с разных точек, одной матрицей не описать.

```quiz
? Сколько пар точек минимально нужно для гомографии?
= 4
> 8 неизвестных, по 2 уравнения на пару.

? Почему для гомографии по многим парам берут RANSAC, а не наименьшие квадраты?
+ ложные пары утягивают решение наименьших квадратов, а RANSAC их не учитывает
- наименьшие квадраты не работают с матрицами
- RANSAC всегда быстрее
> Ложные пары почти никогда не согласны с правильной матрицей.

? Что означает маска, которую возвращает `findHomography`?
+ какие пары согласны с найденной матрицей (inliers)
- где на сцене объект
- какие точки — углы
> 1 — пара укладывается в порог после преобразования.

? Как выпрямить найденный объект обратно в вид образца?
+ применить к сцене обратную матрицу `np.linalg.inv(H)`
- применить `H` ещё раз
- повернуть сцену на угол объекта
> H переводит образец в сцену, обратная — сцену в образец.
```

## Практика

````task
id: ai-ex-5-ransac-line
title: RANSAC для прямой
---
Найдите прямую, на которой лежит большинство точек, методом RANSAC — но без случайности: переберите **все** пары точек `(i, j)`, `i < j`. Для каждой пары проведите через неё прямую и сосчитайте точки, расстояние от которых до прямой не больше порога `t` (сами `i` и `j` тоже считаются). Лучшая пара — с наибольшим числом таких точек, при равенстве — первая в порядке перебора. В первой строке ввода — `n t`, далее `n` строк `x y`. Напечатайте `best i j inliers K`, а затем номера точек-выбросов (не согласных с лучшей прямой) через пробел или `no outliers`.

Расстояние от точки `(x, y)` до прямой через `(x1, y1)` и `(x2, y2)`: `|(x2 − x1)(y1 − y) − (x1 − x)(y2 − y1)| / √((x2 − x1)² + (y2 − y1)²)`.
---starter
import math

n, t = input().split()
n, t = int(n), float(t)
points = [tuple(map(float, input().split())) for _ in range(n)]
---solution
import math

n, t = input().split()
n, t = int(n), float(t)
points = [tuple(map(float, input().split())) for _ in range(n)]


def distance(p, a, b):
    (x, y), (x1, y1), (x2, y2) = p, a, b
    return abs((x2 - x1) * (y1 - y) - (x1 - x) * (y2 - y1)) / math.hypot(x2 - x1, y2 - y1)


best = None
for i in range(n):
    for j in range(i + 1, n):
        agree = [k for k in range(n) if distance(points[k], points[i], points[j]) <= t]
        if best is None or len(agree) > len(best[2]):
            best = (i, j, agree)
i, j, agree = best
print("best", i, j, "inliers", len(agree))
outliers = [k for k in range(n) if k not in agree]
print(" ".join(map(str, outliers)) if outliers else "no outliers")
---tests
stdin: 7 0.5\n0 0\n1 1.1\n2 2\n3 2.9\n4 4\n1 5\n4 0
stdout:
best 0 1 inliers 5
5 6
===
stdin: 3 0.1\n0 0\n5 5\n10 10
stdout:
best 0 1 inliers 3
no outliers
---hint
Двойной цикл по парам `for i in range(n): for j in range(i + 1, n)`; для каждой пары — список согласных точек. Сравнивайте строгим `>`, тогда при равенстве останется первая пара.
````

````task
id: ai-ex-5-locate
title: Где открытка
approx: 0.05
---
Найдите открытку `card.png` на `scene.png`, как в уроке: ORB (`nfeatures=500`), `knnMatch` с `k=2`, тест отношения с порогом из строки ввода, `cv2.findHomography(src, dst, cv2.RANSAC, 5.0)`. Напечатайте, сколько пар прошло тест и сколько из них согласны с гомографией: `pairs P inliers I`. Затем — центр открытки на сцене (куда переходит центр образца `((w − 1) / 2, (h − 1) / 2)`), округлённый до десятков пикселей: `center X Y` (`round(v, -1)`, напечатать целыми).
---starter
import numpy as np
import cv2

card = cv2.imread("card.png", cv2.IMREAD_GRAYSCALE)
scene = cv2.imread("scene.png", cv2.IMREAD_GRAYSCALE)
ratio = float(input())
---solution
import numpy as np
import cv2

card = cv2.imread("card.png", cv2.IMREAD_GRAYSCALE)
scene = cv2.imread("scene.png", cv2.IMREAD_GRAYSCALE)
ratio = float(input())
orb = cv2.ORB_create(nfeatures=500)
kp1, des1 = orb.detectAndCompute(card, None)
kp2, des2 = orb.detectAndCompute(scene, None)
pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(des1, des2, k=2)
good = [a for a, b in pairs if a.distance < ratio * b.distance]
src = np.float32([kp1[m.queryIdx].pt for m in good])
dst = np.float32([kp2[m.trainIdx].pt for m in good])
H, inliers = cv2.findHomography(src, dst, cv2.RANSAC, 5.0)
print("pairs", len(good), "inliers", int(inliers.sum()))
h, w = card.shape
center = cv2.perspectiveTransform(np.float32([[[(w - 1) / 2, (h - 1) / 2]]]), H)[0, 0]
print("center", int(round(float(center[0]), -1)), int(round(float(center[1]), -1)))
---tests
stdin: 0.8
stdout:
pairs 52 inliers 48
center 430 220
===
stdin: 0.7
stdout:
pairs 32 inliers 27
center 430 220
---hint
`cv2.perspectiveTransform` ждёт массив формы `(N, 1, 2)` типа `float32`: одна точка — `np.float32([[[x, y]]])`.
````
